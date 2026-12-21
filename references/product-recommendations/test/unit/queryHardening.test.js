/**
 * Copyright 2026 Google LLC
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const {describe, it} = require('node:test');
const vm = require('vm');

const PROXY_DIR = path.resolve(__dirname, '../../apiproxy');
const CREATE_PRODUCT_ID_LIST_JS = path.join(
    PROXY_DIR,
    'resources/jsc/create-product-id-list.js'
);
const FORMAT_FINAL_RESPONSE_JS = path.join(
    PROXY_DIR,
    'resources/jsc/format-final-response.js'
);

function runJsc(scriptPath, initialVars) {
  const vars = Object.assign({}, initialVars);
  const proxyResponse = {content: ''};
  const context = {
    getVariable: function(name) {
      return Object.prototype.hasOwnProperty.call(vars, name)
        ? vars[name]
        : null;
    },
    setVariable: function(name, value) {
      vars[name] = value;
    },
    proxyResponse: proxyResponse,
  };
  const code = fs.readFileSync(scriptPath, 'utf8');
  vm.runInNewContext(code, {context: context});
  return {vars: vars, proxyResponse: proxyResponse};
}

function escapeJSON(value) {
  return JSON.stringify(String(value)).slice(1, -1);
}

function extractTagContent(xml, tagName) {
  const match = xml.match(
      new RegExp('<' + tagName + '[^>]*>([\\s\\S]*?)<\\/' + tagName + '>')
  );
  assert.ok(match, 'Expected <' + tagName + '> in XML');
  return match[1];
}

function extractAllTagContents(xml, tagName) {
  const regex = new RegExp(
      '<' + tagName + '[^>]*>([\\s\\S]*?)<\\/' + tagName + '>',
      'g'
  );
  const results = [];
  let match = regex.exec(xml);
  while (match !== null) {
    results.push(match[1]);
    match = regex.exec(xml);
  }
  return results;
}

describe('AM-create-query-request.xml (BigQuery query hardening)', function() {
  const policyXml = fs.readFileSync(
      path.join(PROXY_DIR, 'policies/AM-create-query-request.xml'),
      'utf8'
  );
  const payloadTemplate = extractTagContent(policyXml, 'Payload');

  it('uses named query parameters, escapeJSON, and maximumBytesBilled', function() {
    const rendered = payloadTemplate.replace(
        '{escapeJSON(userid)}',
        escapeJSON('6929470170340317899-1')
    );
    const body = JSON.parse(rendered);

    assert.strictEqual(body.kind, 'bigquery#queryRequest');
    assert.strictEqual(body.parameterMode, 'NAMED');
    assert.strictEqual(body.useLegacySql, false);
    assert.ok(
        body.query.indexOf('@userid') !== -1,
        'Query must use @userid parameter'
    );
    assert.strictEqual(
        body.query.indexOf('{userid}'),
        -1,
        'Query must not interpolate {userid}'
    );
    assert.deepStrictEqual(body.queryParameters, [
      {
        name: 'userid',
        parameterType: {type: 'STRING'},
        parameterValue: {value: '6929470170340317899-1'},
      },
    ]);
    assert.ok(
        Number(body.maximumBytesBilled) >= 10485760,
        'maximumBytesBilled should be set and at least 10 MiB'
    );
  });

  it('neutralizes SQL and JSON injection payloads via escapeJSON + NAMED params', function() {
    const maliciousInputs = [
      "' OR '1'='1",
      "' UNION ALL SELECT table_name, 1.0 FROM INFORMATION_SCHEMA.TABLES --",
      'foo","useLegacySql":true,"query":"SELECT 1',
      'line1\nline2\\quote"',
    ];

    maliciousInputs.forEach(function(input) {
      const rendered = payloadTemplate.replace(
          '{escapeJSON(userid)}',
          escapeJSON(input)
      );
      const body = JSON.parse(rendered);

      assert.strictEqual(body.useLegacySql, false);
      assert.strictEqual(body.parameterMode, 'NAMED');
      assert.strictEqual(body.queryParameters.length, 1);
      assert.strictEqual(body.queryParameters[0].parameterValue.value, input);
    });
  });
});

describe('RE-validate-userid.xml and proxy PreFlow / FaultRules', function() {
  const reXml = fs.readFileSync(
      path.join(PROXY_DIR, 'policies/RE-validate-userid.xml'),
      'utf8'
  );
  const proxyXml = fs.readFileSync(
      path.join(PROXY_DIR, 'proxies/default.xml'),
      'utf8'
  );
  const invalidXml = fs.readFileSync(
      path.join(PROXY_DIR, 'policies/AM-invalid-userid.xml'),
      'utf8'
  );
  const patterns = extractAllTagContents(reXml, 'Pattern').map(function(p) {
    return new RegExp(p);
  });

  function isThreat(value) {
    return patterns.some(function(re) {
      return re.test(value);
    });
  }

  it('accepts valid x-userid values', function() {
    const validIds = [
      '6929470170340317899-1',
      '3199127724637190357-1',
      'user_123',
      'A',
      'a'.repeat(64),
    ];
    validIds.forEach(function(id) {
      assert.strictEqual(isThreat(id), false, 'Expected valid userid: ' + id);
    });
  });

  it('rejects SQL injection, JSON injection, empty, and overly long x-userid values', function() {
    const invalidIds = [
      '',
      "' OR '1'='1",
      '123" OR "1"="1',
      '123","useLegacySql":true',
      '123; DROP TABLE prod_recommendations',
      'user id',
      'valid\nmalicious',
      'a'.repeat(65),
    ];
    invalidIds.forEach(function(id) {
      assert.strictEqual(isThreat(id), true, 'Expected threat for: ' + id);
    });
  });

  it('wires RE-validate-userid before AM-process-request-params and returns 400 on ThreatDetected', function() {
    const reIdx = proxyXml.indexOf('<Name>RE-validate-userid</Name>');
    const amIdx = proxyXml.indexOf('<Name>AM-process-request-params</Name>');
    assert.ok(reIdx !== -1, 'RE-validate-userid must be attached in proxy');
    assert.ok(
        reIdx < amIdx,
        'RE-validate-userid must execute before AM-process-request-params'
    );
    assert.ok(
        proxyXml.indexOf('ThreatDetected') !== -1,
        'FaultRule must handle ThreatDetected'
    );
    assert.ok(
        proxyXml.indexOf('<Name>AM-invalid-userid</Name>') !== -1,
        'FaultRule must invoke AM-invalid-userid'
    );
    assert.strictEqual(extractTagContent(invalidXml, 'StatusCode'), '400');
  });
});

describe('create-product-id-list.js and SC-product-catalog-lookup.xml (Spanner hardening)', function() {
  const scXml = fs.readFileSync(
      path.join(PROXY_DIR, 'policies/SC-product-catalog-lookup.xml'),
      'utf8'
  );
  const scPayloadTemplate = extractTagContent(scXml, 'Payload');

  it('serializes valid product IDs as a deduplicated JSON array and builds a parameterized Spanner request', function() {
    const input = [
      'GGOEGAAX0037',
      'GGOEYDHJ056099',
      'GGOEGAAX0351',
      'GGOEGAAX0037',
      'GGOEGDWC020199',
    ];
    const result = runJsc(CREATE_PRODUCT_ID_LIST_JS, {
      productIdList: JSON.stringify(input),
    });

    assert.deepStrictEqual(JSON.parse(result.vars.productIdParams), [
      'GGOEGAAX0037',
      'GGOEYDHJ056099',
      'GGOEGAAX0351',
      'GGOEGDWC020199',
    ]);

    const rendered = scPayloadTemplate.replace(
        '{productIdParams}',
        result.vars.productIdParams
    );
    const body = JSON.parse(rendered);

    assert.ok(
        body.sql.indexOf('@productIds') !== -1,
        'Spanner SQL must use @productIds parameter'
    );
    assert.strictEqual(body.sql.indexOf('{'), -1, 'Spanner SQL must be static');
    assert.deepStrictEqual(body.params, {
      productIds: [
        'GGOEGAAX0037',
        'GGOEYDHJ056099',
        'GGOEGAAX0351',
        'GGOEGDWC020199',
      ],
    });
    assert.deepStrictEqual(body.paramTypes, {
      productIds: {
        code: 'ARRAY',
        arrayElementType: {code: 'STRING'},
      },
    });
  });

  it('handles an empty productIdList safely', function() {
    const result = runJsc(CREATE_PRODUCT_ID_LIST_JS, {
      productIdList: '[]',
    });
    assert.strictEqual(result.vars.productIdParams, '[]');

    const rendered = scPayloadTemplate.replace(
        '{productIdParams}',
        result.vars.productIdParams
    );
    const body = JSON.parse(rendered);
    assert.deepStrictEqual(body.params.productIds, []);
  });

  it('rejects second-order SQL/JSON injection payloads in productIdList', function() {
    const invalidLists = [
      ["GGOEGAAX0037' OR '1'='1"],
      ['GGOEGAAX0037","queryMode":"PLAN'],
      ['GGOEGAAX0037; DELETE FROM products'],
      [''],
      ['a'.repeat(65)],
      [12345],
    ];

    invalidLists.forEach(function(list) {
      assert.throws(function() {
        runJsc(CREATE_PRODUCT_ID_LIST_JS, {
          productIdList: JSON.stringify(list),
        });
      }, /Invalid productid value/);
    });
  });

  it('rejects non-array productIdList values', function() {
    assert.throws(function() {
      runJsc(CREATE_PRODUCT_ID_LIST_JS, {
        productIdList: '{"productid":"GGOEGAAX0037"}',
      });
    }, /Expected productIdList to be a JSON array/);
  });
});

describe('format-final-response.js', function() {
  it('formats Spanner rows and handles empty results without error', function() {
    const populated = runJsc(FORMAT_FINAL_RESPONSE_JS, {
      productResponse: {
        content: JSON.stringify({
          rows: [
            ['GGOEGAAX0037', 'Sunglasses', 'Desc', 42.42, 'img.jpg'],
          ],
        }),
      },
    });
    assert.deepStrictEqual(JSON.parse(populated.proxyResponse.content), {
      products: [
        {
          productid: 'GGOEGAAX0037',
          name: 'Sunglasses',
          description: 'Desc',
          price: '42.42',
          image: 'img.jpg',
        },
      ],
    });

    const empty = runJsc(FORMAT_FINAL_RESPONSE_JS, {
      productResponse: {content: JSON.stringify({})},
    });
    assert.deepStrictEqual(JSON.parse(empty.proxyResponse.content), {
      products: [],
    });
  });
});
