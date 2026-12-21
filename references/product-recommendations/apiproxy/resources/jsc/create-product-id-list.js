/**
 * Copyright 2021 Google LLC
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

/*
 * Validates product IDs returned from BigQuery against an allowlist pattern
 * and serializes them as a JSON array for use as a Cloud Spanner ARRAY<STRING>
 * query parameter (@productIds).
 */
var PRODUCT_ID_PATTERN = /^[a-zA-Z0-9_-]{1,64}$/;

var rawProductIdList = context.getVariable("productIdList");
var productIdArray = rawProductIdList ? JSON.parse(rawProductIdList) : [];

if (!Array.isArray(productIdArray)) {
    throw new Error("Expected productIdList to be a JSON array");
}

var validatedProductIds = [];
var seen = {};
for (var i = 0; i < productIdArray.length; i++) {
    var productId = productIdArray[i];
    if (typeof productId !== "string" || !PRODUCT_ID_PATTERN.test(productId)) {
        throw new Error("Invalid productid value at index " + i);
    }
    if (!Object.prototype.hasOwnProperty.call(seen, productId)) {
        seen[productId] = true;
        validatedProductIds.push(productId);
    }
}

context.setVariable("productIdParams", JSON.stringify(validatedProductIds));
