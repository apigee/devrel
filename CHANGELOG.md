# Changelog

## [1.23.0](https://github.com/apigee/devrel/compare/v1.22.0...v1.23.0) (2026-12-21)


### Features

* **oas31-scanner:** add openapi 3.1 validation scanner tool ([#927](https://github.com/apigee/devrel/issues/927)) ([3771d98](https://github.com/apigee/devrel/commit/3771d9822cdeb24eac6720feb926e4f11069adde))


### Bug Fixes

* **ci:** add write permissions and pin actions in gh-pages workflow ([6909993](https://github.com/apigee/devrel/commit/69099937af3ed9d9c27d93925f5769d22dea09f6))
* **ci:** add write permissions and pin actions in gh-pages workflow ([9ccd694](https://github.com/apigee/devrel/commit/9ccd69400f074bb2e18db78d45e47f6a234e957d))
* **ci:** fix yamllint blank line and comment spacing in gh-pages workflow ([f858a08](https://github.com/apigee/devrel/commit/f858a089642a7b8ac6bd3e36899bd0bbbcaeb2c4))
* **product-recommendations:** harden bigquery and spanner queries against injection ([#929](https://github.com/apigee/devrel/issues/929)) ([81e3865](https://github.com/apigee/devrel/commit/81e38658bee1a75b88c584639a8471571fb513c1)), closes [#928](https://github.com/apigee/devrel/issues/928)

## [1.22.0](https://github.com/apigee/devrel/compare/v1.21.0...v1.22.0) (2026-12-17)


### Features

* added missing license headers & CODEOWNERS entry ([cf8f22f](https://github.com/apigee/devrel/commit/cf8f22fd8dfe2739df93c2cb60d0071edd57a7f5))
* added new tool apigee-proxy-modifier-validator ([82f8ce2](https://github.com/apigee/devrel/commit/82f8ce2ea5b621950ba45f660d2ad53ccfa31d66))
* **apigee-skills-serving:** add bin/install-skill-finder.sh + bin/install-skill-publisher.sh ([df3ae71](https://github.com/apigee/devrel/commit/df3ae710564eb10bf3867d4ae5229b016454124f))
* **apigee-skills-serving:** add bin/provision.sh (customer bootstrap) ([e0cbc4f](https://github.com/apigee/devrel/commit/e0cbc4fae740297a075fc8f79ee68c7630816b0c))
* **apigee-skills-serving:** add reference for Apigee API hub as agent skill catalog ([5d292b6](https://github.com/apigee/devrel/commit/5d292b62a77676795610b873e512f9f489d73d24))
* **apigee-skills-serving:** add reference for Apigee API hub as agent skill catalog ([b2c61d9](https://github.com/apigee/devrel/commit/b2c61d96aefa5c1d46101d96c0a3e2c1f849d118))
* **apigee-skills-serving:** add skill-finder + skill-publisher + one-line provisioning ([5a8ba69](https://github.com/apigee/devrel/commit/5a8ba6923608bd4ecf80ecb19df1e08b29580c91))
* **apigee-skills-serving:** add skill-finder + skill-publisher skills (multi-key trust) ([babed2e](https://github.com/apigee/devrel/commit/babed2e69f465235d2a79af493d36036abe53ac8))
* bumped gh action version for  docker/login-action ([a1d9383](https://github.com/apigee/devrel/commit/a1d938326ade1e9e3bff6e1f588309c1e1e1fb41))
* bumped gh action versions ([adc082c](https://github.com/apigee/devrel/commit/adc082c2b13972a29898259e802b533ca609eea9))
* fixed flake8 and pylint errors ([aa2f3db](https://github.com/apigee/devrel/commit/aa2f3db7a4ef27f7cde4b71f406035bc427a3335))
* fixed pylint errors and added pylintrc ([0334d97](https://github.com/apigee/devrel/commit/0334d97b5be992f84ef86c5425cb9f165db994d3))
* introducing apigee edge to x migration tool ([38876f1](https://github.com/apigee/devrel/commit/38876f1eeb5de121ff6208e854bf49ef1d2e4ed5))
* Introducing Apigee Edge to X Migration Tool ([8368df2](https://github.com/apigee/devrel/commit/8368df253e067034d32b4618572883d3f3b4af01))
* Introducing Apigee Edge to X Migration Tool ([e2d3b9c](https://github.com/apigee/devrel/commit/e2d3b9c2590810d2d556bf772876a5010d4b0326))
* refactor pipeline.sh script ([b071c5a](https://github.com/apigee/devrel/commit/b071c5aea0b336e12adff92960bc7bdcb4e34e87))
* **tool:** first version of pipeline.sh ([7352ef4](https://github.com/apigee/devrel/commit/7352ef4a0f9ac13a09f3b6dd406f312f245d7caf))
* **tools:** add apigee-config-diff tool ([6a2a0ca](https://github.com/apigee/devrel/commit/6a2a0ca114b435c4422054759afeb4ba396adcf3))
* updated base readme ([4e5115c](https://github.com/apigee/devrel/commit/4e5115c828489aab86210392c5b5bfd012933b37))
* updated readmde ([7da0e03](https://github.com/apigee/devrel/commit/7da0e032da1e3e62ea93e5b659ba7b1683174d17))
* updated readme ([2c39f31](https://github.com/apigee/devrel/commit/2c39f31956d037f2ab4ac94bf93744ddfde8b12a))
* updated readme and pipeline.sh comments ([590135a](https://github.com/apigee/devrel/commit/590135a3a91259e7c11fd3a44e66cd11cfc012df))
* updated readme and pipeline.sh comments ([2e13123](https://github.com/apigee/devrel/commit/2e131230d4c35884c3fda1e0265192ef8daba59e))


### Bug Fixes

* add local eslintrc to overwrite default config ([54cd864](https://github.com/apigee/devrel/commit/54cd8648fe50a236e27214e756f0eb57648624f3))
* **apigee-skills-serving:** add missing _remove_file helper in demo-cleanup.sh ([dc1c40c](https://github.com/apigee/devrel/commit/dc1c40c54ef53fd178e35f2cec771c1e14a0b5fe))
* **apigee-skills-serving:** address PR [#891](https://github.com/apigee/devrel/issues/891) review comments ([4beed4f](https://github.com/apigee/devrel/commit/4beed4fb5b606f8abc79ea700b3ce8ef07a5137f))
* **apigee-skills-serving:** make watcher_probe test root-safe via mkdir patch ([ba0a370](https://github.com/apigee/devrel/commit/ba0a3706f8d678a78e1f83ceda3f3a102fd060aa))
* **apigee-skills-serving:** replace SC2015 anti-pattern in demo-cleanup.sh ([5c2650d](https://github.com/apigee/devrel/commit/5c2650d43b2343d8d9e9311c8faac1aed902773f))
* **apigee-skills-serving:** run env export before pre-flight check ([3a02054](https://github.com/apigee/devrel/commit/3a02054ded2f37e67a9d63fc87321f03e6f47393))
* **apigee-skills-serving:** satisfy flake8, bandit, yamllint from CI ([76fdc1c](https://github.com/apigee/devrel/commit/76fdc1cb356c65ecc575b22df1c6e35e3cd49235))
* **apigee-skills-serving:** satisfy isort + add license headers to tests ([eda2aa7](https://github.com/apigee/devrel/commit/eda2aa74273d186e4d1c85db08c72d5bfcbfb1eb))
* **apigee-skills-serving:** satisfy megalinter (bandit + flake8) in skill-finder scripts ([362c97a](https://github.com/apigee/devrel/commit/362c97a59d839054811a8c6c97c2843ec1da7387))
* **apigee-skills-serving:** unwrap isort imports for CI's line-length=100 ([11d54be](https://github.com/apigee/devrel/commit/11d54be837b5c57d9551cac92a1c7409d968531e))
* **ci:** pin release-please-action to commit sha ([a42099a](https://github.com/apigee/devrel/commit/a42099a47ba79e68bedaef35af3a118dfd5a41e0))
* **ci:** update release-please workflow token and inputs ([d86b852](https://github.com/apigee/devrel/commit/d86b852557f62fa03bd1c08003dc89e13acdf2f4))
* **ci:** update release-please workflow token and inputs ([1f5c939](https://github.com/apigee/devrel/commit/1f5c9395cbb6128c2198621296047ad7472cec3c))
* fixed bandit errors ([063fa31](https://github.com/apigee/devrel/commit/063fa317ecc8cd8ba03293899677907292233104))
* fixed pylint issues ([f6f7e9a](https://github.com/apigee/devrel/commit/f6f7e9a658e0ea486caf77daa3bf6ed885dc996e))
* greedier match to support local vs pipeline exec ([1a52340](https://github.com/apigee/devrel/commit/1a523405a777142f22d97cbaee39aa73554c9276))
* greedier match to support local vs pipeline exec ([eebd80e](https://github.com/apigee/devrel/commit/eebd80e35542b5f657444badd317d75b38788b56))
* **pipeline:** change config extension to support new version of commitlint ([7b7e9d5](https://github.com/apigee/devrel/commit/7b7e9d5d55214887d002709b29cb9f4247296e14))
* **pipeline:** isolate sackmesser re-import config and upgrade pipeline runner to Go 1.24 ([26580a5](https://github.com/apigee/devrel/commit/26580a5590abbd56a84ebb5cfe63f98141f84be0))
* **pipeline:** isolate sackmesser re-import config and upgrade pipeline runner to Go 1.24 ([2606338](https://github.com/apigee/devrel/commit/26063386598d1db7f1819526f1b2bc342532e6e5))
* **pipeline:** resolve nightly pipeline timeout and sub-project failures ([d0edca9](https://github.com/apigee/devrel/commit/d0edca9ea5ea359ed8db8dcc335c813f30f83791))
* **pipeline:** resolve nightly pipeline timeout and sub-project failures ([ef6b675](https://github.com/apigee/devrel/commit/ef6b675bba61cdf40d753c079003530681f5bc3f))
* **pipeline:** resolve remaining failures in data-api, southbound-mtls, sackmesser, and grpc-http-gateway-generator ([2561372](https://github.com/apigee/devrel/commit/2561372ec1d4a7303a1ab6abd325d6270b126710))
* **pipeline:** resolve remaining failures in data-api, southbound-mtls, sackmesser, and grpc-http-gateway-generator ([f5d3614](https://github.com/apigee/devrel/commit/f5d3614e4d12d85406ed514c76f0db75871d8ad1))

## [1.21.0](https://github.com/apigee/devrel/compare/v1.20.0...v1.21.0) (2024-12-20)


### Features

* add curl to Docker image ([e1c307e](https://github.com/apigee/devrel/commit/e1c307e6dc1659cd164a0fdf6ae13b046e31774b))
* add docker to image ([a4c4f8d](https://github.com/apigee/devrel/commit/a4c4f8df47687661bf786dec8ec507793f56aab0))
* allow for selective pipeline ([3b93916](https://github.com/apigee/devrel/commit/3b93916de0a2fbfb81d8f15e3861642d20dfbe24))
* base pipeline builder off alpine ([141cbc3](https://github.com/apigee/devrel/commit/141cbc36aa3b5eb79a0b2a5d0528a4252184e326))


### Bug Fixes

* add --no-gpu to fix puppeteer regression in alpine ([6c3ada5](https://github.com/apigee/devrel/commit/6c3ada5ad94d32109e9dafcd30a1ec5cf5efa03a))
* add dbus to chromium ([e30621b](https://github.com/apigee/devrel/commit/e30621bbe2bb4fb914e04d724327fd67cb938620))
* broken link linter fix ([eef26f4](https://github.com/apigee/devrel/commit/eef26f445eb9e7479035ac5f19bdebd9f5031e26))
* clean up ([9a3a12b](https://github.com/apigee/devrel/commit/9a3a12b7d63a1fe92c409aa188b88c85d580b1ef))
* deprecate GCR repo ([6dbcc00](https://github.com/apigee/devrel/commit/6dbcc00354d97b046691b4090d77043fac67eae4))
* proper error handling ([b2d2568](https://github.com/apigee/devrel/commit/b2d25685a8d7082ad7d96867d500b003947a6564))
* proper error handling ([6446826](https://github.com/apigee/devrel/commit/6446826e934e8266d3a18cddba25a36f7bb87bfa))

## [1.20.0](https://github.com/apigee/devrel/compare/v1.19.0...v1.20.0) (2024-11-20)


### Features

* add reference openapi mock apiproxy implementation ([1bc7966](https://github.com/apigee/devrel/commit/1bc79663728d044b96d583507658a59dc97d7494))


### Bug Fixes

* added more fault names ([31628f7](https://github.com/apigee/devrel/commit/31628f7fa65e41a99159a4d487761986bc24ba4f))
* make proxy main XML file as minimal as possible ([ef36ce5](https://github.com/apigee/devrel/commit/ef36ce5507505b265e635d4c05f91f1d393cd71c))
* use APIGEE_X_HOSTNAME env var ([1eb0d1a](https://github.com/apigee/devrel/commit/1eb0d1ac222d7a937e69cfb970d1bc9dc2aa0ed8))

## [1.19.0](https://github.com/apigee/devrel/compare/v1.18.1...v1.19.0) (2024-07-11)


### Features

* deploy grpc gateway to cloud run with an apigee proxy ([5e5a9ed](https://github.com/apigee/devrel/commit/5e5a9edd78b361aa9c94ef625953119d93bd1cea))
* initial import grpc-gateway-generator ([18c2bc8](https://github.com/apigee/devrel/commit/18c2bc864955e140fcec6dffbe2e1ff0ed786c9f))
* pipeline.sh for gRPC gateway generator ([134af47](https://github.com/apigee/devrel/commit/134af47eb1fab2770eefe569d82f0bffa9e10208))
* updated the sequence diagram ([3f9ec2b](https://github.com/apigee/devrel/commit/3f9ec2b6d84abbebe71d6debdbfd431cea70dc59))


### Bug Fixes

* cURL fail for pipeline.sh ([328b46b](https://github.com/apigee/devrel/commit/328b46bc07c4fb326db6839bb13dfdb2329e15f1))
* use correct project fwhen checking forartifact registry ([a86206b](https://github.com/apigee/devrel/commit/a86206bfc019a33b7aa17d96fbd847f36782905e))
* use existing service account and switch the gcp project for artifact registry and run ([12838bc](https://github.com/apigee/devrel/commit/12838bc2b9b5f65598c872e622ffce66a0a4dbfb))

## [1.18.1](https://github.com/apigee/devrel/compare/v1.18.0...v1.18.1) (2024-06-17)


### Bug Fixes

* fixed distutils module issue ([1d0c6f7](https://github.com/apigee/devrel/commit/1d0c6f7dbd014672ba8540d38dadb3138f573042))
* gcp sa flow key cleanup ([1d000aa](https://github.com/apigee/devrel/commit/1d000aa6212fb506a633b22cfc6f84b9d79fc7cd))

## [1.18.0](https://github.com/apigee/devrel/compare/v1.17.0...v1.18.0) (2024-03-25)


### Features

* added offboard option to delete proxy, gcp metrics and dashboards ([4e1b9cc](https://github.com/apigee/devrel/commit/4e1b9cccd19aff3e380fec783f14f81dad6d2e73))
* added support for ADC and option to store scan output data in gcs or local file ([9218f64](https://github.com/apigee/devrel/commit/9218f64247864495948f80252cebfda436ce4872))
* enable monitoring dashboard and alerting policy ([77ccf13](https://github.com/apigee/devrel/commit/77ccf13f8e5fa2f3681c65ed8844411f11f7ab4f))
* push data to stackdriver ([4bdab1a](https://github.com/apigee/devrel/commit/4bdab1a17f6e0a38d5fd074a6690b2821abe2e78))
* remove configurable proxy generator because of deprecation ([f8c84e7](https://github.com/apigee/devrel/commit/f8c84e753fa6d3a8e86d5a6d9c2d1e7676931ecc))
* updated arguments and enabled gcs for outputs ([f399e70](https://github.com/apigee/devrel/commit/f399e70c1ab4478d7c570b8f151382b00457d4c4))


### Bug Fixes

* added install gcloud beta component in pipeline.sh ([a0ec366](https://github.com/apigee/devrel/commit/a0ec366159f4981966b4063c05d9a4d5c52c10fb))
* fixed create notification channel script ([87e2d55](https://github.com/apigee/devrel/commit/87e2d55e913e28588d7eb88bba6dfb3d7da3229a))
* fixed linting and license headers ([f8333ef](https://github.com/apigee/devrel/commit/f8333ef98f28f044385ba0498c0e9f4e363d7e64))
* fixed pipeline.sh ([0d75949](https://github.com/apigee/devrel/commit/0d75949453a92728450829aca8f1605076ef6ccc))
* fixed README.md and get_status function ([258928f](https://github.com/apigee/devrel/commit/258928fbe1d43cf23c3cb96904428497a92a5b50))
* updated README and logger prints ([6746a8c](https://github.com/apigee/devrel/commit/6746a8ced7112f3586f62323ac8c7cc262ec7bb9))
* updated requirements.txt and utilities.py ([7f4e8e6](https://github.com/apigee/devrel/commit/7f4e8e6fd2724e2cf2e1ccf41efd2d34247c2333))

## [1.17.0](https://github.com/apigee/devrel/compare/v1.16.0...v1.17.0) (2024-01-26)


### Features

* bump MVN plugin versions in sackmesser ([bdc8ca9](https://github.com/apigee/devrel/commit/bdc8ca9cd112224e9d03a4c3663496dd874822d3))
* remove kvm-admin API polyfill as it's now supported in the product for a while ([524afe6](https://github.com/apigee/devrel/commit/524afe65966a50ecb4d27871bbfc8cabf4538966))

## [1.16.0](https://github.com/apigee/devrel/compare/v1.15.1...v1.16.0) (2024-01-24)


### Features

* added run_parallel functions and logger for logging ([75ad51c](https://github.com/apigee/devrel/commit/75ad51c6c24c1fb8d669c72e87e99c2ce458ad78))
* added support for multiple proxy split ([2e30f5e](https://github.com/apigee/devrel/commit/2e30f5e2dac846b9dd001b3470da6d8b6de152ad))
* moved proxy bundle ([7c50710](https://github.com/apigee/devrel/commit/7c50710e679f13e3850dcb3957f88f3527367f3a))
* request payload converted to json & added json threat protection policy ([4bf4115](https://github.com/apigee/devrel/commit/4bf41157e659bcee0525e4a7ea49120167f31940))


### Bug Fixes

* added venv in pipeline.sh ([1db14cc](https://github.com/apigee/devrel/commit/1db14cc9f33fa94d500f96ea44c8f111d09fc3e0))
* added virtualenv to pipeline.sh ([a9ccfe8](https://github.com/apigee/devrel/commit/a9ccfe8339ecdde042a83a83761e1a4bcb6a201d))
* deleted jar files and updated dependencies ([5b5b4e5](https://github.com/apigee/devrel/commit/5b5b4e5212cb8a6bddd98494227b9b6bde2df9e9))
* fixed _cached_hosts issue ([0131a34](https://github.com/apigee/devrel/commit/0131a3446db32c334a77e471d5b2e3d6b303170e))
* fixed the target proxy Apigee type ([3b0dcc5](https://github.com/apigee/devrel/commit/3b0dcc5b3a5751a048537a0d2830724afc028127))
* removed csv headers from read rows ([83f4c98](https://github.com/apigee/devrel/commit/83f4c9865ee8ce496251d47a967229503f798791))
* updated library to gson ([4f0be35](https://github.com/apigee/devrel/commit/4f0be35687e5bdb89ab6e5f3f4043dd5345cd9c5))

## [1.15.1](https://github.com/apigee/devrel/compare/v1.15.0...v1.15.1) (2023-10-18)


### Bug Fixes

* change policy name for consistency ([31e3895](https://github.com/apigee/devrel/commit/31e3895f26041a4f3465ec7426838e94c52cdfc1))
* failing nightly because of jenkins version incompatibility ([d0ffaf1](https://github.com/apigee/devrel/commit/d0ffaf1d27ad0eee6981abb77b3b1c2ffa028bad))
* fix javax-mail-api jenksin pugin version ([adcbd19](https://github.com/apigee/devrel/commit/adcbd195535026ee768757911a14939d86cbbcb6))
* modification after review of the reference ([1815507](https://github.com/apigee/devrel/commit/18155077fbd5316a18ac6e2f9a67952239f7c527))
* rename flow callout policies for consistency ([5eabb2b](https://github.com/apigee/devrel/commit/5eabb2bf1bc85f3060a1a3e4e07abb9aa0a5c25f))

## [1.15.0](https://github.com/apigee/devrel/compare/v1.14.0...v1.15.0) (2023-09-25)


### Features

* updated gitingore ([a5c11b2](https://github.com/apigee/devrel/commit/a5c11b23f01531dbc6e44f3a74b935d014bba268))


### Bug Fixes

* added minor fixes to api re-deployment ([ef438a2](https://github.com/apigee/devrel/commit/ef438a21f762f5f60e61ae4e46e4bac9af6c6526))

## [1.14.0](https://github.com/apigee/devrel/compare/v1.13.0...v1.14.0) (2023-09-20)


### Features

* added javacallout build to pipeline ([4590268](https://github.com/apigee/devrel/commit/4590268294aa7057fdd73244168c1f8f40010a7e))
* added the java-callout resource for target server validator ([143d27d](https://github.com/apigee/devrel/commit/143d27dc89e8b1ea635037196992d809eeed64f0))
* Added wrappers for target-server-validator ([da88426](https://github.com/apigee/devrel/commit/da8842641e32ebd0896e6bbeaff7710f1ae1fb0b))
* disabled mypy check ([ec60898](https://github.com/apigee/devrel/commit/ec6089814159e5f427aa5b75b9b9958afdcc5475))
* renamed wrappers ([4f6b06f](https://github.com/apigee/devrel/commit/4f6b06f6befe2796439a494403fb696e51c0c4de))
* updated in-solidarity.yml ([a83d4b0](https://github.com/apigee/devrel/commit/a83d4b018fcdb2fa71945e68e811c6d4967e420b))


### Bug Fixes

* addressed PR comments ([2d9387a](https://github.com/apigee/devrel/commit/2d9387af1f71b67b16e3c3aa8cd9301c22510ec3))
* Fixed CODEOWNERS file ([733a807](https://github.com/apigee/devrel/commit/733a807788c39677bf93f83d204521c4f584fffc))
* fixed CODEOWNERS, Readme ([18dfdb6](https://github.com/apigee/devrel/commit/18dfdb688f5749d1200afb051e09807d6d08a355))
* fixed java , python lint issues ([541877d](https://github.com/apigee/devrel/commit/541877dd4555f6b3566ae92a5c882a76c9d1766d))
* fixed policy naming & gitignore ([a56f446](https://github.com/apigee/devrel/commit/a56f446be3e740dec9b26d74966c653946ba9993))
* fixed PR comments ([8efa176](https://github.com/apigee/devrel/commit/8efa176bae176173f7d239939b2c3ceb554df17d))
* fixed pyline issues ([6d17716](https://github.com/apigee/devrel/commit/6d177168406a4a3e573301d329b0e11102e6af57))
* fixed pylint errors ([f05d807](https://github.com/apigee/devrel/commit/f05d807f532782c221e295a768e7a3b79219ee42))
* only try to delete untagged images ([38754e0](https://github.com/apigee/devrel/commit/38754e0c38f26509da42635b9802dcbbc3788d43))

## [1.13.0](https://github.com/apigee/devrel/compare/v1.12.0...v1.13.0) (2023-08-17)


### Features

* added missing licenses ([cf6d1ff](https://github.com/apigee/devrel/commit/cf6d1ff5cdb940de93b9fa9c7a97aaaaacd3dffa))
* added pip package install to pipeline-runner ([06fd5fa](https://github.com/apigee/devrel/commit/06fd5fa70278c2b20c1defb6240389aa0811fcc0))
* Added proxy-endpoint-unifier source ([d9489f2](https://github.com/apigee/devrel/commit/d9489f281a150604a2ebff532e7517e6fa6491e1))
* added support for PostClientFlow ([d80c5b4](https://github.com/apigee/devrel/commit/d80c5b4b7e255ae7f0bba5d7221fa0f5c72495ab))
* added test scripts for proxy-endpoint-unifier ([740316e](https://github.com/apigee/devrel/commit/740316e0c2a9413a47484a18c3a0d9c0fcd343a8))
* added zip packaged to pipeline runner ([af3e94e](https://github.com/apigee/devrel/commit/af3e94ecb7a5c3851e478c0099c5a48d69c2c2dd))
* addressed flake8 for main proxy-endpoint-unifier wrapper ([18badee](https://github.com/apigee/devrel/commit/18badeef1adad545e94bec8374cd22ca554990a9))
* addressed flake8 for utils proxy-endpoint-unifier wrapper ([b812452](https://github.com/apigee/devrel/commit/b81245213b2653b7595652dfa79326e9d96f0355))
* addressed flake8 for xorhybrid proxy-endpoint-unifier wrapper ([7ccef07](https://github.com/apigee/devrel/commit/7ccef07a097041fc323388433dce7f8abca32a8a))
* fixed shell lint and updated README.md ([f3ff9a0](https://github.com/apigee/devrel/commit/f3ff9a01f28e9c015b16da09df61f98bb9b0f127))
* modified pipeline.sh & README ([fd3ba09](https://github.com/apigee/devrel/commit/fd3ba097b36aa6f311160f1af690b57cde934470))
* removed comments & added newlines in the proxy-endpoint-unifier wrapper ([b39a38f](https://github.com/apigee/devrel/commit/b39a38fed5bbb05f22c3e84771aca68cc0d6b938))
* updated CODEOWNERS ([655e5af](https://github.com/apigee/devrel/commit/655e5aff29d6a0273fefbf87b919b5dc3a9cce09))
* updated Licenses in the proxy-endpoint-unifier wrapper ([a7c8a03](https://github.com/apigee/devrel/commit/a7c8a030e40e55aede631d5df438265012ac7ddd))


### Bug Fixes

* added execute permissions on pipeline.sh ([cbae732](https://github.com/apigee/devrel/commit/cbae7326cf2475efddc21a018034cc85a40d0512))
* added support for FS read when proxy root xml is empty ([f821756](https://github.com/apigee/devrel/commit/f82175625f80d44fdeb78f25788d5846c56042a2))
* addressed PR comments ([d2db718](https://github.com/apigee/devrel/commit/d2db7181d950b742641b36ad9f2e55a63900cc92))
* changes to proxy endpoint unifier readme ([b245415](https://github.com/apigee/devrel/commit/b245415ceac9fce9b5247d6261497058faf9fe79))
* removing manifests , fixing Cache Policy & target endpoint ([5f92893](https://github.com/apigee/devrel/commit/5f92893d1fe0fdcc164feea9ff41d7595e6477d9))

## [1.12.0](https://github.com/apigee/devrel/compare/v1.11.0...v1.12.0) (2023-08-08)


### Features

* cloud build job to delete stale image artifacts ([2e1e923](https://github.com/apigee/devrel/commit/2e1e923e46d5e8405edd513253c9ac83804c4d55))
* fix semantic changes from httpbin to mocktarget ([87a376f](https://github.com/apigee/devrel/commit/87a376f93f041ec7d91c36ffc854250890d278cd))
* remove hackish fix since mocktarget now supports query param args ([e4c2280](https://github.com/apigee/devrel/commit/e4c2280f3dc736bba4a05f9ba6f97c4c2afadb3f))
* replace httpbin with mocktarget for identity facade and envoy quickstart ([b3fcfb9](https://github.com/apigee/devrel/commit/b3fcfb91a8afd126fca0588cd5c2e1375d243c24))
* replace httpbin.org with mocktarget.apigee.net ([58a8185](https://github.com/apigee/devrel/commit/58a81857cb4fdff4edaa6542aeb32707eefb3d48))

## [1.11.0](https://github.com/apigee/devrel/compare/v1.10.1...v1.11.0) (2023-07-05)


### Features

* bump hybrid quickstart to 1.10.0 ([7271b8f](https://github.com/apigee/devrel/commit/7271b8f6dd50ba1963463b9310e2840002a0c103))


### Bug Fixes

* bump jenkins version to 2.346.3 and update plugin version ([1f49f8c](https://github.com/apigee/devrel/commit/1f49f8c9ecfe8f80268b58aea9b63f7083332493))

## [1.10.1](https://github.com/apigee/devrel/compare/v1.10.0...v1.10.1) (2023-06-20)


### Bug Fixes

* **data-api:** remove nullable fields from data-api test cases ([7767d7b](https://github.com/apigee/devrel/commit/7767d7bb86ad5823fb6a5b037a0a06c376f6dca5))

## [1.10.0](https://github.com/apigee/devrel/compare/v1.9.1...v1.10.0) (2023-05-26)


### Features

* introducing eventarc apihub reference ([45e087d](https://github.com/apigee/devrel/commit/45e087d50e7088c339823cb47d6ecb7cdefdc60c), [a227b22](https://github.com/apigee/devrel/commit/a227b227364fd1641ba0549fc1b14a4c21d56041), [a4293be](https://github.com/apigee/devrel/commit/a4293be3c7fa9eb36dbfe1c68653c6cc61077418), [1705882](https://github.com/apigee/devrel/commit/17058829560253f727571c5979a05e990102ca26))

## [1.9.1](https://github.com/apigee/devrel/compare/v1.9.0...v1.9.1) (2023-05-23)


### Bug Fixes

* **hybrid-quickstat:** add org-scoped UDCA SA binding ([eba3ab6](https://github.com/apigee/devrel/commit/eba3ab6d95d393785d43ae832d8ca85ecaa49e7c))

## [1.9.0](https://github.com/apigee/devrel/compare/v1.8.0...v1.9.0) (2023-05-19)


### Features

* bump hybrid 1.9.2 plus local httpbin demo service ([da8b052](https://github.com/apigee/devrel/commit/da8b052b47b8809522daabefc720706477267491))


### Bug Fixes

* removing deprecated API, no longer needed for Apigee hybrid ([2cd7190](https://github.com/apigee/devrel/commit/2cd71903cf603d410f237c80b675fc440b7be44b))

## [1.8.0](https://github.com/apigee/devrel/compare/v1.7.0...v1.8.0) (2023-02-08)


### Features

* added unsupported apis in report ([0f7e994](https://github.com/apigee/devrel/commit/0f7e994dc4bda25a58390d635704a083e0df37ee))


### Bug Fixes

* remove heading named unsupported ([c7b960f](https://github.com/apigee/devrel/commit/c7b960f448b2c3006e43a131bbff1f4d4e002fd1))
* report data representation changed ([35cd4ca](https://github.com/apigee/devrel/commit/35cd4ca13d694a602bb142e335081684aa68050b))
* user details in report ([173c65c](https://github.com/apigee/devrel/commit/173c65c9bce404109b440cbe3d6348d1bcee7633))

## [1.7.0](https://github.com/apigee/devrel/compare/v1.6.1...v1.7.0) (2022-12-20)


### Features

* bump sackmesser docker image to latest versions ([351279d](https://github.com/apigee/devrel/commit/351279d9b8870bf00ebb351912d2dd6707c21d6e))


### Bug Fixes

* reference Apigee jars for Java callout example ([565d928](https://github.com/apigee/devrel/commit/565d9284e6e069b5b82a8ee715ddd26f06fd7738))

## [1.6.1](https://github.com/apigee/devrel/compare/v1.6.0...v1.6.1) (2022-12-09)


### Bug Fixes

* bump hybrid quickstart to latest 1.8.3 ([a2bd699](https://github.com/apigee/devrel/commit/a2bd699370dfa5f63e144900e01be2d92b4b455d))

## [1.6.0](https://github.com/apigee/devrel/compare/v1.5.0...v1.6.0) (2022-12-08)


### Features

* move sackmesser to Apigee API for CRUD on kvm entries in Apigee (breaking for hybrid &lt;1.8) ([93bb22e](https://github.com/apigee/devrel/commit/93bb22e73a8585c2260db6e102693811d5dca8a3))


### Bug Fixes

* force token refresh in pineline.sh ([978181e](https://github.com/apigee/devrel/commit/978181e9c77c3db364bb1b364fe13c077192bc61))
* more aggressive gcloud token refreshes ([63ad536](https://github.com/apigee/devrel/commit/63ad53601671568b029ba9ce60a126d0b649ab87))
* more aggressive token refresh for recaptcha example ([bdcdef2](https://github.com/apigee/devrel/commit/bdcdef241adff69573b8e97a73c435f1c9332832))

## [1.5.0](https://github.com/apigee/devrel/compare/v1.4.0...v1.5.0) (2022-12-06)


### Features

* add styling to kvm notes ([6c928da](https://github.com/apigee/devrel/commit/6c928da8ee8f516d57f152dc6a5ffc22aa14eb3a))
* adding google authentication to templating ([802e7c4](https://github.com/apigee/devrel/commit/802e7c41660627ec343950afe63908ef8109f92c))
* adding only caches listing capability for apigee x reporting ([b35ad02](https://github.com/apigee/devrel/commit/b35ad0267b9ff8d69d5dec42bf58b297d63e1f62))
* allow for wildcard path matching in endpoints importer ([d66d197](https://github.com/apigee/devrel/commit/d66d1975a5ced754dde00f1571633c0a50f6d2ac))
* cloud endpoints importer ([89a0258](https://github.com/apigee/devrel/commit/89a0258e578a901d90ba3ab3cd14713a731ebeef))
* OAS client authentication ([50b489e](https://github.com/apigee/devrel/commit/50b489e51f4bc625cd662a0dd8d174d6806743ad))
* root-level target backends ([22b4f52](https://github.com/apigee/devrel/commit/22b4f52b31be9054cc907667cf55e94fd5b994c8))


### Bug Fixes

* api products table formating ([657708a](https://github.com/apigee/devrel/commit/657708a0c58a52f1804ded7e24659367fe185cf7))
* change yq version in pipeline-runner ([c8e7b80](https://github.com/apigee/devrel/commit/c8e7b80720512ccfe910f1cb470689cb3d32fd8a))
* jq error for non existing files ([49a2379](https://github.com/apigee/devrel/commit/49a2379446f82bc44c07888c8e0ff9577ff98070))
* jq error in apiproducts.sh ([dd17a62](https://github.com/apigee/devrel/commit/dd17a62cca27d2487e24ac4b2d9892bb6de10a30))
* jq error on developers.sh ([1b2fdf7](https://github.com/apigee/devrel/commit/1b2fdf713d237a1bc775da864f10e2c039204dca))
* refactor code ([852a2e9](https://github.com/apigee/devrel/commit/852a2e9e4e2e2426613bc977d6a5587416af5240))

## [1.4.0](https://github.com/apigee/devrel/compare/v1.3.0...v1.4.0) (2022-10-31)


### Features

* bump hybrid quickstart to 1.8.2 ([8b0e3ad](https://github.com/apigee/devrel/commit/8b0e3adb3c44534d7847fa989e02ecd1f5d24424))

## [1.3.0](https://github.com/apigee/devrel/compare/v1.2.0...v1.3.0) (2022-09-30)


### Features

* bump hybrid quickstart to 1.8.1 ([407ffe4](https://github.com/apigee/devrel/commit/407ffe4ef576e1a3ca26b6800ba67a6bd5944f9f))

## [1.2.0](https://github.com/apigee/devrel/compare/v1.1.2...v1.2.0) (2022-09-28)


### Features

* reporting enhancements for OPDK ([ad3113a](https://github.com/apigee/devrel/commit/ad3113a0a69c9de73104bde19e45465bcb59567d))

## [1.1.2](https://github.com/apigee/devrel/compare/v1.1.1...v1.1.2) (2022-09-22)


### Bug Fixes

* improved error handling on x trial provisioning script ([c9bbafa](https://github.com/apigee/devrel/commit/c9bbafac7d15fafd73b6017ec7754f5c19c6b93c))

## [1.1.1](https://github.com/apigee/devrel/compare/v1.1.0...v1.1.1) (2022-09-16)


### Bug Fixes

* bump all jenkins plugin versions ([26fc286](https://github.com/apigee/devrel/commit/26fc2863dc5253e99467bb2d984981d88c7bbd58))
* resolved jenkins cicd example dependency conflict ([6a2d1e9](https://github.com/apigee/devrel/commit/6a2d1e936742144175e8aa5365560685f5411609))

## [1.1.0](https://github.com/apigee/devrel/compare/v1.0.1...v1.1.0) (2022-09-01)


### Features

* bump hybrid quickstart to 1.8 with Apigee ingress ([7c4ffe9](https://github.com/apigee/devrel/commit/7c4ffe956fbf4df3afa4ca8d05ce9f188885f5d5))


### Bug Fixes

* add retry for wildcard gateway install ([d10cd87](https://github.com/apigee/devrel/commit/d10cd879515f280f752e88644872e5878cdb2ddf))

## [1.0.1](https://github.com/apigee/devrel/compare/v1.0.0...v1.0.1) (2022-08-26)


### Bug Fixes

* typo in Sackmesser Deploy ([864c7e3](https://github.com/apigee/devrel/commit/864c7e3cc2ffdc0f869ebc115a35ffc505c9d8e1))

## 1.0.0 (2022-08-19)


### ⚠ BREAKING CHANGES

* releases for Apigee DevRel

### Features

* add mvn config plugin to cicd pipeline example ([6ed918d](https://github.com/apigee/devrel/commit/6ed918d071053eafc465b50850e6562564761bbb))
* add support for opdk ([8f7f16b](https://github.com/apigee/devrel/commit/8f7f16b0b2184574f1c1040571678aaebb05bcb9))


### Bug Fixes

* add the legacy ingress gateway flag to asmcli ([cf549fc](https://github.com/apigee/devrel/commit/cf549fce4cdc49a1dc8e98fc7583104bc7de733a))
* bump hybrid from 1.7.2 to 1.7.3 ([58c974b](https://github.com/apigee/devrel/commit/58c974bccd45c5ac8160b036301d720243e1e614))
* Fix jenkins plugin version resulution for matrix-project ([73bc9f8](https://github.com/apigee/devrel/commit/73bc9f81b1a3e2a8c915dc57a5750fcf6be5c05b))
* increase timeout for waiting for setup job ([7749b66](https://github.com/apigee/devrel/commit/7749b66caa78a96db0f52ce0225c88aa1313d3cb))
* plugin dependency for jenkins example ([82901e6](https://github.com/apigee/devrel/commit/82901e6e237cce3e0f531aeceb3edbd98289c404))


### Miscellaneous Chores

* releases for Apigee DevRel ([77c3e84](https://github.com/apigee/devrel/commit/77c3e845e6aafbfed8403ddcf8dc567b4b8bc4c0))
