# Changelog

All notable changes to this project will be documented in this file.

## [0.91.94](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.93...surrogacy-crm-platform-v0.91.94) (2026-12-29)


### Features

* add a default-off switch for retention purges ([#896](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/896)) ([06a8fb5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/06a8fb57708c17109cd085094cf23fe9d36c5c58))


### Bug Fixes

* keep records under legal hold when staff delete records ([#906](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/906)) ([d282399](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d2823996da0c171957cd9002a3e3d6b9c6720b91))
* keep saved campaign filters and load the campaign when the editor opens ([#907](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/907)) ([6699b98](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6699b9869d126d1a15db309e171f5116d1988321))
* keep tasks when their Google copy is deleted ([#904](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/904)) ([1b12922](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1b12922572482df8d0949c39f9ebe65af243aade))
* recognize short and polite opt-out replies ([#899](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/899)) ([025514b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/025514bbff3798dd429d48bb0c9ad4009e2515eb))
* reduce duplicate queries and requests on lists, permissions and notifications ([#893](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/893)) ([f7c2018](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f7c2018612863ccbafc3c213f5fed81dc1425a7a))
* send API reads without extra request headers ([#901](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/901)) ([a20f3a1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a20f3a164f6db4672c2fba12922b1e78d16580fa))
* use one organization lookup for queue members ([#898](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/898)) ([1e39e60](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1e39e60f958fc54a56039610100208b819dd626c))
* use shared access checks for tasks and the journey PDF export ([#900](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/900)) ([41fe1f8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/41fe1f84a4c7d7358957259990bccaa96079c034))


### Maintenance

* faster backend CI groups, isolated worker databases, and patched web packages ([#890](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/890)) ([60a8098](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/60a80981e5c7b66085bd72fb0306d15422ccfce5))
* remove generated output files ([#895](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/895)) ([ad4e80e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ad4e80e29824a630ef27f6148052b4419697c4ce))
* set the worker memory default to 1 GiB ([#903](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/903)) ([5b8d436](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5b8d43630bbd773c410883d9b867055fabcd610e))
* update dependencies, build with Turbopack and compress API responses ([#894](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/894)) ([7fc8393](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7fc8393981f74573baecebab859a41ff90217402))
* use the ZAP baseline exit code in CI ([#902](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/902)) ([dcc709b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dcc709b1baeac56bd9dae05b7c932ceaf05cf5e6))

## [0.91.93](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.92...surrogacy-crm-platform-v0.91.93) (2026-12-18)


### Bug Fixes

* put service flags before --container in the API deploy step ([#888](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/888)) ([6d35a56](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d35a56fe0eaecb6ebe046ace64a8b2113222df7))

## [0.91.92](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.91...surrogacy-crm-platform-v0.91.92) (2026-12-18)


### Bug Fixes

* use non-capturing groups in the Cloud Armor deny patterns ([#886](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/886)) ([6c1752e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6c1752ef9532f7f2918dacb98ade4cac0871d958))

## [0.91.91](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.90...surrogacy-crm-platform-v0.91.91) (2026-12-18)


### Bug Fixes

* run the API as one process and move blocking work off the event loop ([#883](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/883)) ([bf15cf6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf15cf6008a21478aa90d1ed9aa824890f51b75a))
* stop duplicate-key job errors, keep emails out of logs, and move Meta tokens out of URLs ([#882](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/882)) ([5e48d76](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5e48d7635f7c6e0a0b195c919b30ec65e491fe4f))
* stop polling after session expiry, recycle WebSockets cleanly, and fix the match prefetch 403 ([#884](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/884)) ([d0c339f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d0c339fb10987f4d18db86ab2fb2091998cf4906))


### Maintenance

* always-on API CPU, Cloud SQL maintenance window, Cloud Armor in preview, and new alerts ([#885](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/885)) ([d7d145a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d7d145a52552c9fc1764a2395c44526be0f1282a))
* drop the single-baby delivery columns ([#880](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/880)) ([373a7d5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/373a7d5a8bc5186ee7c6ef074b75486bc26e7af8))

## [0.91.90](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.89...surrogacy-crm-platform-v0.91.90) (2026-12-17)


### Features

* record delivery details for each baby and let intended parents at Delivered accept a match ([#874](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/874)) ([11c1a8e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/11c1a8e0bddbd77a61682e5257a16786278116b7))


### Bug Fixes

* consolidate validated fixes from bot PRs [#868](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/868) [#869](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/869) [#870](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/870) [#871](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/871) ([#872](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/872)) ([3279fa6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3279fa68a5d10490b631c90f7fdc5210973f8f63))
* keep tokens, URLs and provider text out of logs and Sentry ([#877](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/877)) ([e947da0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e947da046f571fa91f9a12e87624bde2b3fbf1cf))
* provider error storage, inline edit focus, match title layout, and Terraform Redis and load balancer settings ([#878](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/878)) ([8405e71](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8405e71fd11a7b1845aca2c28d27600df239afc4))
* upgrade dependencies past open security advisories ([#875](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/875)) ([e148e83](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e148e83c9e5b9b121fe9070d35a59d031c7db339))


### Maintenance

* move the web and API dependencies to their latest versions ([#876](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/876)) ([a31416d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a31416da808e77f3dd3ac844483ff0913371ee84))

## [0.91.89](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.88...surrogacy-crm-platform-v0.91.89) (2026-11-07)


### Bug Fixes

* consolidate validated fixes from bot PRs [#852](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/852) [#853](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/853) [#854](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/854) [#857](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/857) [#866](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/866) ([#867](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/867)) ([26d0cfd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/26d0cfdb43b68d33d7f4156d06837f3cbb917b20))


### Maintenance

* speed up CI with balanced shards, area skips, and cache fixes ([#855](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/855)) ([9480d6d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9480d6d3d0e596862f3e41b67e5a6b1c873a1ad3))

## [0.91.88](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.87...surrogacy-crm-platform-v0.91.88) (2026-11-01)


### Bug Fixes

* dependency advisories, integration health and donor import query batching, and bell tooltip ([#849](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/849)) ([3850109](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/385010989465962b935fd0ebe150d3f8624e8045))
* digest action clock, test flake, ticket labels, and dependency advisories ([#839](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/839)) ([ba6d74b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ba6d74bdead5210b8dcfa1c8322a87bcb878b086))
* tolerate app/database clock skew in stage changes and timing tests ([#841](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/841)) ([3fcc9f3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3fcc9f317a7748fdc66c4cef2e2c4a887104d519))

## [0.91.87](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.86...surrogacy-crm-platform-v0.91.87) (2026-10-13)


### Bug Fixes

* keep test phone verification open when only one purpose is stopped ([#827](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/827)) ([822a3c8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/822a3c8d7733c14cfc0ccdc93efafb9afa23ffd4))
* restore CRM reliability under 20-user dashboard traffic ([#830](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/830)) ([8268ea3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8268ea33ebd5552adc6a4ee95168a1f46aea0eba))

## [0.91.86](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.85...surrogacy-crm-platform-v0.91.86) (2026-10-11)


### Features

* email template layouts with an as-sent editor, and the Message Templates library ([#823](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/823)) ([7568350](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7568350587fc2482c6b3c28cee3031efa449f043))


### Bug Fixes

* batch permission queries and preserve worker sweeps ([#819](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/819)) ([a996377](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a99637772c53596c54897f82de64c1a40ee66684))
* batch permission revokes and label workflow conditions ([#826](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/826)) ([dc1c125](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dc1c1255d57b6bacdc715c13ad119b9a60ee001c))


### Maintenance

* agent environment fixes: local CI gates, review standards, test guards ([#815](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/815)) ([ff6f66d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ff6f66d2cddfab57d9d8cc3ff4dfe8dee5ee7921))

## [0.91.85](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.84...surrogacy-crm-platform-v0.91.85) (2026-10-06)


### Features

* share approved surrogates, retain intake access, and record permission migration review ([#810](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/810)) ([13f5e48](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/13f5e485894602de217454aeaa9257dea2fda65b))


### Bug Fixes

* log contact without changing the stage, and allow it in Reschedule Needed ([#808](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/808)) ([849ae4a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/849ae4acdf4f2f8521ebe85bbc43c3726a215601))
* refresh Twilio readiness evidence from the worker before it expires ([#804](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/804)) ([43ee38d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/43ee38d5455764eb0e4d2f580d0abd8661a417ee))

## [0.91.84](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.83...surrogacy-crm-platform-v0.91.84) (2026-10-06)


### Bug Fixes

* share a narrow audit scan across match activity ([#811](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/811)) ([93a7afa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/93a7afa7f0cd51e3a89cb7fb055d02093d163de9))

## [0.91.83](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.82...surrogacy-crm-platform-v0.91.83) (2026-10-06)


### Bug Fixes

* align public form email validation with the API and add a local e2e pilot ([#801](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/801)) ([b7e9fc3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b7e9fc3692b6e9d240667e75262110e305cc9e96))
* bound audit scans in match activity queries ([#809](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/809)) ([01c801b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/01c801b2dc7b4d56f0372384954dbc1c7a592ec1))

## [0.91.82](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.81...surrogacy-crm-platform-v0.91.82) (2026-10-05)


### Features

* prepare private tracing and authenticated Gmail push ([#797](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/797)) ([68bbb8e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/68bbb8e77a64d133f014ad39c83043c8b0dd78b7))


### Bug Fixes

* complete permission v2 handoffs and approved QA fixes ([#800](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/800)) ([6f46071](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6f4607109d4d16fe99b53a3a2f4909f62cca8180))
* enlarge dashboard greeting to balanced size ([#795](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/795)) ([65bca74](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/65bca746e7e90b0da768e31dc06691c589eb07fb))
* repair template test sends and preserve email conversion content ([#793](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/793)) ([d5e096c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d5e096cb220df35f3f828f7035a78689118bf76e))

## [0.91.81](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.80...surrogacy-crm-platform-v0.91.81) (2026-10-04)


### Bug Fixes

* prepare scheduling calendars for production activation ([#792](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/792)) ([2866a6e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2866a6eb6e6b37ab788d24994e66ba10a0283eaa))

## [0.91.80](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.79...surrogacy-crm-platform-v0.91.80) (2026-10-04)


### Features

* compact pipeline settings, matching stage colors, and the organization logo in the sidebar ([e6d8695](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e6d86954a919a7261a90ea58ffdf9cd79f893507))
* drop the flat medical profile columns replaced by medical records ([2317cd2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2317cd23959b9c144d05ad0a041e9088c6c24cea))
* forms and email templates redesign ([a8faf1e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a8faf1e51f85483bee156a3612a5bfbebab936ab))
* rebuild the workflow editor with test runs, undo, drag insert, and step history ([3c6414b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3c6414b258ec1569596841546d7acffe976c471c))
* **web:** greet users by time of day on the dashboard ([e772a87](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e772a87f4ee8d92a1f85f73e2f2ab886fd3e2f92))
* **web:** greet users by time of day on the dashboard ([bef1a04](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bef1a04161f9d5f78fffe9cc15a0db8143a9995f))


### Bug Fixes

* **api:** cap logo pixels before decoding, accept phone JPEGs, and contain local logo deletes ([0ff608c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0ff608c3a472f58d7b8462167a997919a3f744b5))
* **api:** commit signature logo changes together with their audit entry ([7f095b3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7f095b319c90a14e6012cfdfdb8f2fb2c86be86d))
* **api:** declare response schemas for the record scope migration review routes ([9f658de](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9f658de9a6d4d1e263084fe2bab014a5c439c6c8))
* **api:** order the email template body design migration after the flat medical column drop ([8399d4a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8399d4adece1614159e6b8afd53a3b36e975b89a))
* **api:** order the organization logo migration after the email template body design migration ([1d7b030](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1d7b0306b876f0abdf2f7610a59cef9c4fa080ca))
* **api:** order the organization logo migration after the flat medical column drop ([11d4ba1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/11d4ba15bdac741efcf3fb63558848ad94f89222))
* **api:** return the committed default pipeline when concurrent first reads race to create it ([738eed9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/738eed97a6b65387ca1205750abe12999b61accb))
* **api:** stop concurrent first reads from failing on default pipeline creation ([8bc9c44](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8bc9c449851f0e232ba9f35fc8ce6c2c36e65cc9))
* isolate global database checks and balance CI shards ([dbbc70a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dbbc70a351455770fdfbe4648afbc560b9ee9fea))
* **web:** close the phone sidebar on Escape ([d881caa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d881caa072b562c7023e8fe61261d02595b93602))
* **web:** close the phone sidebar on Escape and return focus to its toggle ([c4b69b8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c4b69b8e722a3862df1f3e4923cf1941f5409a66))
* **web:** end long stage slugs with an ellipsis in the pipeline table ([10c9456](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/10c945654202b0e308387327470a326ea920963c))
* **web:** gate sidebar workflows and executions on the real v2 workflow permissions ([507b151](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/507b151ae078b256fbf45804be9c1c6f15c85fea))
* **web:** keep focus on pipeline stages after reordering and removing a stage ([a4247a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a4247a425e4e6cf3fee2bae072f321c525761e32))
* **web:** name journey milestones by label in the remove stage dialog ([9e6730d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9e6730d1aca9aa657793fbaf6e59b0e20b2884c1))
* **web:** reach phone pipeline errors from the save bar and keep focus when opening and leaving a stage ([3bfed52](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3bfed52250a99057e3847541719ea0cced40d004))
* **web:** read pipeline versions from the bare list the API returns ([4f30cb7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4f30cb7673d4199c9c646b5b3252f65547d8e0f2))
* **web:** refresh the signed-in user after settings saves without the full-page loader ([cb625ba](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cb625ba184eec158aa389cbd071471c1b175ecd5))


### Maintenance

* avoid redundant backend coverage reporting ([0e0e062](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0e0e062883a696480adf9a4c5e4665140cc9b9c4))
* **ci:** stop backend test jobs after 10 minutes ([28aa7b4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/28aa7b4ca98e3b5aae80ddaf86e077d57afa61d8))
* **ci:** stop backend test jobs after 10 minutes ([5af3c82](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5af3c82a076bc0c7d570289b5734c227832b583f))
* dedupe the web lockfile after the forms and email redesign merge ([5ad28d2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5ad28d2fdc27f7c311203f99bc06b49bfb8bfe07))
* enable pnpm autoDedupe and drop the removed onlyBuiltDependencies setting ([ee52f2c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ee52f2c159371a6fc3872b5f82c9fa702a2c70d8))
* merge main into worktree-forms-email-workbench ([18a60cb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/18a60cbd4de4e6a0e9883caf73220fcebed51d57))
* parallelize CI and update test tooling ([8752330](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/87523300699322736fe1d82fc5eca6cb4ddb2a45))
* remove expired minimumReleaseAge exclusions ([09cfa88](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/09cfa88371f35c1e8377cbe386785b390a9b17f4))
* shorten CI test critical path ([1c2f4f3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1c2f4f3d0abf117c93cce8ad188a186e0e1d270a))
* silence the pnpm update notice in the web image build ([2835dbc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2835dbccf75252ce47206106c8ae2bf7d4eea242))
* upgrade frontend test tooling ([37edbff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/37edbfff45248f4b81fab19e6a15ff480cf4c2cd))
* upgrade pnpm to 12.9.1 ([9cd8947](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9cd894704fb2fc2a984a728104c930de7ef91453))
* upgrade pnpm to 12.9.1 and fix release follow-ups ([d8febc9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d8febc99bae81abc57b7d4a347984dfebb892ece))

## [0.91.79](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.78...surrogacy-crm-platform-v0.91.79) (2026-10-04)


### Features

* add dated medical records and import flat medical sections ([a42f8ca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a42f8ca53e628d68279a0e74b363f5a3d6b4029a))
* add medical record API client and query hooks ([bcdb20c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bcdb20c5e9c991a02113e0271cefb602ea6269da))
* add medical record history endpoints for surrogates and donors ([9aa14f2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9aa14f20c469a17f2a1e107e1162a054978ea94f))
* **api:** email an opt-in daily digest of open action items and new updates ([ce57c3b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ce57c3bb5ce6ba3e1f7f783e22ab6c8b88de8be7))
* **api:** expose appointment completion and refuse outcomes before the start ([4449098](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/44490980c08772e753bb4077c147e07cef2223de))
* **api:** fire appointment workflows for every scheduling change ([1cd2d90](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1cd2d90ca2f8d1cf3c9768da268841362908a3bf))
* **api:** link notification and digest emails to the exact task, approval, or appointment ([969d0fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/969d0fd991276636a368cb0e9ee50df40d387c93))
* **api:** link public bookings to the record whose email carried the link ([cd949a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cd949a4787d58c037754cbb2055215c8390a33d9))
* **api:** list the workflows that filter on an appointment type name ([5233f72](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5233f72fbac4582e880bc74020702b3cf104113f))
* **api:** return the pending request id on status change notifications ([bd8a337](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bd8a337f6d2c8c7fa02dad5c76a786d56eb134c2))
* **api:** route form submissions from per-form routing settings ([c8e6a8a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c8e6a8a451cffba56e4b6f4315157f2e6e16e528))
* **api:** route legacy submissions when their paused workflow ends without approval ([24f7617](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/24f7617e8975588049ed5429b3f3ab3aeda7ca59))
* **api:** run appointment workflows on the linked surrogate or donor ([3bbf0ac](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3bbf0ac04ed3199a556ccc098a502b12bd65d50a))
* **api:** run workflows hours before an appointment starts or after it ends ([d1d874d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d1d874ddcf37e071779895456233eab2449efa67))
* **api:** split notifications into action items and updates ([1f9681b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1f9681b94ce69cb4038838f23c2056884f90ea2e))
* **api:** turn appointment client emails on or off and pick templates per type ([9cafe38](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9cafe38c3958482fa6a59d402247222c47d8cc39))
* dated medical record history for surrogates and donors ([b1facc6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b1facc67bc3d7144fffe74eca62fefe6be5d4098))
* notification side panel with action tiers, inline actions, and daily digest ([ccb9db1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ccb9db14aa250f26343e62e1bb7cc0e5c50ab29b))
* replace the medical card with dated record history ([5d97105](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5d97105a0d4d956712fb778091d0a15de252dfb3))
* **web:** add the Daily Digest email toggle ([7a3c66a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7a3c66a28510a609ede0ec7d146d6897bab68d07))
* **web:** approve, deny, claim, and complete from the notification panel ([f9cb1a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f9cb1a4690cee17d635868b7d5f085de291fec09))
* **web:** configure appointment workflows by linked record and type ([6732287](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6732287c6ce49b3f6a54e0ab6a5251ef3b0004dd))
* **web:** configure form routing in a Routing tab and review routing in Submissions ([d8d3636](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d8d36367cde3eabbf57a4fbffe90f546b8785fe8))
* **web:** configure the before or after appointment trigger ([885414d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/885414d0906ea2a5ab35df3b08b3751a759972b3))
* **web:** open a new workflow on an appointment trigger and type from a link ([a574c60](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a574c602692e1a017a0e047ddfbc4d659a121b09))
* **web:** open notifications in a side panel with Action needed and Updates tabs ([da86df4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/da86df475c99033a53bf8ca6e683a2662b355a9b))
* **web:** open the exact task, approval, or appointment from a notification ([a49813e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a49813edefdb019ec873f889fa19583727e2e7b4))
* **web:** record Completed or No-show from the appointment dialog ([a153562](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a153562bd2891e60e0d8f58cb16f1297714dcef4))
* **web:** send the booking link's record token with public bookings ([375c0ac](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/375c0acede22a9984b6185976d8dbe928c427476))
* **web:** set client messages and see workflows in the appointment type dialog ([e42b609](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e42b609abb918bbcdf7d687d2dd0896cbbde764c))
* workflow editor, workflow email, and opt-in notification email ([bd938a2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bd938a2df5eaf68a6d102b573097d514ec4e9b01))
* workflow options refresh, scheduling integration, and form routing in Forms ([6fd23c6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6fd23c6647fd53f0c93c0b73da5d960d73e8d396))


### Bug Fixes

* accept plural inch abbreviations in height imports ([acb7658](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/acb765821486a0b45b26eef5af953bbf0e36d0f6))
* allow corrections to imported medical records without a name ([d6a2e89](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d6a2e89e3aa44534bfb8a511f9742863f3fce5b4))
* **api:** assign routing review tasks only to members who can review the submission ([32f1b27](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/32f1b276eb86db6983fab318a6f32553c6bf35d3))
* **api:** close a resumed execution when routing fails after its actions commit ([908581b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/908581b0c77d303636f8f70fe45c13742fb18c81))
* **api:** keep batch cancellations atomic when legacy routing fails ([1dfebdd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1dfebdd951a6f5b358ae98ad90d0d20d46b84d43))
* **api:** keep edited routing workflows visible, bound the repair window, and close retired resumes ([e95c808](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e95c808ab8dff56f75274dab6de8688e15e40d8f))
* **api:** keep routing migration history-safe and conservative, and fix review task gaps ([28f2f13](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/28f2f13e60bc5c908218be244afb9d00b0bec657))
* **api:** keep the ORM model import out of the notifications router ([e0ea0d4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e0ea0d4b8a9518b15c4a88899a24d6f68ca28034))
* **api:** order the form routing migration after appointment type client messages ([0b7e8cc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0b7e8cc5b61fb3bc86abe576622f2c782f59d7cd))
* **api:** order the timestamp migration after the medical records migration ([eb0721f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/eb0721fd49e1707a67eb5613b38a680940ad64a6))
* **api:** repair only seeded system workflows that still match their original configuration ([bed06af](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bed06afcec6289a8d56dde1d7ec7cd44a219868e))
* **api:** repair system workflows already seeded with dead configurations ([32a817d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/32a817d88a9c1bf6e65320c6ba396e3033547e8a))
* **api:** route submissions after a resume skips retired routing actions ([6c2cd96](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6c2cd963e7e2ba332eff53b06d8d2d62fca0af7e))
* **api:** seed only system workflows that pass workflow validation ([cb9c50d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cb9c50d113e6df4c16aed91d08d714b0759660a9))
* **api:** send each workflow notification once across manual retries ([44e7826](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/44e78268f694b78ad37cfefcd6a2196988af52b4))
* **api:** set routing review task due times in whole minutes ([d6be01a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d6be01a5e2d3093d7f97bbcc938a242b43a17f95))
* **api:** store form, intake, and pipeline stage timestamps with their time zone ([e1cbaa2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e1cbaa24a2e31a43bb92782d1d057bd4823a5ab9))
* follow-ups to form routing and scheduling (review findings, timestamps, labels) ([6bce118](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6bce1184112f7ba6ae53348c15f97c6566e46253))
* keep medical record routes within router boundaries and update OpenAPI snapshot ([e70662c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e70662c0e133f8df6fe63ce273684a2189265c14))
* keep retired flat medical columns out of the Alembic model check until they are dropped ([e1ab97d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e1ab97d27ffef56ce1ca031372d58228c8b6c123))
* normalize fractional heights without converting twice ([c2e82ad](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c2e82adee2b424661469e17d809f9c2cb3f41d4d))
* order the medical records migration after the notification digest migration ([7ef8dbd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7ef8dbd1328729a834249ff3ef5cf8937c186a4f))
* **web:** build new workflow presets without client-only values in the server page ([3f76faa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3f76faa6305162e1ea64c76327193c049f8003fc))
* **web:** give the notification panel full width on phones and a light backdrop ([86a4f2b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/86a4f2b05c9c5ff7b430b37f8e33bc3da02e6c40))
* **web:** label the toast close button Dismiss ([e8f0192](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e8f0192818c63f78abe63731e083f1ff49eae995))
* **web:** make routing screens usable on phones and link review tasks to submissions ([12ce368](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/12ce3685795e5314555c71d4d4558fd349f93dd9))
* **web:** show choice answers by their option labels on the review step and in submissions ([8e2faaa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8e2faaa64b235574665924288b9eec984593dab4))
* **web:** show date-only values as their calendar day and the due time in the read-only task view ([ad2993a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ad2993adab62ae8595be946dd113293cfc4c8956))
* **web:** show the linked record on appointment workflow steps and fit the reminder timing ([88b88fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/88b88fd7a41254b63a42a8e06983cf9b19429859))
* **web:** show the trigger's record type on new workflows and fit the editor header on phones ([5279a21](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5279a21b0aef4f644600536cb1f0eab4b92e8fb2))
* wrap long medical record values and keep section actions on one row ([6814d0b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6814d0b6bad8f7a7b884223431dc4d32146db0af))


### Maintenance

* merge fix/log-client-error-codes for opt-in notification email ([1ae43c4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1ae43c4a585bfee496b02776b66a61f9eb673ac4))
* merge main into fix/log-client-error-codes ([3d9d7bf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3d9d7bffa04898aec8898fd8f96b44c889b30e31))
* merge main into refactor/module-owned-automation ([304da53](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/304da538ad319e848d156c695e2aed4fc94b6202))

## [0.91.78](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.77...surrogacy-crm-platform-v0.91.78) (2026-10-03)


### Features

* run Twilio readiness checks from the messaging delivery page ([#767](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/767)) ([12ee165](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/12ee165f960b3e71c834d38fc037150f22056974))


### Bug Fixes

* batch stage resolution when seeding workflows ([34d6d83](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/34d6d832c8078a1f558bdad22aa978e76a0d2981))
* batch tenant-scoped permission policy lookups ([c64216a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c64216a6f2371ea7d55efc2fff17fb933fd88b76))
* deliver Meta events with scoped credentials and sanitized failures ([6e0c7ac](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6e0c7acb6e02a3d6af534785121a22b574feba7a))
* keep client error logging PII-safe ([0299547](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0299547974fcc21abcb8a78ba1b57952404f6ca6))
* match search wildcard characters literally ([ed02f1f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ed02f1ffc18ac28809f514af7f570405f9705422))
* resolve reviewed release queue and CI blockers ([55aa0e9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/55aa0e9a38fa8e95f9f732264b146236e62f8e7c))
* show all appointment record links ([161f35b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/161f35b8409db7cebd0f81ee2b2c8ac595645451))
* update pypdf to the patched 6.19.0 release ([a5fe39d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a5fe39d0f5d4ab9411b784dd297301f71e87cb6f))
* validate calendar destinations and deduplicate sync requests ([128bb04](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/128bb04b605f8e90cef4b546add7bc423cff4cb7))

## [0.91.77](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.76...surrogacy-crm-platform-v0.91.77) (2026-09-28)


### Features

* donor readiness across website, Zapier and workflows, plus intended parent stage rules ([#762](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/762)) ([30f2d26](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/30f2d265c605516c846061266ee484c6a9736a0c))

## [0.91.76](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.75...surrogacy-crm-platform-v0.91.76) (2026-09-28)


### Bug Fixes

* let saved form edits be republished ([#758](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/758)) ([5d6c255](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5d6c255fc5a5ca3ed533399a725626d44e6fa178))

## [0.91.75](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.74...surrogacy-crm-platform-v0.91.75) (2026-09-28)


### Bug Fixes

* Configure Error Reporting for runtime services ([9114aad](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9114aad23087468e716ee636812c47a77dbb3c0f))
* Remove error tracebacks from expected WebSocket disconnects ([e221077](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e22107753eadece62b74eecfd5dff160b36f7dc0))
* Repair runtime sync failures and persist web build caches ([b1bbc7a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b1bbc7ae00d63920a8047e328917f4699c41f8fa))
* Run Zapier task synchronization outside the request loop ([d107eed](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d107eed5673132128008c79b2d5096c267799c8c))


### Maintenance

* Merge main before runtime fixes CI ([539359e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/539359efe0619076e0cb346e7029c1c99597e410))
* Persist web dependency and Next.js build caches ([6e16335](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6e163357d84181c5fcd73eb10d5c9fe588587ea5))

## [0.91.74](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.73...surrogacy-crm-platform-v0.91.74) (2026-09-28)


### Features

* include the paused-from stage on surrogate list items ([a51903f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a51903f427dac7abf17609fa148955c199aa69a8))
* UI QA fixes, shared UI primitives and backend filter fixes ([64e5be4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/64e5be47e901d5ea6a3ddd2fa27b89214a1feab4))


### Bug Fixes

* align the surrogate AI tab's off state with other AI pages ([72511f2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/72511f2830217dade5156b7754d96d635e5c0937))
* always show hosted and embedded forms in the light theme ([b0fa2a6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b0fa2a65b83c1147d2cdb145e6b029ccbc774a7e))
* apply the Matched guard and delivery details in the shared stage change ([90c450c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/90c450cf6f377d1fadf72b85ac9c6dfe986e3ab2))
* check main's effective permissions on branch pages ([cb7042a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cb7042a6ba012d8c3872c074d470e0f1e5403aa3))
* check template permissions before loading org template drafts ([bb4e743](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bb4e7431f2f159e8a760395f05c63d5012c53ffd))
* dim disabled buttons that stay focusable ([9c54b99](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9c54b992239cc70e21976271970ec9ff5d7be282))
* drop the stray zero from the workflow success rate ([91a02b2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/91a02b29b685957693597c585848ad4b8a2c296a))
* find eligible match candidates beyond the first page ([11f0123](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/11f0123ccfbc96957311750396d75f6af90affde))
* hide PHI view audits and show task due times in match work ([cfe5272](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cfe52727422c894677449cd52c3d3ff13d90f968))
* keep the change stage dialog open and show an error when saving fails ([26e3467](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/26e3467661c751eac4918fe0f649e3967b4ab8b9))
* keep the journey export button clear of the title at phone width ([0227060](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/022706005169a40bae631e9aa9234d404fb016d3))
* keep the messaging settings header on loading and denied states ([f57d30e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f57d30e0f005df384f062e9b33c4f605cac80696))
* keep the surrogates selection bar on screen at phone width ([33ad5ea](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/33ad5ea7a0546fdfa1deeb81adb201a36d0f6cf5))
* label agency roles and invite statuses in ops ([ae8fe9e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ae8fe9ebd13f6628e74eaa2aa3efbae8d0bb7b94))
* let bulk Change stage move to every stage ([fee6441](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fee6441a736061c20bb5325b65828b00a2f5fd0a))
* let bulk stage change move to every stage ([cf008d9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cf008d9e20ed427e322fdeccf2dde3a03be0811c))
* name workflow approval actions without raw keys ([ecea2fa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ecea2fa4440d2ca5a5491d6c80674b30f3ad5fb5))
* offer every stage in the bulk change stage dialog ([8109c1d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8109c1dc0ff53eabb83620ad4cf5b57829481b45))
* offer linked-record task filters only for records the viewer can open ([0a26f2f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0a26f2f1ec322b1b677f7fbf79404d73962135ce))
* port the proposed-date match filter to match_queries ([1144cf2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1144cf2941cc638eadb335a622f8f31a03126eb1))
* put form submissions on the shared page header and states ([55cd005](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/55cd0058e310aad0bf4305397cfd33b079344a00))
* read the stage change result correctly in v2 workflow actions ([0e0cb4b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0e0cb4b6de8b5b1a8ef8e9e96d733aa20384ff13))
* require an accepted match in every stage change path ([d027491](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d0274910980b5cf1c6a49e06274df39ff9d736b7))
* scope appointment status counts to visible records ([da21bde](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/da21bdee6effddfd525c7154518175f6d70689a1))
* send denied form builder users to the dashboard ([e8514d9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e8514d9710b525e958f633ebca88cec7008c7621))
* show stage labels, not keys, in match accept warnings ([5e3b142](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5e3b142080d286721e6fae0f06048046af249e27))
* use main's match statuses in stage options ([6c563e0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6c563e05363c587437c51094fd68c56f9a2863ab))


### Maintenance

* merge origin/main into codex/ui-qa-polish ([d3240c1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d3240c10c6e21096e5c371aa3a7e57094121c74b))
* merge origin/main into codex/ui-qa-polish ([cdb4800](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cdb480029202a2f4651a302e253b5ce1f4d36667))
* merge origin/main into codex/ui-qa-polish ([44baefe](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/44baefebef31f3b9ffa115162fb256cd0f8c2b94))
* merge origin/main into codex/ui-qa-polish ([2509860](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2509860059519b12b590440904b349017c4c82f7))

## [0.91.73](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.72...surrogacy-crm-platform-v0.91.73) (2026-09-27)


### Features

* bind public SMS consent to the published phone field ([1ab3e1d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1ab3e1d8d11090a694e9848ede4b9117dfa2ace2))
* show SMS consent beside the phone field on public forms ([9995e91](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9995e914e166aeaf1e4b87b9ed692f371c6f7ebd))
* toll-free SMS readiness and phone-bound public SMS consent ([3843574](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/38435744fed80ff2b214fac2794f95ebe2b5d3ae))

## [0.91.72](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.71...surrogacy-crm-platform-v0.91.72) (2026-09-27)


### Features

* add match decision and closure permissions with v1 shim ([3d8791d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3d8791de027b75650c94b0d70d20b14584c569c2))
* complete permission v2 and modularize execution services ([f226c11](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f226c11ce763e9537ad3c503550515384cb75486))
* drive match detail controls from server allowed actions ([9dffda4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9dffda484e65bc0b313aad2700b97778459d4a51))
* enforce match action permissions and expose session capabilities ([7320715](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/73207150b3d80833172c2efb7afb0c04ab8c3f42))
* enforce match participant eligibility and stage transitions ([d76049a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d76049a40e24b132dfc34be15d7c631bfa783d81))
* expose pending cancellation request id on match reads ([6ed70f3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6ed70f3bcfd933750bd04fc6d29424ab7208ac32))
* implement the match status model ([5e7a8ed](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5e7a8ede9b6d625cf6f688fe3d1ad2e9f8ffd8e6))
* match participant stages and eligibility (step 6) ([e13f95b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e13f95bfa128b5cd08803d0cd2073cae5e2ba298))
* match permission actions and controls (step 7) ([91c2fc7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/91c2fc7aff4c8b7ddcd2c481d82eb947491c28d3))
* match status model (step 5) ([024af2e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/024af2efdf2f42ae2add2ae130356e6150e46714))
* protect donor match handoff stages ([b328e16](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b328e16dc38864773813e07c2e4ebcc9ea9b08f3))
* route and filter match conflict notifications ([e48f1bd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e48f1bd760c820a5027d2415e0a972960afde90e))
* show match permission topic and match action review changes ([5325a73](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5325a736527f42122d8c3de64f73f6fd0e484095))
* unify scheduling architecture and calendar UX ([aa08147](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aa081479f72d354cc4e0654863fc35d9b2ecb154))


### Bug Fixes

* address match step 4 review follow-ups ([f092d35](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f092d3569fa34827b0dca0845886f9f996b6589b))
* address match step 4 review follow-ups ([35bb85e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/35bb85efdf2d3ebabb6ddf231064740cfdd7cc2f))
* batch stage resolution for intelligent rules ([2e9553a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2e9553a558b02704ea2f3c02d1c42478fc7a7b26))
* consolidate validated search, query, and notification fixes ([d50e2f8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d50e2f85b8a2698850f536cc85f7aab18ca387f9))
* count non-terminal matches in operations overview ([3838fa4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3838fa4e689fc04ab149c1c4b849a188592cf9c8))
* count non-terminal matches in operations overview ([8365897](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/83658974d09f26a8d71da4b8561705436085e905))
* label match triggers in templates and separate status from stage labels ([dccb183](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dccb183cfec5c90952844f5a8621288051cf73e5))
* preserve match migration history and close review gaps ([d282ba3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d282ba328368f3b66c7322d33dd79716549a5cb9))
* preserve progressed parties when cancelling matches ([04007d4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/04007d41a7922f16784394ea3e7ab0244ee25baf))
* preserve v1 match proposal and non-match review rules ([ea1153d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ea1153d61065febe141e5f98f3616297fa2c8257))
* refresh match capabilities after attempt and approval changes ([a15c184](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a15c184e923adda4e9bc073fd7f7f30ccd62dde0))
* refresh match capabilities after party stage changes ([002f41a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/002f41a9d0f08b5d93c483537fdeb0cf06d75638))
* seed every match status deterministically without expansion ([376b457](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/376b45733d7fa8b0db40e50bc916a0c23d72dfe2))
* show progress while marking notifications read ([c60c4b0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c60c4b0e684fbcac03d5a4753423b6cfe0cb6717))
* treat organization search wildcards literally ([e9f01e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e9f01e3ac8c960a7c34a27ba32f108bd3c743076))


### Maintenance

* drop robots disallow for the removed /matches route ([d6224cf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d6224cf41cf5553ff84c6dc27ac753c141ce1662))
* merge main into permission v2 ([a94e980](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a94e980ee8fd774b3962cb87c5c53d405b2e2f9d))
* merge main into scheduling v2 ([0d8cc1b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0d8cc1bee0c02a85a32866af79852777721352ff))
* sync match permission characterization tests ([2fc6af8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2fc6af8771d9b9d1392f8eb6f2a3014264529fb1))
* sync validated fixes with current main ([25d6af2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/25d6af2c7ae70a84258a545f72241d8e5e70bea0))

## [0.91.71](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.70...surrogacy-crm-platform-v0.91.71) (2026-09-24)


### Features

* require reasons for inactive surrogate stages ([01ce7e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/01ce7e3b6e6d433b4ade315a69b45900fa6f4ac3))
* require surrogate stage reasons and sync them to notes ([489eb83](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/489eb8305610fcab8f1cb9c7c84fdf140df9a245))
* save surrogate stage reasons to notes ([725cb16](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/725cb1641b41aae6b5cbb5483a6f8e557118a46d))


### Bug Fixes

* allow accepting surrogate matches for IPs with another accepted match ([0a186b3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0a186b30c5279ee84522264eb859ff8358b06328))
* allow accepting surrogate matches for IPs with another accepted match ([e4a5088](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e4a50888744e516cdd07ba3c33fadaf1e78b74ee))

## [0.91.70](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.69...surrogacy-crm-platform-v0.91.70) (2026-09-21)


### Bug Fixes

* allow managing unlinked video interviews ([bd0b82f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bd0b82f6b94705d3434bb73b9a8fb0c5dc86694f))
* allow managing unlinked video interviews ([e912850](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e91285065cfa84d2fd0dbe4577ca2edc8533bcb9))

## [0.91.69](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.68...surrogacy-crm-platform-v0.91.69) (2026-09-21)


### Bug Fixes

* isolate WebSocket database worker capacity ([8e5e45e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8e5e45e11a774c9c5495d773388fd5a73a2f54e3))
* move WebSocket database checks off the event loop ([893b285](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/893b2857bf4c5c34ef995cb906014ac53f5f8204))
* preserve CORS responses without blocking on error alerts ([6ae9946](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6ae994651006f5ce089e21f05553e42bad317b60))
* prevent WebSocket pool waits from stalling API requests ([1dcc9a3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1dcc9a35dda8fc30672bc15d9e9e0ea73800bf52))

## [0.91.68](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.67...surrogacy-crm-platform-v0.91.68) (2026-09-21)


### Features

* add durable Google appointment delivery ([2c65d4a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2c65d4aef3795e28bae5375bc728525a12ecf08a))


### Bug Fixes

* show Google appointment delivery and retry states ([8a97961](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8a979616398391c5dbee53dae802764c9707862c))
* synchronize Google-linked interview changes ([135b301](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/135b3010da687d1bdaa7d2389be6284a3306d304))
* synchronize Google-linked interview reschedules and cancellations ([fb228d1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fb228d153241ee1ecdb53592a986f7f30cef4f4b))

## [0.91.67](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.66...surrogacy-crm-platform-v0.91.67) (2026-09-21)


### Bug Fixes

* align surrogate detail tabs and appointment controls ([340b461](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/340b461e107507461066821393e1ae2999d09c27))
* align surrogate detail tabs and appointment controls ([4f4105f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4f4105f0c87805092d1e03d15a41c6ffe9ef4e74))
* bound database pools and Cloud Run connection budget ([57bcfdd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/57bcfddf4d69dab55c7f16d539d8eb242dac4ff1))
* harden CRM runtime reliability and streamline releases ([9790d74](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9790d74c10872b451b9310199fcee5f82193d744))
* preserve protobuf parser arguments in error reporting ([c7679be](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c7679be79361598a193e8ad40f875b0eb7ad4b04))
* protect required interview pipeline stages ([b447048](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b4470487aaec658f02c4a7abf829ef3cb708c140))
* restore soft-deleted required pipeline stages ([b28f036](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b28f036f7e8fea437adc72d577dbaa2c664d4a53))


### Maintenance

* pin GitHub Actions runners to Ubuntu 26.04 ([c1def14](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c1def148dbb459d364e814e1cf26560f81537bed))
* remove saved QA and prototype output artifacts ([a0bef7d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a0bef7deac3b49f2310e49413cf9803f3f2d92db))

## [0.91.66](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.65...surrogacy-crm-platform-v0.91.66) (2026-09-21)


### Features

* add browser-authenticated OPS template CLI ([c6095f2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c6095f2dafacae4470a3b88952f91e82316c0c6d))
* add browser-authenticated OPS template CLI ([db3eaab](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/db3eaab5404416db5f918c1b7d7697a755ccb107))
* add donor compatibility, reliable intake, and stage reporting ([faeda8c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/faeda8c5a46e6c31121553b5c3aaeda60ca29991))
* add isolated donor stage reporting through Zapier ([b573da0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b573da0a613263863eaaadba14b592088a32e579))
* add tabbed integration workspace and donor controls ([31be594](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/31be59402e2246d28dee870af909669618368327))
* carry explicit subject_type through workflow templates ([98fcd4e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/98fcd4eb1b64609b2544a99677206c5f5d4b0460))
* carry subject_type through platform template publish and org config export/import ([8be75be](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8be75be17bd3cd7b59bf7b92287ae01894efde00))
* manage interview appointments with reschedule stage ([bf2da38](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf2da38e886db104c7ed21323ff007427f4c34c5))
* manage interview appointments with reschedule stage ([f27d4d3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f27d4d3298bb886b01f999d50f266db52b3b25a0))


### Bug Fixes

* allow safe repair of stale donor reporting mappings ([7db7ced](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7db7ced12585e3e0a4d525951b33504b770ad67a))
* avoid campaign suppression parameter limits ([7c667b5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7c667b5504dab0a0a90152dd0778b6e5e0981d5e))
* avoid racing API bytecode during ZAP CI setup ([b2e2f27](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b2e2f27a20f0701ec460cb5f802bf4b4da1c068b))
* batch scoped lookups and improve filter accessibility ([7bfc8f4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7bfc8f4b2660a6c39cae30ef9bc3058bce36eede))
* commit website Meta jobs with monitor records ([519864b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/519864b3b91175384a13a1a34135892150fc84ae))
* edit and preserve donor workflow template subjects ([1134da3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1134da34ffb45d4b7b5e0edb1eab4c35bac84337))
* enforce donor access for Zapier reporting ([a29f722](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a29f722d52c03640d9d8ea3f759082b0f99fb261))
* enforce donor template and integration access ([70c69cb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/70c69cb65c6af18e4da700edae2ee63fbda022d5))
* expose donor navigation through effective permissions ([5248eff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5248eff7451fee232f7980faf4d76208eae8d4df))
* initialize required table rows and validate OPS origins ([20fd47c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/20fd47ce55c19b88c759e797f4e7e9a45e807437))
* keep interview management with the latest schedule ([be2459e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/be2459e07141458e44e8707c9e537016ecabaced))
* make AI approvals atomic and persist reviewed Gmail sends ([39e4b95](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/39e4b954131358ce9f2a24f888ce5920e7c0db61))
* make donor form workflow dispatch recoverable ([2b8bdc4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2b8bdc414a00bf5c634fbc7dd223c67bcb29d7f4))
* make donor Meta source mapping unambiguous ([8ef6433](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8ef6433ee2eead093caf6e4170df5086c9fbb052))
* notify interview changes and handle completed retries ([63b58f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/63b58f5c2d5f8ef43d601cbfa99501e31e970310))
* preserve mapped answers in form submission summaries ([fea6dbf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fea6dbfd231015c31129628286b49f96793e5c72))
* preserve workflow sweep organization identifiers ([f5b9047](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f5b9047e667b4e80f45e579814e76f5ad040773a))
* preserve workflow template drafts across migration ([fdd2ec9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fdd2ec9f67a2e0d3eec54dc8fe8f128b1a9a283b))
* refresh interview appointments after stage changes ([8dbf9aa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8dbf9aa8ddae72ecc4e496da7fa388d6a7a0cbfc))
* report full-audience eligible counts in email campaign preview ([de0fedd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/de0feddfae5e014a5894db83fefe5f19b4914f79))
* resolve donor form QA issues and refine interview controls ([ca417c3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ca417c30bbd130b5c66bb46b92ad177d5688e016))
* retain donor_id in Zapier test-lead response ([0eff554](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0eff554f8ca40a81d278571cb58fdcb6bdcc77b0))
* satisfy OPS CLI API contract and architecture gates ([5f73090](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5f730901b939192a2a5a89d42641d474d429900d))
* serve authorized form submission files from local storage ([e7f45a0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e7f45a0faad073600cf49be8f4438552d7a7e647))
* unblock orb setup CI checks ([0732161](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0732161039d642f6bf115b5a3aeb123e2e0100d3))
* upgrade stale mise before orb toolchain setup ([315e957](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/315e957fc487ee6c7e4b27e81433945e2d23c964))
* validate and preserve platform workflow subjects ([bbab4fb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bbab4fb05998e8a83f18a13aa87a87521cdf81ee))
* validated batching and accessibility follow-ups ([a357436](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a3574363801cba06391121e688f1e6e2eb174509))


### Maintenance

* prepare cached toolchains and dependencies for Amp orbs ([1215b8e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1215b8eb75ac060a87cb2c6a26edfddd4c6797b3))
* prepare cached toolchains and dependencies for orbs ([c4a5ba0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c4a5ba08cbc6c5c02d82271f4e9e349a020572fb))
* run required CI for orb lifecycle changes ([34b6575](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/34b65750d70edffa6e21a41d6a6ca39869ab6cf0))

## [0.91.65](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.64...surrogacy-crm-platform-v0.91.65) (2026-09-14)


### Features

* align donor details with surrogate tabs ([71be7af](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/71be7afc5ddbf506e42931c0c4286c38f915713f))
* match and create donors from shared intake forms ([9cba97d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9cba97d1d25d5e88414865b4b467c8eaa8263ed1))
* match and create donors from shared intake workflows ([0a3761d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0a3761de097f1d275a5bfa92a642dc73c1254d69))
* persist donor profiles and questionnaire answers ([012cab0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/012cab0cbfe64a31eb1c4d92c6485f5f2efe88cf))


### Bug Fixes

* hold repeated donor form submissions for review ([d3af238](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d3af238435f4fc30401d6c4aa9bb76f3d6477f3d))
* preserve donor profile answers across forms ([2be15ab](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2be15ab86156a60bc3d165b4dfc3a7d1ffecec95))
* prevent duplicate and canceled inline field saves ([8f35b7e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8f35b7e1c796a96ba6c0d505d5edfacb76e36d49))

## [0.91.64](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.63...surrogacy-crm-platform-v0.91.64) (2026-09-14)


### Bug Fixes

* allow republishing shared form templates ([6d288ef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d288eff002ee2a88e82e0d4052bf82ce79e3d40))
* allow republishing shared form templates ([96b06b4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/96b06b42fea88c20b33d84b5be623d66e27b787d))

## [0.91.63](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.62...surrogacy-crm-platform-v0.91.63) (2026-09-14)


### Features

* add local EWI donor form templates and iframe preview ([a7b83c2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a7b83c2fd78b6bbd64fb82d412ae6c98350f7567))
* add reusable consent field and local donor preview ([72aaeff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/72aaeff65a65758044b4228f2dd89880b50949af))
* add reusable opt-in consent checkbox ([596ddb6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/596ddb65891b03ea36f7dc0b74244229d28db09a))
* publish shared donor questionnaires through OPS ([bb755f9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bb755f909c64a1699bb4c6fc434097f6e7fe88ee))
* publish shared donor questionnaires through OPS ([c497dce](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c497dce491fd6fef5508dd52fc5fe8f49d00bfbd))
* show the theme toggle tooltip on hover and focus ([d449329](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d449329a1edab6b5c643fa1acd679b9e2e3dd828))


### Bug Fixes

* batch default pipeline discovery during rollout ([9225601](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9225601fa03a1b8b5622de3ef28a7139b536a43c))
* batch import corrections and handle normalized duplicates ([846ae04](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/846ae04fdd719b1314a87e3da8b7722ac3d96978))
* batch tenant-scoped Meta preview ad lookups ([01bcc06](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/01bcc0600736e8c90dd433b710feebae6eceface))
* consolidate validated queue repairs and security updates ([ed2f1cd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ed2f1cd7552a7596efc8e8bd77139de74a271bf3))
* isolate Google Tasks reconciliation from request handling ([f3f65ba](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f3f65bad7d8ea66aed1bf4a8917ddb64d485ff39))
* make Meta asset connections atomic and tenant scoped ([b3aecc4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b3aecc43437f7d6665dcb1b6c2ce5d35ff0244ae))
* patch frontend dependencies for donor release ([ca8d9ba](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ca8d9ba380218ed701d5a43e5334946c00015560))
* patch frontend dependency vulnerabilities ([24fc807](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/24fc8070c0b06987b0885937e5c957edee4b2584))
* patch Python HTTP client dependencies ([639ec5a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/639ec5a18637de2b297d8702fb93a8b98146ba6f))
* remove unused system packages from the web build ([b11201f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b11201f07a24775edb71ff3f2debd266c555f590))
* validate donor templates and preserve shared workflow routing ([7edcbdf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7edcbdf2d7b9f2bb5398fbe92dd1762458673da6))


### Maintenance

* reconcile donor preview and consent with main ([274a0f9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/274a0f9dc1985d9e4427c03ea8f35ed2d364fe1c))
* reconcile donor release with main ([4c2de84](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4c2de84fead214c17ecc1bde3d8267ac2c5075d9))

## [0.91.62](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.61...surrogacy-crm-platform-v0.91.62) (2026-09-07)


### Features

* add an explicit match expansion rollout switch ([aa37b39](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aa37b3944c7369601854943a759a4b9bb1f9eb1d))
* add donor cases and attempts to matching workspace ([221b45d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/221b45d03b3c113faaca110646e4920d98a60fb6))
* add donor-authorized ownership options ([95fadc3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/95fadc330e4d258b8afb30025654a708adc4565d))
* complete consistent light donor and intended-parent workspaces ([60753e2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/60753e2200771e35f321c7a7da01aa606b6d2733))
* complete donor integration with production preservation gates ([c9f0a23](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c9f0a2351887825059a69a4c417cdcece4f1ace9))
* link record appointments and correspondence history ([e6fc9e2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e6fc9e2b5458564b9d3e5d8f486711daf11d013f))
* scope match work to cases and treatment attempts ([6bca5f0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6bca5f08ed519abb88680aff09cbd06255b4fb94))
* share related work cards across IP and donor pages ([db11309](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/db113091d0ce5fbbce20881355501fe3956b67d9))
* support donor match cases and treatment lifecycle ([ab32174](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ab32174d6f63ae3d268beffb97089875041977db))


### Bug Fixes

* clarify workflow field and preview labels ([3342788](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/33427884ba54b530fc3001d70fd92fd0952d1b01))
* commit shared notes and activity atomically ([9536b07](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9536b07ec8bf2e27cd93e2e7842b59202a890223))
* enforce shared record access for tasks and attachments ([8f72681](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8f72681908b0ecbfe7ae9f45ec75f7f6b3904fb7))
* harden health and tenant resolution failures ([895b25b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/895b25b0404c1b306ebc0f46f045945a5c71dc57))
* include automated donor correspondence history ([a4c3409](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a4c3409a352ec2c065f6f43756a28eb4d9200cf3))
* isolate and bound best-effort request metrics ([f79a9d8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f79a9d8f1e339ffbe07abdc0d2dc6dedaccd1531))
* isolate committed outbox tests from parallel CI workers ([0484271](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/04842710a65057943c126d407803b2f6ff61b499))
* isolate metrics worker execution ([40c871d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/40c871db253aad2be0015f356e80e979cfd1012c))
* isolate request metrics persistence ([dcbb64c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dcbb64c96bb4fa746c7433babbf046787b0e6d23))
* label record history consistently in match work views ([2f83f35](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2f83f35a2c6a13fc3c444a05a07371562e0f83a6))
* name interview creation and booking link controls ([27134f1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/27134f14d77ac6ef412a40dd00c0c31040753f39))
* patch browserslist audit findings ([d337250](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d337250d9ef7f292d359d4590f2a1174110e72c2))
* patch PDF dependency and declare Starlette test transport ([afb3464](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/afb34645e85b34595adae7e21d6637be90b43755))
* pin patched Browserslist across frontend tooling ([e4b8324](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e4b83241baf67e704de63a31eedc1a78c105ff3d))
* preserve existing data through match schema upgrades ([2fafe43](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2fafe439b9abfe7dd08bfa187989f88008cdf559))
* preserve record history during gated match rollout ([9770e87](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9770e87c4487c27866ff76ac1206483749904512))
* prevent metrics pool exhaustion and untrack local docs ([4c3c70a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4c3c70afff6f22c22ac2d273cf4de58444f9db45))
* require checked migration gates for match expansion releases ([fd2ff17](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fd2ff177d2d94bce8acc75523dd5ecf108ae998b))
* resolve CI failures ([31b21a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/31b21a4d71a9313cf1810704b3312b746db5fa6c))
* retain match history and serialize legal hold protection ([b4e70dc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b4e70dc8e1ab6cd87c95fb856bbec070947fa872))
* unify record email context and recheck donor workflows ([13aea4b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/13aea4b630607b413ac81d745b8415be15605423))


### Maintenance

* consolidate agent instructions in repository root ([930cd7b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/930cd7b2e9643037768b91f1b14e38159f057d0e))
* fix migration import ordering for release lint ([936e362](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/936e3624b3d1d321147fed6565779f4569683f67))
* keep repository authentication bindings local ([60fad91](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/60fad91798a5a9f56e7e86de532dfdc521fee3e9))
* reconcile release branch with current main ([a2b9dbf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a2b9dbfc672c516faa870d1b7a729bf8b85a6f49))
* refresh sidebar icons and AI Studio beta label ([c8d0935](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c8d0935c7709be35a056b5162dd0764560c66f18))
* stop tracking local docs ([40fb524](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/40fb52433e45d0d249ab8f081aaaab72e1e3f6db))

## [0.91.61](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.60...surrogacy-crm-platform-v0.91.61) (2026-08-31)


### Features

* add privacy-safe production error telemetry ([ec9028e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ec9028ef9e1da403d0d8145c4a05106a02cd0ef0))
* add production error telemetry ([e2996b5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e2996b5c4551928db7f093b441b6b6ebf79031da))


### Bug Fixes

* authenticate client error telemetry ([d511dfe](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d511dfe5149ae7d6c72249c054bd196be272399a))
* keep dashboard pipeline distribution surrogate-only ([20202e8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/20202e841bb08a9384462fe42cb3d04477c0a83e))
* keep dashboard pipeline distribution surrogate-only ([d448e21](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d448e21d66e9e75f59dfc0052c90e1c289b893ba))

## [0.91.60](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.59...surrogacy-crm-platform-v0.91.60) (2026-08-31)


### Features

* add developer-only donor beta module ([ce599d3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ce599d3903ce063d81cd9b28884bb0ae8e35d722))
* add donor backend workflows ([3839f89](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3839f89715ec9275577428c4f0375235989f5ffc))
* add donor data foundation ([3beabb5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3beabb56fff2dc3fda414d2e5fc8a6306684d798))
* add donor workflow builder UI ([2118921](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/211892169a37e140f5238cee0a47a1b8a7d57490))
* add donor workspace beta UI ([ca4798e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ca4798e40f48976e3a1686a82480b9383f62751f))
* add durable entity activity backend ([161b746](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/161b746504311eb8fef42b663f25a60dc1da237e))
* complete messaging workflow UI ([9211c63](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9211c63b531ecaebc4d78bad9352dfff465a1a4a))
* integrate donors across client workflows ([753d8ed](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/753d8ed48e5a237a2fc8754aac5431290227d9a4))
* remind users about unread notifications ([bc7efe2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bc7efe2447550ac4268a62c04a85b79440d73824))
* separate personal and organization integrations ([d60fbf5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d60fbf545bd994a5ebc4a5df3fdba6cfc26da389))
* update Gemini settings controls ([c97ef2d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c97ef2d512d21265d7855a71dfc2de0615f29bc8))
* upgrade AI assistant to Gemini 3.7 Flash ([c0b9400](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c0b940027e8a6fb4deb830f216e52d1814e0090e))


### Bug Fixes

* batch AI context queries ([4d6d0e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4d6d0e31b5ed984da3c6db2fe5449a93250d4c8b))
* batch Meta ad backfill lookup ([b8acf8f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b8acf8f8b5e5c12ead172e0b441cac32c239ad09))
* batch Meta ad backfill lookup ([0ea9778](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0ea9778cfc49db3d8b88cc7094b4e16d75871b79))
* consolidate backend query paths ([068a927](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/068a9273fcd052a489d2af9fdc1494b8acd8adb6))
* enforce messaging route readiness ([3faef05](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3faef0598b5fe23cbcc0da99a30524176ff06f2d))
* harden runtime resource handling ([dbfadb9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dbfadb9d7231c8708e1326781728f4fcf0cb86f2))
* isolate donor backend from messaging WIP ([33767e6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/33767e67f4ab0cf32d9acbedff7a5c87237c2582))
* isolate email template route helper ([c0e152a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c0e152aa705f470fb46a727fa8f9e612b8c6a309))
* label the ops logout action ([2dce946](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2dce9463375b97f5ae3b5a049ff5915f4584fedc))
* make donor detail header responsive ([b62adca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b62adca37b808d748713c1bd099752ba4429ba4e))
* prepare latest build for release ([1018f80](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1018f8083950151ff5e5c3c7dd0c990fdd04a1e8))
* reconcile production runtime infrastructure ([9bcf210](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9bcf210fb1bfe43ee4756df066087aa834832642))
* rename beta sidebar entries ([7403606](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/74036062cd2ac2dcbac9b1ef13ab8c0ebe028168))
* repair backend migration and workflow contracts ([c0cdf5c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c0cdf5c617fd06c2e03d18d76173b3f89e06090a))
* suspend donor history search params ([11b4d3e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/11b4d3efd833c15ba40b5c2aa1ff1dbb095b106d))


### Maintenance

* add messaging runtime configuration ([aa9abe3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aa9abe3eb50952ba4e792edecd77a0b0a5229864))
* update nanoid security pin ([35b4fbc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/35b4fbcc8a67700c32487f49499bb0011e613fcb))

## [0.91.59](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.58...surrogacy-crm-platform-v0.91.59) (2026-08-10)


### Features

* consolidate messaging under tickets ([c44a2f4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c44a2f4cb7ed57681bf04349e378dfe1a2f0c055))


### Bug Fixes

* restrict ticket workspace APIs to developers ([5f2f31d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5f2f31d72f9103d7189b63e17db1dc3681bf7892))

## [0.91.58](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.57...surrogacy-crm-platform-v0.91.58) (2026-08-08)


### Features

* add intended-parent navigation shell ([764f7e9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/764f7e9b4e7e2458f78580a8e99872e08329b195))
* Add organization Twilio SMS/MMS messaging ([ee3eca9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ee3eca99b7cb070e99c1fa93a2bdeea77aff2da1))
* adopt Next.js custom retry boundaries ([273408e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/273408e6649313a758ee473c1e84f35e920c48da))
* integrate Next.js offline navigation state ([cd356b4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cd356b4d05ac7a44c9b2731a807486cf5ac72619))
* prefetch priority navigation on intent ([0f32214](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0f32214082561e69659d5396f92ec9fde0c20626))


### Bug Fixes

* consolidate N+1 query fixes ([8fc313b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8fc313b6c86e367016e466c7c8bf417bde58e7f1))
* consolidate validated PR queue findings ([a4731f3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a4731f39b629209211d252c38ebab1cfb19b2673))
* eliminate campaign and task N+1 queries ([7d31bc9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7d31bc9eb309b30574f3975fe974e8195a151215))
* harden Twilio delivery boundaries ([c0f334b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c0f334b65674ab4a08c86d4c24b318d410b8beb2))
* keep Twilio readiness evidence current ([8a65364](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8a65364234d6d68938d0fbbafab683245ed94342))
* label surrogate owner tooltip trigger ([1c468fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1c468fd694cba8763071a4cb64f1adaa314b68d9))
* patch frontend audit dependencies ([4740ccd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4740ccd379b45a454ca2ee5d77009797927631c6))
* preserve messaging consent and recipient safety ([644920d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/644920d6931d29a6a8024a3a9cc1e5a7ae20d315))
* preserve sidebar compiler invariant ([efb656d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/efb656d0ed794e836122bae5c4574206d0f7a85c))
* upgrade cryptography security pin ([f8ad9f8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f8ad9f849f9c2a8f0143e8938ec40f3a0ed00753))
* use direct form intake count queries ([7af9d2a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7af9d2a3ff96b2a06c203bdd6310ef658bac0601))


### Maintenance

* realign Twilio integration with main ([4e4e048](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4e4e04850309f7d3f34a585a6c6c3d6fe75960cd))
* realign Twilio integration with main ([cf38224](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cf38224c304ef1860ab4553172c25e74aebeb5fe))
* update vulnerable dependency pins ([4aa088d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4aa088d785c6a3411f1edf64e1947c33586aaa75))
* upgrade frontend to Next.js 16.3 and TypeScript 7 ([4d7ae4b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4d7ae4b82e1f157055f6873b265d0158cdac6dcc))
* upgrade frontend to Next.js 16.3 and TypeScript 7 ([2406ca9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2406ca917b51743f23c78c2ff61a489792af35a0))

## [0.91.57](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.56...surrogacy-crm-platform-v0.91.57) (2026-08-03)


### Bug Fixes

* Avoid closed-loop revocation warnings ([386a70c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/386a70c3b70093249e92cab9449b68c6a1d7bfac))
* Prevent Resend webhook projection deadlocks ([90af9e6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/90af9e687a1684b22fbcff11fc6c77d982976945))
* Remove PII from unsubscribe request URLs ([daaf245](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/daaf2452b4229ba5ab26418b581ceb1533e3575a))
* Repair Cloud Run error diagnostics ([271a8e7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/271a8e7c6e1f076c0b15241b20c522fc4422bf6e))
* Repair Cloud Run log failures ([a62b64d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a62b64d1d25c26d2dca51378f172cad332b14412))
* Stop repeated Google Tasks scope failures ([96c7a57](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/96c7a5703ec442aeca2e71935b3cd263b6e258f5))


### Maintenance

* Format unsubscribe token changes ([cebd9fe](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cebd9febc3bab8777addbe0185682f6fa87b6e46))

## [0.91.56](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.55...surrogacy-crm-platform-v0.91.56) (2026-07-30)


### Features

* upgrade AI chat panel experience ([c25e73b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c25e73b650a1941bd50d7208ff8fe1cbc76c863d))


### Bug Fixes

* consolidate validated PR findings ([8413ee6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8413ee6ed6c5d55dcc53ed6c6827d34bfe5b9b30))
* consolidate validated PR findings and Ruff cleanup ([5e02569](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5e02569510c4c25a83a391bb6cb57d7569f646b4))
* keep pnpm manifest Corepack compatible ([bc66c34](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bc66c34ed12eec0d7664e167a6d6471cd8fdb308))
* show 90-day stuck lead threshold ([db7a4ac](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/db7a4ac7eef7e3f0402b59860e21762e38dbfc21))
* show AI approval stage labels and pin the toolchain ([2a13aa9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2a13aa9314afc2e9c4b26612c1ed80441032a92a))
* show target stage in AI approvals ([a90440d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a90440dd0a74b4094470c8c4d991fa0f69758c1f))
* use 90-day stuck lead threshold ([886146a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/886146a097cb1693af50897f413fbd7bdd731dff))
* use 90-day stuck lead threshold ([0096636](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/00966367b14d904af2f519940c5b2901ed9b88b4))


### Maintenance

* format Python sources with Ruff 0.16 ([36d23e8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/36d23e81b32d424c51c85f08fe5a7b46b20aff50))
* pin shared Mise toolchain ([a253ede](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a253edef6274f7d51bf2069b5df6bb3bb6833134))
* standardize CRM toolchain on Python 3.14 ([b3da7f7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b3da7f75d63a2f0010fea278e6681336134654ef))

## [0.91.55](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.54...surrogacy-crm-platform-v0.91.55) (2026-07-27)


### Bug Fixes

* allow safe links in template visual editor ([f6f226b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f6f226bbc68e85e85a22677407c232e81451b195))


### Maintenance

* upgrade Ruff to 0.16.0 ([176fa4a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/176fa4a1489f61a05973b6a6ba9a10a1041db5f6))
* upgrade Tailwind and Ruff with template editor fix ([ff7328e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ff7328e775f0432c45dfabf3810eca1eb9062bea))
* upgrade Tailwind CSS to 4.3.3 ([92c2136](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/92c21361417cfe71c80aee593a30350fef3a56d5))

## [0.91.54](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.53...surrogacy-crm-platform-v0.91.54) (2026-07-26)


### Features

* add email template status controls ([cef0d30](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cef0d30ca25253219e4f017f772cb05b29a28079))
* add safe visual editing for email layouts ([ddd39f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ddd39f5d549615d1ba33d1929951e371d3091368))
* expose privileged personal template controls ([dbf25e4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dbf25e4dac1f2a8fc7172ddd0d9629e4cb095f64))


### Bug Fixes

* allow privileged personal template management ([ee26974](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ee269740e7cbdfd93def5c2590df92b876d93220))
* deactivate templates when members leave ([de6cde4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/de6cde46db5d025a702d0082b80b70722b7a37d8))
* enable visual editing for structured templates ([09eb906](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/09eb9068bc82c61971ff98585f2704587f5fa904))
* enforce inactive email templates ([1acee05](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1acee05c88c3978b66b2b8a0bb62799421f0c7ab))
* harden email templates and member offboarding ([401860f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/401860fe052c95e3a59af8a391b2551967c7123a))
* keep background worker capacity in examples ([f60c031](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f60c031f00c316299b498163bbea71579dda7510))
* keep visual editor compiler-safe ([84c8906](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/84c89064c28db033832b870f17a2d97456c8a8c9))
* make Resend team limiter optional ([b993c50](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b993c506fa117c2c421a7977927f22416e58d904))
* recover delayed Resend readiness checks ([b62ae6a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b62ae6ac9b67ccc1f4fdcbd65c4a4595fa3948c0))
* release leads when members leave ([a72bc95](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a72bc95b1fbb8e1828ba06a74dd2fc80e1fc7b0e))
* render indented email tables without warnings ([46eb0a8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/46eb0a8082463105ae7bf9efc90ec484321d788b))

## [0.91.53](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.52...surrogacy-crm-platform-v0.91.53) (2026-07-26)


### Bug Fixes

* deduplicate scheduled workflow occurrences ([378935e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/378935e8cb902258dd70795056a6148c03c244ab))
* expose safe workflow fallback controls ([bb03177](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bb03177828ba4c7bc03bc4909b6bef0eebc73bfe))
* harden scheduled workflow execution ([9b000ca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9b000cacea696664239b20b154b978a1c3b4651d))
* isolate time-based workflow execution ([1f1f5a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1f1f5a40eaa35427b106118828d061872dc3a454))
* keep automated email workflows available ([348ec49](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/348ec490f5498bff3a71eae75f3c8501b53b5866))
* keep background worker available ([c15a860](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c15a860baa54941d4b2351e514ea8a64b06e9c48))
* schedule workflow fallbacks safely ([8653012](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/86530128f26f74259a70ca487c08e8b2d1ed6961))
* scope workflow task sweeps by organization ([e50ffef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e50ffefe9b9d9d0ae071af64fae55b42abaa14e8))

## [0.91.52](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.51...surrogacy-crm-platform-v0.91.52) (2026-07-26)


### Bug Fixes

* align template title navigation ([43e07ed](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/43e07edf2e2685518266f151a24cd7c7e0969192))
* align template title navigation ([d491fa8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d491fa8fdc6e3dee7e60c18ef24267a3729b3068))

## [0.91.51](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.50...surrogacy-crm-platform-v0.91.51) (2026-07-26)


### Features

* improve template studio controls ([e678f3a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e678f3ab053406fc9e0443b0288ce952f5e4631a))


### Bug Fixes

* add safe template spacing recovery ([c20df33](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c20df33c5c6378dc89bf546b1ed504866aa38d3a))
* clarify optional Resend tracking ([2cdc00c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2cdc00ce688071ae52b5b4621e404c7d369e9f73))
* complete production-safe Resend follow-up ([f83baeb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f83baeb187ed4266d6cd955ad8b8c76dc6dde748))
* keep optional tracking out of send readiness ([849b889](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/849b88970b0c529bdc7f83d70fd567d0cbb13a1f))
* normalize email preview table attributes ([cd81216](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cd81216ba4e1db1e847f0c0aa90256286f762e03))
* preserve resumed worker deployment state ([6c5a8ae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6c5a8aeb6bd4fafe7ad8c51fc21bd4be71dad3d8))
* preserve template blank lines ([452ac27](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/452ac2774bb22a97012bcae561670f6a992ae30e))
* preserve worker retry backoff ([a7d9818](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a7d9818281199fa1f4c2942d0d3ac02a11f59be2))
* surface delayed Resend readiness ([2c50f65](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2c50f6557adcf0349c0e034be901c56809fd3467))
* use organization name in template previews ([fef1cdc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fef1cdcc7bfc9789d8d7ac4e2c7a5c0600cbffa4))

## [0.91.50](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.49...surrogacy-crm-platform-v0.91.50) (2026-07-26)


### Features

* modernize Resend delivery, operations, and templates ([1bfbeca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1bfbeca884c44de635d58389b5b4026d5db24bd2))


### Bug Fixes

* align CI with PostgreSQL 18 ([6ff36eb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6ff36eb844ed843fe0b6e3dfca6b1965054b745a))
* standardize PostgreSQL 18 defaults ([f45374a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f45374a181c8a5591b97d6926150fef18f7ce218))


### Maintenance

* merge Release A into Resend modernization ([667ac03](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/667ac03033c5f906b102c55b85a2e0af569b3a08))

## [0.91.49](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.48...surrogacy-crm-platform-v0.91.49) (2026-07-26)


### Features

* add reviewed legacy claim command ([aeb1741](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aeb17417e586af7749d9f9f213cb941a27b47e0e))
* add zero-write worker cutover hold ([d17333d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d17333dc01a9a1af5797947313e2783f6c23f064))
* expand job claim metadata safely ([81bef51](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/81bef51831f46ef865dc89dcc403033a477c1e10))
* reconcile legacy job claims atomically ([c2bd67c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c2bd67cd45806a3c9e75521ea18454bf33dcee26))


### Bug Fixes

* block replay of reconciled jobs ([5f77bfa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5f77bfab17560cf01b6011b124058e6b0a2febf2))
* claim one worker job at a time ([6bb458d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6bb458d1056de202a5eff4372de021174723ef20))
* drain active worker job on shutdown ([0ab7925](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0ab7925cdbf46637c33d434866a8aa35fda4ade8))
* fence delegated scan claims ([20c27b9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/20c27b9292285b84adb0b4c306135fc7020696d9))
* fence delegated scan side effects ([c970399](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c97039918bdc473aa54da6dba4b5af39af0b7277))
* fence job claim completion ([c268dd7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c268dd7455b401ae4f852cd6d4bfa5feb8eb23a4))
* gate legacy claim cutover on global residuals ([b0c1960](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b0c1960f86a3b028946e74458ca5a423149a4e35))
* identify direct scan claims ([4cd4138](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4cd413804758c43737480bddd2fd7ba55308a574))
* keep claim expansion lock safe ([d248352](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d248352af9ab1278030fe3095c15b2527dcabff8))
* make claim cutover deployment fail closed ([7753d01](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7753d011d5903b1ecbc979b05dff40752f6bfd45))
* make job-claim cutover safe for production ([c60fd80](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c60fd80ed0a423dfbf7a005d19c87979ec300840))
* persist worker claim identity ([d58986c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d58986c5ed03981fb02207fae00939641fe9fecc))
* pin release deployments to image digests ([9f5f62c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9f5f62c67f8509b16cffd5122fc17f05777c18fd))
* preserve worker claim generation ([a51a883](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a51a88327c32bef86af360f54884db111c256ce7))
* recover stale worker claims safely ([537fa46](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/537fa46e52be08c27a53f689b7a0838f6f572583))
* rollback failed worker transactions before claim CAS ([7fa351b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7fa351b30f13ffad0c1bb923a800a1f7370488b8))
* serialize organization audit chain appends ([914fcb5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/914fcb570b87ac96ac04a361fe26ce126973c826))


### Maintenance

* format touched scan service ([a7f3293](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a7f3293b479ecbda92821964d4db436b340cb339))

## [0.91.48](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.47...surrogacy-crm-platform-v0.91.48) (2026-07-26)


### Bug Fixes

* Exempt support session revocation from rate limits ([6b5c11a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6b5c11a44f3b8d62652f4436524057b421f4db4f))
* Exempt support session revocation from rate limits ([6d893d1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d893d164081b3bd62c28e4e0d077f8831dc2c8f))
* Hide duplicate dates in range picker ([a1ad532](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a1ad532cab1cbd88366e4fa9901cf16fbbd1dd86))
* Hide duplicate dates in range picker ([eaa55d0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/eaa55d0ab805ac2cbae078bde7c81307bae68b21))
* patch dependency security advisories ([a273fea](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a273feab5837b22911e25a50420d38faa3c7e4b2))
* patch frontend dependency advisories ([2290016](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/22900162bb4be3902c9d19282ca0f732aba0bbf8))
* Upgrade DOMPurify to 3.4.12 ([73b203d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/73b203db603b284724e70a9b996a60cd5010dde8))
* Upgrade pyasn1 to 0.6.4 ([912fe24](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/912fe24c6fb1930394e11991b85a4b9ec6a3097e))
* upgrade pypdf to 6.14.2 ([3922f74](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3922f746da398a03fa807c22959079f1ca8ec0c5))
* Upgrade vulnerable frontend dependencies ([439af7f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/439af7f07a84e5c9413dbfd7843ae1ad88f83fc3))

## [0.91.47](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.46...surrogacy-crm-platform-v0.91.47) (2026-07-17)


### Features

* Clarify pregnancy tracker timing states ([bbfb3fa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bbfb3fa5e70944a9dfb2d2c5d0b780b3c9d82a92))
* Clarify pregnancy tracker timing states ([99a1a2b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/99a1a2be1067ff13a17bd296d7eef67dc12ec23f))


### Bug Fixes

* attach transcript viewer listeners when ready ([3f7d063](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3f7d0634a5bc2dd3ad8945c2fcb0202286371927))
* clear automation errors on every edit ([e290275](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e290275c7746b48b321c14c023a3ffe099cb17ad))
* clear incompatible AI context across task routes ([d7ffe0b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d7ffe0b66ccc7a7e84ed102eda9a59ba7a4d2011))
* clear stale transcript editor content ([82323a0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/82323a06b72a1da28f39b2e6a1dad3caf6e1655f))
* clear task selection on scope changes ([b47977a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b47977ab49370d5d5da2d853132200c327f25bbf))
* handle malformed appointment links safely ([c39ad13](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c39ad13668154285d5670bc71a8056911641df31))
* Harden Google Calendar discovery ([4867c4c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4867c4cc4c5a0119309b46622436930abf9f7b6f))
* Harden request and Calendar teardown paths ([cc22305](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cc22305a2e5d0d6a99db5330887fa2410c7acc1b))
* hydrate the selected automation workflow ([f80a39c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f80a39c20921bbf2e2d6de626694c0f01ce84c2d))
* keep embed origin hydration stable ([6bd9b5f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6bd9b5f1ea66bd683fb5b996bc1c0b821071d66e))
* Make Calendar reconciliation authoritative ([0b77a87](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0b77a87812415d7fe8e0b2acfddadd3bfc260a55))
* Make org scope teardown single-owner ([e691b21](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e691b219c2d921b1ce6af8db26f4e19083570c08))
* preserve AI history during auth loading ([0291ec4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0291ec48eef639aa5b1e6d83dcd67897129764ca))
* preserve automation errors during normalization ([ec2b562](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ec2b562f250c94172aeb9bec6dd626212b203336))
* preserve stopped AI responses ([b2823b6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b2823b671fa33ba111d55fb8a14746b23fc07c68))
* preserve task context on tasks routes ([6c37099](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6c37099d9d7d55c0a8d874a73595e3afb90f2281))
* Require complete Calendar snapshots ([d14bbce](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d14bbce708196f362c98ab653098d3bfc8120fe3))
* reset workflow trigger configuration ([1ce9592](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1ce9592a67c5e4df838dca392e19dcf217e6e2af))
* Retry incomplete Calendar sync jobs ([240b377](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/240b377fe897c4acce5b5989fe88831ab23ca3fb))
* scope form builder drafts to route identity ([fa526c1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fa526c150a04e758e5001673e5ed9c0533e95b98))
* scope template builder drafts to route identity ([690701d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/690701da34c7446a3373e40812ad0ffc571716bb))
* stabilize AI context registration ([00950b6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/00950b669431f7fc2477d9109facddd6742054f1))

## [0.91.46](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.45...surrogacy-crm-platform-v0.91.46) (2026-07-14)


### Bug Fixes

* Add transcript highlight focus handling ([80ee9c5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/80ee9c5e26831a8d5bec71742e3f986359972e02))
* Avoid Vite TypeScript sourcemap warning ([87a5259](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/87a5259ac97804c3a3a610455f1bd2cc1cbf6194))
* Build release indexes concurrently ([e53b558](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e53b5581a136439a01b930e98b7100ba974b8902))
* Cancel stale surrogate search commits ([c0f0eac](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c0f0eacea74022975081bd1fe4367967ab017e13))
* Clean calendar timezone memoization ([aebd2e9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aebd2e940fe01f8ecb6399a9107e913363843ba9))
* Clean hook callback memoization ([64a2072](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/64a2072593e0ba8f3d89fdaa96764a0daeb6be29))
* Consolidate open PR validation fixes ([756081a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/756081a3a2c6cc09986d28a56661cd17a2d7749c))
* Defer agencies stale response guard ([5acdbde](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5acdbde1025ca421df5ea2abce8b52fdc0bdd0b8))
* Defer MFA challenge await by return target ([085c4ca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/085c4ca9ec423966a74656cd55891080a65d5c51))
* Derive email template editor draft ([42f4f8d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/42f4f8d3f2d110e94b0aa30dbec647f00e1b3b0e))
* Derive focused tasks view ([a98b40a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a98b40aede375454928010e435ff0becaf752233))
* Derive hosted intake bootstrap state ([394241f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/394241f7a09c86ebd31260e8bab757d63a78f03d))
* Derive intended parent filters from URL ([4608b17](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4608b17936bd54d1317c15b807f63b2b1dbab602))
* Derive public booking timezone defaults ([8b5ba6a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8b5ba6ad27a9e6277fece5f11fdc8049034ff8c3))
* Derive surrogate list filters from URL ([70c9be7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/70c9be71952872dff0816237f0304888a9213da7))
* Expose AI usage invalidations ([416e98e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/416e98e4a1318324309d95a7bc13bc3edc4b391a))
* Expose bulk surrogate invalidations ([c7578cc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c7578cc56de243593fae5160d9e5187150293b37))
* Expose email send cache invalidations ([0cd28be](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0cd28be782c717895e4d364156056f519f9f77f8))
* Expose form mutation invalidations ([474a63c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/474a63c93d18cd0aa4423c4347871af593d81d8e))
* Expose import cache invalidations ([25c9938](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/25c9938f78904d2729aa3299457c24ed75c6b1dd))
* Expose interview AI usage invalidations ([203ce61](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/203ce61d1aad31ff08c5d07841fa616904e966a0))
* Expose workflow cache invalidations ([5696209](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/569620923cc97751d28426fe69e54ec059ed5f7b))
* Expose Zoom integration invalidations ([8ef14db](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8ef14db802e1c263add65d86dee336733eacfc12))
* Gate release heads on production artifacts ([44a6eec](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/44a6eec0ba97ee6959359e4cfd2b3dd7e6f62420))
* Group AI Studio settings dialog state ([21e9c12](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/21e9c1216428ebe39b4d9956b523c6e4bef0ad44))
* Group campaign edit draft state ([e672d03](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e672d03f1a177a4729a82dcf7f0c4292e38c1c30))
* Group email template draft state ([bad6116](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bad611637c28c3b0c8fecdc2ab876f644d205631))
* Group Meta account edit state ([41ffb2f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/41ffb2fadf27c0f68b70e46930438625e9a01066))
* Group public booking selection state ([cae53d1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cae53d1c25095984ceeff89420319e855cbc5128))
* Harden onboarding and match authorization ([d210cb3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d210cb37152cdfe26bf7c983facca33f2d8298e0))
* Improve form and transcript accessibility ([e9311e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e9311e3abdc035b13f26436e7c459b1bfba37bbd))
* Initialize floating scrollbar pointer state ([3ac957e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3ac957eb3748f64a5490b4c4d7b44071bc4e648d))
* Label public form table selects ([8488e39](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8488e393c1935093bf80a0a86ebed6c38725e784))
* Lazy load shared chart container ([0952043](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0952043df6075432dbf05d28c0195a1689ab9f9e))
* Let Recharts own chart sizing ([d6914cc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d6914cca6d92e5982a4cd494b37591c96521d709))
* Make web image installs deterministic ([a1398fb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a1398fb2ea4d19495e1f73a15c4b9229ce31220f))
* Move email preview cleanup into close handler ([d99a40a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d99a40a8281ddf49d99460bcfc3b172e6c9089af))
* Optimize form file counts and loading feedback ([#555](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/555)) ([4517caa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4517caa3452a7fb9a93be1de27b245ed943c8fcc))
* Optimize intelligent suggestions summary ([58d745c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/58d745c0258964dfb3c6d0c5d6792e412b1a5de0))
* Parallelize interview attachment uploads ([99294d5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/99294d5f7e5222ab16442053b52cdfb269dcb078))
* Preserve list keys after spreads ([a85e3c4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a85e3c41bbb8d6ecbc43a501f5254c2e2a5944c1))
* Refresh audit logs after attachment downloads ([31baf5a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/31baf5a962c87a1e481098a7890ee2e6e2bb3e4a))
* Render friendly select labels ([4496ec1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4496ec1955f295522cadd0799eee399010dd6461))
* Resolve model metadata cycles ([8d50a4c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8d50a4c8893f72c82fbb4e65bde04cd8561f668b))
* Run release automation on Node 24 ([0664b24](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0664b248bdb90123c457687c6c1942f30657ef62))
* Set test email recipient in open handler ([a9aab5f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a9aab5f56bf22b6849e1b8eb1db96ad62a0d0c98))
* Stabilize email template highlight keys ([d59e644](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d59e6446f53004ed71e93c10ab39275558a09315))
* Suppress rejected websocket retry loops ([aaccf2d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aaccf2dc234b44bbd203879dccba489009feb78a))
* Use native appointment card selection ([5a2554e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5a2554e25b0dc3d024363407ab93680e04b84470))
* Use native calendar event controls ([fbee909](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fbee90969935fbb3b36a4ecfd520c3e17d25fd08))
* Use native inline edit trigger ([6963d0d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6963d0dfbee4bc6c39f03dddbceeaa25864c988f))
* Use Set for platform email variables ([7992805](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7992805386829577cb8fa959519a1ebca719990b))
* Use Set for surrogate multiselect values ([2e6b2a7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2e6b2a70db9367dee3df87998dbd103e24cd9f7c))
* Use Sets for campaign selections ([fe53fe4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fe53fe46c142e5cfdb11401029ec61b773b8ef66))
* Use Sets for template variable checks ([7cd4c12](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7cd4c12ca69a6699a343672076b7428e0737c99b))


### Maintenance

* Enforce Base UI primitive boundary ([12393b3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/12393b3ff330fc42b3905e8ef4c3203143ee3f99))
* Remove unused web dependencies ([3981c5e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3981c5e4f3eef858448e6a393011a1326e2e13b8))

## [0.91.45](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.44...surrogacy-crm-platform-v0.91.45) (2026-07-01)


### Bug Fixes

* Align frontend pipeline semantics defaults ([b259c12](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b259c12f5f2940e1e2126eaddcf065537799ad85))
* Clean admin data React Doctor issues ([092303f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/092303f2c4c7bad8b237805cb63a3572f7ad4947))
* Clean AI assistant memoization ([f1fc508](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f1fc5085b028577734fa0efb6a23d4338975f46e))
* Clean AI builder memoization ([cb5f1f2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cb5f1f2666bfc320e198c595b2e47439f37913f9))
* Clean AI chat React Doctor errors ([1659c36](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1659c36d417de8cb6a48e3374f1a057881f03dc7))
* Clean AI Studio compiler flow ([dcab79a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dcab79ac62582ae6f50cd30436b1d053a45cc281))
* Clean audit settings memoization ([ddb5f69](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ddb5f6900bf349cd3a75bcf359ac0c5242caba58))
* Clean auth provider fetch flow ([3b5a9d2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3b5a9d23a9d7a8e862977030bc89cb5671576d08))
* Clean automation form builder memoization ([73176c0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/73176c08e3d5562a78dc3f0330908e1d1219c216))
* Clean automation page memoization ([d73a818](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d73a8183addd300c3daa8b661df01de27958dc88))
* Clean calendar React Doctor syntax ([d51a518](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d51a51874c8ba871ee93c2c1373412a2c978531f))
* Clean campaign React Doctor errors ([a72b3dd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a72b3ddd962f6cc1e802b3f24c332418c03c914d))
* Clean CSV upload diagnostics ([8952e4e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8952e4e0f5b90e8eb07854c949866e1087f64051))
* Clean dashboard chart memoization ([0e5fae2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0e5fae2c41e1240d5072bfdd1679ccce7584f010))
* Clean dashboard filter memoization ([44f9190](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/44f91907dc8e659d247220fdbe86d20c70bfa6b7))
* Clean email attachment memoization ([cd3bd18](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cd3bd18c4cf5711a70711544b41c5ccb45943161))
* Clean email compose memoization ([6dc7813](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6dc7813bba37ed91058bdbfbfe44a8dbd696df94))
* Clean email template memoization ([02f25a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/02f25a462de2c10d7d30f82a8df347c061dcf070))
* Clean embed form state memoization ([fa44b7c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fa44b7c98035efe91bc5b5f1e71f0c6f160bea66))
* Clean embedded form React Doctor errors ([0aae4e1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0aae4e12c502f0fb9cf0ec5478083b2d0d68c948))
* Clean form builder document memoization ([6a957ca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6a957ca1c41ff20e69378cc6e1b0c4785f702bf4))
* Clean form builder memoization ([5fe5fdb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5fe5fdb2f5a9d2aaf8555a36a386068e8b66263d))
* Clean form builder settings tab sync ([9f4155e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9f4155eb441a83d5c81253b15b0e5cea0b0e451b))
* Clean form builder state memoization ([286f2ca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/286f2cad050dc219f2b95fbf0a7b1399af8ee387))
* Clean forms React Doctor errors ([2cbaca4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2cbaca4c894d6bf341e71f0353ba0c9965bbfbd6))
* Clean hosted intake React Doctor errors ([cfd54da](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cfd54da9632e323e0c25769618e3be3f9d7ec1a6))
* Clean inline date field diagnostics ([95b2545](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/95b2545e075d54c74f12f4d3223cc52d3f2e77b9))
* Clean input group accessibility diagnostics ([c09fd66](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c09fd6653a881b943933e0a0d8a82262498f1aca))
* Clean intake form compiler warnings ([842bbe0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/842bbe0680408b3e61f5e53a2be436fd24b5de38))
* Clean integrations React Doctor errors ([3216534](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3216534eb2924a9468652114cce58ba08a36a233))
* Clean intelligent suggestions memoization ([ea732bc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ea732bcb01de36a70bb314d666aa5f173b4baaaf))
* Clean intelligent suggestions React Doctor errors ([2476e3f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2476e3fef005149bcb9f50e5b79d375e7fcd50ef))
* Clean intended parent clinic editor finalizers ([496f3c6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/496f3c62690aabfad3fa8d37c548e5e86236a116))
* Clean intended parent match proposal memoization ([444fa06](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/444fa06c5117cbdc4e8c7569dce4df5d4c9f45b0))
* Clean intended parent matches memoization ([2dee5b8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2dee5b852e1d171a6bdee41051b4fc1809d8c7fd))
* Clean intended parents list memoization ([8ff506c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8ff506c6aff907dc65db09ebbfb913e906777db2))
* Clean interview comments React Doctor errors ([85e7c97](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/85e7c9710d0cc40c00d1b19c34cd93f6f0d7e268))
* Clean interview context compiler flow ([1a38390](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1a383905b00483442d9435f5b30762481189add5))
* Clean invite acceptance fetch ([49cf369](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/49cf3694fb62c5f0817e5c1a68ce48a71313f117))
* Clean journey export compiler blockers ([39a4855](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/39a48550a91e199182f9125bb1114e1c849864c4))
* Clean KPI sparkline sizing state ([963b07c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/963b07ca256993de73d6b86c59fc7fee76e4c5b7))
* Clean match detail data memoization ([898d4c8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/898d4c853d4fc87e3e640bb9b66c318dc027709d))
* Clean match detail tab memoization ([d4b3705](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d4b37053cfecde36905f128d58d19f0c4d8464a5))
* Clean match tasks calendar memoization ([827d656](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/827d6565c4806fd249e00b6f722864a0bf667ea7))
* Clean match upload dialog diagnostics ([82d359f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/82d359f9625aba495191930eedabfb4139cf92b9))
* Clean matches dialog memoization ([2c45ceb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2c45cebe6622382e32ec92ced3ae210a696c6694))
* Clean medical insurance section derivation ([51e5e52](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/51e5e529ea6f4f4174edf82675bbf807502d1631))
* Clean meta asset memoization ([614e62b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/614e62bece47f5c62a2d40008001f73ebb0eedab))
* Clean ops agency React Doctor errors ([2f0fea2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2f0fea232a54274da0a6b042b2faea99d8915bf9))
* Clean ops alert action finalizers ([158ddd2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/158ddd2a5614fb036e9f412265545443dd2c5d8c))
* Clean pipelines draft memoization ([aaa2e76](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aaa2e766e29899bbb14f73ecc333b0931ae61002))
* Clean platform email template memoization ([f562ba5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f562ba503ce9c1283748f538c73d2479f897757d))
* Clean platform email template React Doctor errors ([48c50f9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/48c50f93187a7b5de7be711b45c74129edd8c11e))
* Clean pregnancy tracker finalizer ([7316386](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/73163860cef1227aa6a256ee0d9c2b2fbd3973ce))
* Clean profile card React Doctor errors ([988b89b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/988b89ba6a0fdf163b40621edeac9f7640530658))
* Clean public height field sync ([72bdcb4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/72bdcb41fa51de64ce9a6f3e0ebbfa54204a8a93))
* Clean publish dialog state ([54ca963](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/54ca9637d55f409a2f7f764b9756b832211ff0cd))
* Clean reports export compiler path ([c17410f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c17410fa342ccdb8baedb8492bba2fb456a28724))
* Clean reports memoization ([bd1b0fe](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bd1b0fe9d0272dc365a550503ce139ec4738b924))
* Clean search page memoization ([7486f93](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7486f9398e61b5a960298ece9702d7a8bad4edcb))
* Clean session revoke finalizer ([b1615ff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b1615ffde155f7d4b89bfa40542b2dff5900258c))
* Clean settings map memoization ([a97cd8a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a97cd8a3023ff991c0ed540b17a0d5b5ba7149be))
* Clean settings page React Doctor errors ([161548c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/161548c210453aebcbf8365901a8842c93aa0428))
* Clean share dialog embed settings sync ([047db44](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/047db44dfb7086c4fc867891e708fffacd67e4d0))
* Clean shared component memoization ([fadf776](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fadf77613b4f2c52c4cc9a5fc366b6b0a880aa9f))
* Clean sidebar search memoization ([51eb027](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/51eb027de1b61152cb0c66ebe35bfda9af0fdb93))
* Clean smaller ops page finalizers ([2e0b39a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2e0b39a156cb5d223b9d5091c40ef553431eeda4))
* Clean support session finalizer ([e611a49](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e611a494fbdc59a535d771fff18d1c75a38963ca))
* Clean surrogate application React Doctor errors ([1fdef3c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1fdef3ce3fe1d955f39d10bae45aadd0c1a3eaad))
* Clean surrogate header export finalizer ([2ebcfd6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2ebcfd6a22f604bea4b1e65a96b2f0bab40b4cea))
* Clean surrogate overview React Doctor errors ([8a6729b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8a6729b11fb10652adebca426038dd3d48b72764))
* Clean surrogates filter memoization ([f4ea868](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f4ea868d67671a728bd7d5234f720d94bf1e3db5))
* Clean system template edit React Doctor errors ([76b72e5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/76b72e53a9496b021e2d72c40d1b6b61fc206c29))
* Clean system template new React Doctor errors ([c7a85e8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c7a85e8b3f922cd36bb2f893d43ccad313fd761b))
* Clean task edit modal React Doctor errors ([f21d3a3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f21d3a37e5ab750525b6248a0443593186971d72))
* Clean tasks page memoization ([741ddc7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/741ddc79aeee2d7e1971e82f3f53bb71cbcb47b3))
* Clean template form builder memoization ([8afc6c6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8afc6c68ccd0a02c15fd090b2a306f20a9356c94))
* Clean templates landing memoization ([0644e7a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0644e7aa3a1ea69f5007db0ede9971862fe5168b))
* Clean tickets filter memoization ([4caf79e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4caf79e309b203cbc10e4a9801f554257a26d768))
* Clean trust info editor finalizers ([9c9d258](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9c9d258987c30aa2eeea65bae488bb85140cd03f))
* Clean unassigned claim handler ([e7836d4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e7836d44df8c2adc809740d31ed4637a82a458c5))
* Clean welcome profile finalizer ([7688392](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/768839202ddfa037e26b5af771b200537e4d441a))
* Clean workflow template finalizers ([2d82e8d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2d82e8d91546e3b3816dcd2827f624cb41f80ed0))
* Clean workflow templates panel ([6ff2cc4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6ff2cc456aa2af347b316038a4595f3d9f74d47e))
* Consolidate count and accessibility fixes ([5dd2bf5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5dd2bf570b92b498521308210091579a295518e9))
* Derive date range calendar defaults ([341893c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/341893c1e065f2f7328626440ccb3ebac9d34bd5))
* Derive journey timeline indexes immutably ([0edf67a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0edf67af65f8648b6a4fae2076deddd29abc35cd))
* Derive self-service appointment timezone state ([0ffb255](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0ffb255e23f5d2e94c97a1554ef3f95e2e2d8d31))
* Document exhaustive deps exceptions ([caf9100](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/caf9100185f887abf047f906b55f811566fdb197))
* Exempt logout from rate limiting ([a27c07f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a27c07f5b0e280df0325b7044bc6a0451b997780))
* Initialize notification permission without effects ([d749de0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d749de08b409b195ce7fa20c2fc5b9bfa222f581))
* Label form and interview uploads ([1a6aa0b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1a6aa0bc70b7d34894768cc9c755fba2813bbb2d))
* Load milestone image previews with queries ([360cf07](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/360cf0780ee57ac4052d7b92d83d6bfcd4b5ffa0))
* Preserve surrogate stage memoization ([89303fa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/89303fae7820f1d37a03e1efc18ca14aaf9a68fb))
* Reset calendar detail state without effects ([a0530f7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a0530f73f2d3459f3746162b78d3424ce7a70bfe))
* Reset date time draft without effects ([618d51a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/618d51a8ad7af89270713379b0b8887be9650aef))
* Resolve Gmail thread stitching regression ([ef5cc03](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ef5cc0381f7e81e6231f7c14c12c34c369f1d455))
* Resolve initial React Doctor findings ([5fa5307](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5fa530710a080b418d58ed66001f7f6ea98569e0))
* Subscribe mobile breakpoint without effects ([e138a63](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e138a63deef258ba8acdf27a5ed27839a284c607))
* Use native form builder field controls ([e67b96e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e67b96e2e68df05f69b584e0987bbdaded726044))
* Use static submission form API imports ([769f477](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/769f477518abc25d396333cdad269a9b660e8aaa))


### Maintenance

* Harden frontend package policy ([06c94ae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/06c94ae231c1c85b895f109c4ae53df496d5efb0))
* Refresh frontend dependencies ([a80c003](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a80c003ab320ae3101ab0ac0a7bebe24acc2bb3f))

## [0.91.44](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.43...surrogacy-crm-platform-v0.91.44) (2026-06-25)


### Bug Fixes

* Apply reusable public form field defaults ([b8d0fb8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b8d0fb87f7d3d7af48f1f9afbbabff22122eadc8))
* Harden public pre-questionnaire validation ([604b57e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/604b57eee9b6a206c211347177c512a7be24d0f1))
* Preserve public form logo branding ([f623bee](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f623beece3d27ef4bbb08126f21e88e11c2d39b0))
* restore stage change dialog layout ([7b3ec3c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7b3ec3c5b180b29d7c7dc2c38a53e52fdf38502f))

## [0.91.43](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.42...surrogacy-crm-platform-v0.91.43) (2026-06-24)


### Bug Fixes

* Promote website intake leads ([9e70f94](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9e70f94d1ff4c0cad5b9ee89869421c0ecb20f51))

## [0.91.42](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.41...surrogacy-crm-platform-v0.91.42) (2026-06-24)


### Bug Fixes

* Remove embed contact consent checkbox ([d90d16e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d90d16e9909510a71dd3a34a5353dd72404acd85))

## [0.91.41](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.40...surrogacy-crm-platform-v0.91.41) (2026-06-24)


### Features

* Harden public intake submissions ([9f5410b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9f5410b19441a94260fd6efdf7d6207ba1895364))

## [0.91.40](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.39...surrogacy-crm-platform-v0.91.40) (2026-06-24)


### Bug Fixes

* queue CRM dataset leads from internal embeds ([6050c03](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6050c03164e02b6eac60f54852b758ca4aa2400d))
* select published form for workflow templates ([b3eeecb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b3eeecb7d46276efea7e639e394c108fb069b449))

## [0.91.39](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.38...surrogacy-crm-platform-v0.91.39) (2026-06-23)


### Bug Fixes

* **forms:** constrain share dialog layout ([bc3d1aa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bc3d1aaa38a3bb7caf10c47db2c58dfeddf35b93))

## [0.91.38](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.37...surrogacy-crm-platform-v0.91.38) (2026-06-23)


### Features

* **forms:** support editable public form headers ([b3d0856](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b3d0856e884616691fa95872194961756c640b07))


### Maintenance

* **forms:** drop unused preview props ([3470893](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/347089357a24709ca19e2c26a90e047df63b5a68))

## [0.91.37](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.36...surrogacy-crm-platform-v0.91.37) (2026-06-22)


### Bug Fixes

* clean up deprovisioned user integrations ([7e3f330](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7e3f330faa6ef8949c551c088e1818c2417ff7dd))
* harden auth revocation and import counts ([a203013](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a2030134f3814ef2c5208537f2a57d516a3711c7))
* publish lead capture forms with default links ([ea42a37](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ea42a37ba23f346fd36bfb9c765e80262ff7cd64))
* resolve frontend audit and compiler warnings ([5d0d0bd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5d0d0bd6b0ec07e8c7e6511d6bc8d47edee8a031))
* restore CI form publish expectations ([3dadbd9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3dadbd9e1d54ce50702f0a429d0cd115ebbb81f7))
* update audited backend dependency pins ([09735f0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/09735f025940fe281deed9db1e52acc3cbb4c952))
* update audited frontend dependency pins ([e040dfe](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e040dfe32936bab9bfa7d2e98c64bec330ed2cf0))

## [0.91.36](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.35...surrogacy-crm-platform-v0.91.36) (2026-06-15)


### Bug Fixes

* make stage change sheet scroll on short screens ([5d4f42f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5d4f42f790df87613c37867c31e1bb4b5aedce25))

## [0.91.35](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.34...surrogacy-crm-platform-v0.91.35) (2026-06-15)


### Bug Fixes

* restrict intake visibility to assigned cases ([fd350a6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fd350a61653a08afa07d6436bc9412882aebc7f9))

## [0.91.34](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.33...surrogacy-crm-platform-v0.91.34) (2026-06-15)


### Features

* add intake pool access grants ([5a60e59](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5a60e59cb141ccdfe5208b7c2e619e938e30f1b5))
* **api:** request-scoped multi-tenant org-scoping backstop ([#511](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/511)) ([bfae8b5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bfae8b50021ca13499e64eeb59b09f37ef56b420))
* **api:** type all credentials as Pydantic SecretStr ([#509](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/509)) ([7ed1df6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7ed1df645566f2321b7d19f2d8a6a71809533c42))
* enforce surrogate access policy ([819b030](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/819b030855e3c53fe0317d0f5c147c1096c1c623))
* manage intake pool access in web ([fbef7f2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fbef7f203d1981b897937ec40fbce022d6e4a12a))
* **web:** enable type-aware promise-safety ESLint rules ([#510](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/510)) ([99d10f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/99d10f57ceb6fdb282dd7b49a49017af36762643))


### Bug Fixes

* align release automation and grant timestamps ([96225ba](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/96225bab271235c7a0cbe4f6d90686422e4977d5))
* skip ci for release-only prs ([2d789e1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2d789e1996a2baec161306643aea47dd8b5fe3a9))


### Maintenance

* **web:** adopt Next 16 / React 19 modernization quick wins (Phase 0) ([#508](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/508)) ([148608c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/148608c2981f2d5e20d5b4f16c944e3105cbe152))

## [0.91.33](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.32...surrogacy-crm-platform-v0.91.33) (2026-06-14)


### Bug Fixes

* Avoid uv cache upload races in CI ([e012160](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e0121609bbd1f1ecf21606c1b7fab5731e87c883))
* Consolidate security and performance fixes ([81d850f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/81d850fd910e98b6df43df1703edafe5b15333e7))
* keep app version fallback in sync via release-please ([#499](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/issues/499)) ([4d55972](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4d55972d864733e621128749a521147111fdc8b2))

## [0.91.32](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.31...surrogacy-crm-platform-v0.91.32) (2026-06-05)


### Features

* render assistant messages as rich text ([8a35f74](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8a35f748fce3b25c6b5489eb865d662f7ca0423c))
* seed pre-questionnaire lead form template ([133cc15](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/133cc15838316effaa27f712fe9f123e3ba64284))


### Bug Fixes

* bump pyjwt for audit guard ([c9db577](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c9db5778fcc78021cb1e9561096d201c1e5420ab))
* compact public embed form layout ([ed24209](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ed24209a3ff9589987d5f077e458ea11075f2706))
* consolidate meta performance counts ([a68ac2c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a68ac2c97abe89a10dda46f64439c6da05a4d382))
* keep sidebar active state exact ([39b4dae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/39b4dae5c310a7ac7ba5e35624000cbb2a3f524d))
* label icon-only record actions ([5e71447](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5e714470c17468f44788af8b4e931604f555c097))
* rate limit invite acceptance routes ([5909ac6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5909ac6e516c81a6c817c81f97c4024fb850c539))
* reschedule pending scan jobs immediately ([4781582](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4781582974922df7ff70092d03d2fa508c820e33))


### Maintenance

* update frontend dependency guards ([a24ffc7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a24ffc76ca64eccaed3b4a9e56a6b1bff4eb60b5))

## [0.91.31](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.30...surrogacy-crm-platform-v0.91.31) (2026-05-30)


### Bug Fixes

* keep manual appointment templates visible ([3eaa43c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3eaa43c3fad1f26df2e3bacda918e84f80dbce16))

## [0.91.30](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.29...surrogacy-crm-platform-v0.91.30) (2026-05-29)


### Bug Fixes

* Emit structured ops log fields ([ad644da](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ad644da4949f83ed1289ffaa3795c6ef79b968e9))
* Gate intended parent dialog lookups ([0fce48b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0fce48bc87d087ec69f779ea95fbb8dc2f9078b5))
* prevent workflow templates in case emails ([b6fc703](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b6fc703df7e739a15438176884ced5afa0d0d733))

## [0.91.29](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.28...surrogacy-crm-platform-v0.91.29) (2026-05-28)


### Features

* Add structured ops request and email logs ([465c8b2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/465c8b234e9753b0a879d538ee03b6b4da6d31e9))
* Publish OAuth review pages ([8339d8d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8339d8de23fa92c32fa985f869c2f2452e033f87))


### Bug Fixes

* Clarify sensitive history activity summaries ([bc61a71](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bc61a710f86cda117f23a5b2b60cc823de920d27))
* Gate organization integration queries by permission ([0a7b6e1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0a7b6e18f8c3b833c94a2e1814a347e68692adef))
* Redirect tenant roots to login ([5943d70](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5943d707eb1c773e94a49b82265bf6abfaaf476e))
* Show permission-specific load errors ([0ba66d0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0ba66d04b73b6c1fbaa36f7fae299d9f77f58110))


### Maintenance

* Ignore generated Playwright MCP snapshots ([8ffa031](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8ffa0310ce69ca8fe66b750be81b4e2518cc33c7))

## [0.91.28](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.27...surrogacy-crm-platform-v0.91.28) (2026-05-28)


### Bug Fixes

* label icon-only controls ([619a6a3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/619a6a3feb8f059604c84dfbe0937acf37f882c0))
* reduce analytics count queries ([2a58eb4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2a58eb42bfad4f2a717b7972af024123e6a407ea))
* update security dependency pins ([b631752](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b6317521d8f4e260f337a60d2abca43efe4cadbf))

## [0.91.27](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.26...surrogacy-crm-platform-v0.91.27) (2026-05-13)


### Bug Fixes

* Refresh safe Google email renames ([ace2d7b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ace2d7b4913ae94f693b3bce7f44c6626a5c811c))
* Surface selected Google account on auth errors ([af153fa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/af153faa1d6e11b1ae9f6482263a34e011d558f4))

## [0.91.26](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.25...surrogacy-crm-platform-v0.91.26) (2026-05-13)


### Bug Fixes

* Allow existing members to bind Google login ([c3884fc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c3884fc0d81d77b61bac4279910511418ad834b2))
* Force Google account selection on login ([a57feed](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a57feed74c443afbd63bdba49f8f086725953a69))

## [0.91.25](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.24...surrogacy-crm-platform-v0.91.25) (2026-05-13)


### Bug Fixes

* Clarify login auth error states ([cbeefc1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cbeefc13406da8889532cd515157da46f77d2e35))

## [0.91.24](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.23...surrogacy-crm-platform-v0.91.24) (2026-05-12)


### Bug Fixes

* bump next security patch ([24f69f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/24f69f5f63f976ccce9b987bb6161d4dc2e5f0f9))
* hard deprovision removed members ([c426f7b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c426f7b65bdfa29270557c88c627e67a5caef299))
* prevent reused google identity from reviving removed users ([e57f681](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e57f6813d6a452e0ed7bb3faa56119ef7acf3c83))

## [0.91.23](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.22...surrogacy-crm-platform-v0.91.23) (2026-05-12)


### Bug Fixes

* bump urllib3 security floor ([9bcd499](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9bcd499185ce030cc5476cf6d76f05776b6c501d))
* Move AI Studio image paste into composer ([189c519](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/189c5197473876d5de64cff81d030afc8d89c23f))
* preserve invite context through google sso ([0e40f68](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0e40f68ff3a16c557b1e889c225d7d2d448b56a0))

## [0.91.22](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.21...surrogacy-crm-platform-v0.91.22) (2026-05-11)


### Features

* Polish public intake form layout ([3eb2975](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3eb2975aefeef490f440907b1e70d79e64377d74))
* Refine public intake field controls ([2a7d0e9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2a7d0e98100748ee96c32c83ecda911f5b398d7a))


### Bug Fixes

* Avoid empty public intake draft sessions ([0d9b47d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0d9b47dd900090516a80ee39ca8913867ef1a4bd))
* optimize workflow stats aggregates ([8928f0a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8928f0a7222dd02c5379a324590c5bdd8e620cea))

## [0.91.21](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.20...surrogacy-crm-platform-v0.91.21) (2026-05-10)


### Features

* Add AI Studio samples gallery workflow ([6bd0c4c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6bd0c4ce0a54de6a2af6e51530df4635185b17a8))
* Support AI Studio reference images ([3cad381](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3cad3810204eda609a3c18d6129e860a17d60c61))

## [0.91.20](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.19...surrogacy-crm-platform-v0.91.20) (2026-05-10)


### Features

* Add AI Studio backend generation ([da88883](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/da888833862c5a606e3b6b1e05dc26a954a285bd))
* Add AI Studio preview UI ([818dab2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/818dab24385d93654d60ee5e06375c0ef63217c1))
* Add embed setup diagnostics ([f671876](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f6718764b992b4a09d93de7955aa1fdce3485285))
* Add embeddable intake form UI ([f9b8d51](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f9b8d51e4f35a44174c2c7154e06c48554a0da14))
* Add public intake embed backend ([9974bc5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9974bc56bd744b2a3eb16f3596045a626dadfcca))
* Default embed tracking to enhanced match ([285b0ca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/285b0cafa7fc835692ad453cc8b6acc818737016))
* Harden public intake embed backend ([c346650](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c3466501b7464d2f0310de24f558b8d9c4d61610))


### Bug Fixes

* Add suspense-safe client route wrappers ([825d7dd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/825d7dd7c549bf7d4d6cce243ebdc12239c938fd))
* add worker scheduler scaler iam ([d41b938](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d41b938a47f22f858526996d1a2e14df2bf3eddc))
* Align AI Studio timestamp migration types ([1842ca3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1842ca31aa9e90095bbb9be9f30911ed52fd2a16))
* Allow AI Studio assets to render ([7b0750e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7b0750e7cc2317e257e07b6e036d6a93284dafbd))
* Batch appointment settings state updates ([f4ecff4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f4ecff46049b2b805d36aae2203f8baed349bc4a))
* Build import payloads in one pass ([6d8383e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d8383efbb9ccf8e753e01c5c2a016f133d04b82))
* Cache custom date formatters ([8e5daef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8e5daef1de3ca08f84e513c564b3d5af0bead2f9))
* Cache timezone date key formatters ([d0d54de](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d0d54de68bc7d7af77259323df1c1d29db66ce52))
* Clarify public booking contact action ([b3ae8ea](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b3ae8ea97ddfacd17935814d5258c47a24c67806))
* Clean small React Doctor source warnings ([dd414ad](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dd414add014149ba67e7cbbd82cda24e4dab4bc2))
* Code split dashboard KPI sparkline ([da9ff40](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/da9ff40f97663cb0c949d70a61bc82f308fcdb15))
* Combine form builder MIME parsing ([fabd94b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fabd94be710f20ae91315515aff854921fdd5636))
* Combine interview connector filtering ([bb75776](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bb75776c8c06fb7056dd48d0ba0be099422250a5))
* Combine pipeline remap ranking pass ([54d68c0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/54d68c051dfbbcbc380efb7edcae175daf028d68))
* Combine surrogate contact method formatting ([f1bfdb3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f1bfdb3e984d94cfdcb38fbfa7fc6aee35499549))
* Combine team bulk selection pass ([dcfe42f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dcfe42f23f291e0b42714856c2f57f7edebfa276))
* Combine template variable filtering ([f695acb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f695acb29dec492cea4293aad828958c15fadecc))
* Default shared intake links to internal tracking ([ee85951](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ee859518e1dfa9747f28e3dc1dcdb7884134d2c7))
* Derive activity timeline lists in one pass ([0e2f80c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0e2f80c3edce700dc3d5fd1d37793494de0e8bac))
* Derive public booking confirmation state ([359cc09](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/359cc09c6c0175847deec53e8b255428bf657c88))
* Derive task calendar events in one pass ([bd5f3c7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bd5f3c7dc60e47b6cf75b06681451c5651a7b31f))
* Destructure dashboard router push ([19480df](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/19480df1af4ba41c8f2e9b6dc79ccfb906290299))
* Destructure small page navigation methods ([4133b03](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4133b03556f624e6f836a1231f7e6f4216df66c4))
* Harden production API log failure paths ([536e795](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/536e795ac40be78f67600a82a9a7604c8c431e3f))
* Hoist meta spend formatters ([4882bf0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4882bf0f8a4acedd91e3e5f7d73692766ed24b12))
* Import API client directly from leaf modules ([0177928](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0177928fc7dd8d7a09b5c2242ed2cca1796265ed))
* Invalidate mutation caches consistently ([d0cdc96](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d0cdc966d4631463002f1bd42a544528cf44e892))
* Make AI builder keys duplicate-safe ([f32a150](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f32a1501acb85ddb153293b87eb8be4f665d4da3))
* Memoize cached formatters and app link navigation ([cd9ad90](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cd9ad90f5b41d54c1df51cbae42e167a89493bda))
* Memoize production date formatters ([09970e7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/09970e73e8236d05830e51da9608b64e3c278bd7))
* Move unassigned queue search params server-side ([9aa4e9c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9aa4e9cb12a595a52aa29f99468f3454018d28f0))
* Move version history preview helper out of render ([9534836](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9534836986809c2e7031fbc15c9191fbd62c6a83))
* Parse quoted height import values ([155681a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/155681a585215ac8b67f8fdbc1a90cfaaa2e0be7))
* Polish match dialog form state ([f624066](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f624066d55ce8ec984a1a5da7b38994eee7a7ebd))
* Polish React display placeholders ([d6a78a0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d6a78a0bb7513490d085dca8ef7eda8ce6bee730))
* Polish React Doctor UI details ([6b06484](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6b064845b47a02840d6581e0c6a4658dbd976431))
* Reduce avoidable production routing noise ([9470dd3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9470dd3c9bce8d2f99ecdaf4bf5dfeb752bbd902))
* Reduce ops navigation render churn ([90e7794](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/90e7794cd7e803fba95e52f096d4017f6a1e7c4c))
* Refresh AI and form submission caches ([35438ae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/35438aef851af1783d1d72dba1d945c7480ab4cc))
* Refresh CRM caches after generated work ([62b734e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/62b734e31f29ec1dff1d6cbd0ed1fcc23d2fe19c))
* Refresh import and campaign caches ([de50964](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/de509644d4c3a8bf73e1053f873346aa92763440))
* remove legacy global resend fallback ([232fe8b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/232fe8bba1dbf21e91f8d3b2196b1ed22a8be131))
* Require explicit unsubscribe confirmation ([8ecf88b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8ecf88ba2738b7ad1d5d8a4d8f599aa027e8c22f))
* require gmail for manual case email ([083d44d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/083d44d56dc6998044943174005b56a3deec423c))
* retry transient google integration requests ([6a04ca4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6a04ca4bf5662b1bd18c1b33eb89b1738a6f5d99))
* Sanitize rich HTML rendering paths ([c8d77ec](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c8d77ec5b8ee20d94c99849a0793fc835f3778ba))
* Simplify theme toggle transition ([ff36ffb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ff36ffb386a6f66ac8891da0996cb5e5f1363f2d))
* Soften pending comment input styling ([e202bf3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e202bf3606b2d5359fc70913c3c8fbd11468a78d))
* Stabilize agency invite time rendering ([622f088](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/622f08818b60b7d9de69cdaa95996918f7ceef25))
* Stabilize app sidebar rendering state ([a96b457](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a96b45749ba689e1c2df8ba7116ce6ce647a8f3d))
* Stabilize case details print output ([e8c1922](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e8c192202e101c17f3440eb82d633a59273f1c5b))
* Stabilize date time picker draft state ([0e147b7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0e147b77e292cb267d275898497606775630002f))
* Stabilize document listener subscriptions ([8b48003](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8b48003c21758c9a82e25e0131580aa2445124a5))
* Stabilize field error rendering ([97a7dbf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/97a7dbff486dd520b55c775b13309cf290d820d7))
* Stabilize import page rendering ([a5202dd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a5202dd9b1f97d55bca08fb4751f6f6198253987))
* Stabilize inline date draft state ([eceab80](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/eceab80a5d15e688ce59dc911d95987b804c71b9))
* Stabilize inline edit and loading keys ([a8c3367](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a8c3367c9d3b7163c674d10c0762e00021086af4))
* Stabilize ops agency time rendering ([4ab894c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4ab894c856b478582ce309557d18f44446a922b2))
* Stabilize ops list timestamps ([1d1f705](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1d1f7059b9c54a72bc8a44ccb06eba5650430de0))
* Stabilize ops template timestamps ([1dcf5de](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1dcf5de53b5fa3edaacd90227b3e6e4054b0fbde))
* Stabilize parser warning keys ([9c89ad9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9c89ad972e8d70ca8727d1cc64c028676df94c78))
* Stabilize pipeline stage keyword colors ([4386498](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/43864985429815ac241bf0ef62ab65877c13eff7))
* Stabilize public booking calendar keys ([3a96b49](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3a96b49b0f7ef886a5ec863c9bf99c3725af5a00))
* Stabilize remaining timestamp renders ([ec8ee27](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ec8ee2730dba0f9e2b27b55c8372efae6af1fa09))
* Stabilize report chart keys ([a70d61a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a70d61aea8c455c116b26ddeabb77a63dbc39d09))
* Stabilize rich text preview hydration ([0812826](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/081282670391b4c47a5811b7d1b8d8e664e08253))
* Stabilize rich text preview hydration ([caf7cef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/caf7cef209c556bf91f4f0b7daa0783af02ba780))
* Stabilize share embed setup rendering ([27e3a3a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/27e3a3aef162745dae9c616c382b157353ddfeea))
* Stabilize slider thumb keys ([092e408](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/092e408cd3ccbf8473a86adc13860158e86e9d66))
* Stabilize sortable table header render ([d24f66b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d24f66b19fd5fbeab4dd559db0ea5591efc544c9))
* Stabilize support session dialog state ([0cc9047](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0cc90475cc32b8364f94a70c3ae52c66417fb370))
* Stabilize task approval time rendering ([f81e08b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f81e08b5b62a1ad5595317c97828affce701d27e))
* Stabilize timestamp rendering ([2025d1e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2025d1e820324ccce5c3c46dd6924dcb0e72c234))
* Stabilize upload and comment scans ([fbb3fdc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fbb3fdcbed1ad18eb5179d8e08705a5b0e7be73d))
* Tighten settings cache invalidation ([250fa77](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/250fa77ab7ba0d9738828d329c17e17e62b815c7))
* Tighten string search lookups ([f1cd865](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f1cd86543f9c2c8f9f63ff4a8e9b6b4fe54fb0d0))
* Use brand neutral form library styling ([0720011](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0720011743f08dabd5ae4e409e778e2f179417bd))
* Use functional booking form updates ([bc6ef12](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bc6ef12e91bf409db949fdac1ee8a27604e78a73))
* Use functional intelligent rule draft updates ([5262fc3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5262fc307ec29f8810afc7547d32ed076f7805dc))
* Use gap spacing in alerts summaries ([50d6b63](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/50d6b6379be2f9f43cf17b642cc787296367a43f))
* Use gap spacing in CSV validation options ([b285b69](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b285b695d441f96d422093150351e2614eab2ea6))
* Use gap spacing in integrations settings ([f97c782](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f97c782129ee7dba624dcfc052b92e3e3d984c9d))
* Use gap spacing in match dialogs ([33335c4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/33335c4d8384196add7140fd0c299fb41f45455d))
* Use gap spacing in Meta and AI builder ([46f2c36](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/46f2c362ecec15e3b8a07a7ae794524b171b021a))
* Use gap spacing in ops metrics ([8b1459a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8b1459a5d4c9779004557b46410f34a08a801cf7))
* Use gap spacing in reports cards ([e0c93b6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e0c93b6445611fd0706b9cb606a2b6e8d46d0254))
* Use immutable sorting for stage timelines ([dba8761](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dba876116d5432157c21ac1f1431622cb662e10a))
* Use immutable team performance sorting ([e3d3927](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e3d392791c50bd0f4147a7cd8b663614fdbaf117))
* Use plain punctuation in integrations copy ([d8714d4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d8714d41c8b244d6990c806db0221de2c8fdb7cd))
* Use plain punctuation in Meta asset labels ([138ff9c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/138ff9cb5cab0feb5ad2ac6205d2edd13b928c37))
* Use single-pass display lists ([79fd087](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/79fd087d6ad5fefe9ce5c97e11a2b95788e83d64))
* Use single-pass list normalization ([c77e4e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c77e4e3e710c3d89d954fd4267fb26c2a643a842))
* Use stable AI builder keys ([6a33b53](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6a33b533b9fcfba4bccbaed83220e7c19902ce11))
* Use subtle calendar event accents ([b62254a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b62254a32abd85e0332550606e03dd1d475c8436))
* Use typographic calendar save label ([3865684](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3865684b5aa10c0bf757f7b132f22d3ff163e473))
* Use typographic ellipses in AI builder ([44e8106](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/44e8106303001a8bbd676e881a05dbcbd7164877))
* Use typographic ellipses in loading copy ([f4c4a9b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f4c4a9bc229576ef7a52e99fd2e8e85e3ef057c4))
* Use typographic loading ellipses ([a2126aa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a2126aaf975b2e84f4b052d5929258871af4da31))
* Use typographic Meta spend loading label ([3dbf464](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3dbf464c01ffd28cbb3cfc64cd4c043569c08ccd))


### Maintenance

* Apply backend formatting cleanup ([fc4106a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fc4106a2aba65ad2b9d5fa0e6cbe671f7d975bbd))
* clean terraform cloud run drift ([bf1c7e0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf1c7e02a4eb1db2ca0a296465c4c878be20e6c8))

## [0.91.19](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.18...surrogacy-crm-platform-v0.91.19) (2026-05-06)


### Bug Fixes

* Show scheduled interview activity in timeline ([b8bd9ae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b8bd9ae779067bba200b2f9036ab75f0881662ca))

## [0.91.18](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.17...surrogacy-crm-platform-v0.91.18) (2026-05-06)


### Bug Fixes

* Bump backend security pins ([a8f1b4a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a8f1b4a9f1e9507feb559908756198c49f738311))
* Evenly space demographics metrics ([5fc527e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5fc527e8ba319e80b4bea9929791e40d707f6347))
* Show interview scheduled time in activity feed ([4d67d29](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4d67d29babf4773a06d2763fc1097c2b4a31de3f))

## [0.91.17](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.16...surrogacy-crm-platform-v0.91.17) (2026-05-06)


### Features

* Add embryo stage tracking ([484598d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/484598daf9056ac989065b6f255f208efed407be))
* Log scheduled interview activity ([4bedae9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4bedae9f34dfa38ab2e02d4f251e7872f4749b60))


### Bug Fixes

* Standardize surrogate detail pickers ([aace184](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aace1844cb3f998a53857362adedd72135899e9d))

## [0.91.16](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.15...surrogacy-crm-platform-v0.91.16) (2026-05-03)


### Bug Fixes

* Refine interview scheduling controls ([f9e2775](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f9e2775b2d7e54b280c46f4291084fdf1923feb5))

## [0.91.15](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.14...surrogacy-crm-platform-v0.91.15) (2026-05-03)


### Features

* Add surrogate gated address fields ([8cd56e7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8cd56e75082f0df33b5af910cb9fd2ca3e686ee7))
* Redesign surrogate personal info layout ([2a24455](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2a244553881ca774f1ffec7b3f0d1d71b7b609e1))
* Refine surrogate overview personal info ([016edda](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/016edda6c088c2b704edfa1c409189a62ad77ce8))
* Schedule interviews on stage change ([f9f34a6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f9f34a6f9bc5cf64dae895c844a125782ce9d52f))
* Ungate surrogate personal info ([78c667b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/78c667b97df8091aa083d017e18b126ef81484eb))

## [0.91.14](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.13...surrogacy-crm-platform-v0.91.14) (2026-05-02)


### Features

* Add gated surrogate sensitive info API ([78990e1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/78990e19dae4f0b0c9b00adf42046294f7605ecb))
* Add surrogate sensitive info detail UI ([f6ce215](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f6ce215b84b02c3bf49b2627bf27a70c2af560db))


### Bug Fixes

* Improve frontend accessibility controls ([c61419e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c61419e5b06d76d0b016aa3e3396ba24d8970c53))
* Optimize exact-total pagination ([7bf4756](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7bf4756a135b24dd059d5ee85c5555f18fb3b69e))
* Require remaps for dependent pipeline removals ([49316d3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/49316d3181986795e24bcc02626894881e380849))

## [0.91.13](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.12...surrogacy-crm-platform-v0.91.13) (2026-04-23)


### Bug Fixes

* bump python-dotenv security pin ([4890b4b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4890b4b1e51627c43609b047baeee420fe8b950a))
* exclude post-approval stages from stuck attention ([3e94554](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3e945540fe3921d2203d400b19f1d22956cd2ba3))
* narrow meta mapping review tasks ([050b53e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/050b53e9d354603fd01cbd0ccf693065eb751702))

## [0.91.12](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.11...surrogacy-crm-platform-v0.91.12) (2026-04-19)


### Features

* add surrogate outcome summaries ([620a6c6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/620a6c67b97c694626f65620c507582575d149ea))
* show surrogate outcome badges ([6b1476b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6b1476beff3f41abf2b468ca0226a9205f080908))


### Bug Fixes

* limit header outcome badges to active stage ([bf5c0cc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf5c0ccc7a1806c27e924c442e4e3aa048ede561))

## [0.91.11](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.10...surrogacy-crm-platform-v0.91.11) (2026-04-18)


### Features

* add surrogate default rollout tooling ([2765601](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2765601728cf92252b2ba31eca7d6120d7ae3145))
* expand surrogate platform default stages ([e3323a9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e3323a965abe0a2eaa43513b9ecc3d027dba9d3f))
* sync web surrogate stage defaults ([75bed1b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/75bed1bca603c067f170beb0393b4077e624cac2))


### Bug Fixes

* harden local attachment storage paths ([212a507](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/212a5070a3dfec7a729165f3bb193078896c4df7))
* remove empty ci workflow env block ([f552a25](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f552a25b0e64eb8c87783ad84213a0691d9bc21c))
* sanitize ticket attachment storage keys ([41d56bf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/41d56bfe5975009a2b9d6a0258ccdf3371f48dc7))


### Maintenance

* pin audited backend dependencies ([2a0de11](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2a0de1107fe61bc7088b5941f4b4fc72a8ac484b))
* update ci actions for node24 runtime ([f4bddf3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f4bddf38fd2cf844aed3c0d0dab18b29f3f55ffd))

## [0.91.10](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.9...surrogacy-crm-platform-v0.91.10) (2026-04-13)


### Bug Fixes

* align websocket hosts for local dev ([f11568c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f11568c8f9f087804a67165116adeda4453cde7c))
* bump vulnerable backend dependencies ([683f583](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/683f5839d737e07cfaadf6270955392c0cc4baa7))
* improve keyboard visibility for hidden controls ([2642469](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2642469086df81b787d427295e0c5494e5481fc3))
* optimize stats queries and rate limit journal oauth ([e15e51c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e15e51cfd2b77be8ee01a2dd15e00b5e086b5d47))
* resolve semantic colors for pipeline stages ([b7c7e12](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b7c7e12870a999243e09926f2fd6e055394beefd))
* suggest pipeline stage colors in editor ([26fc22e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/26fc22e93cccb70d11df6dac499ee13f9a34af6d))
* tighten icon button accessibility labels ([3f6974e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3f6974ef40a61d852954c42caf92163cc52f59ab))
* upgrade next to patched release ([19739f0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/19739f0ef5ccbe057c18b3b29bfeef2492258121))

## [0.91.9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.8...surrogacy-crm-platform-v0.91.9) (2026-04-07)


### Features

* add bulk surrogate stage change api ([21ca50e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/21ca50eaa05cfbdf2047c5d8aeeb7db61de29eb7))
* add selected surrogate bulk stage changes ([540e6ec](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/540e6ec005c0fac827d79e287521a98d9c509c45))


### Bug Fixes

* align pipeline stage action rail ([2c24a19](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2c24a192d62429d48022865c8dc1c455da2372ac))
* remove model imports from surrogate router ([29c8a19](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/29c8a19c5f7ca03c8eff4e593146ea689d7b4f55))

## [0.91.8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.7...surrogacy-crm-platform-v0.91.8) (2026-04-07)


### Bug Fixes

* align surrogate bmi with canonical heights ([9418493](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/94184933682cb01c84629d991428682c4e6ca981))
* canonicalize surrogate height storage ([b33d4ff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b33d4ffaf6efee6488ae356226b26991be506085))
* pin vite to patched version ([d0bf54e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d0bf54e40cd68c08177a919f733d16a8fa574857))
* use feet and inches for surrogate height edits ([93405ac](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/93405ac7d7a1d01c440a5ea0d68326cf9b0b5cb4))

## [0.91.7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.6...surrogacy-crm-platform-v0.91.7) (2026-04-01)


### Bug Fixes

* align local auth hosts and update surrogate table ([9dc7407](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9dc740795c3d3ced1afec40fe9e783f0ec711edd))
* align report stage colors with pipelines ([74b02a1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/74b02a1a4745df70399df203a6c443b95a6ee8e5))
* auto-remap pipeline reset drafts ([7720f3f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7720f3fe993270085a0c388ff64d79251c7655ce))
* debounce pipeline preview updates ([f3da4f4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f3da4f47a28498395c24caba6959379a913d8039))
* improve icon-button accessibility ([4ab70fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4ab70fdc0d6a5562bd1a24e09f5decdf4b5561b0))
* patch pygments audit dependency ([e1cc43b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e1cc43baf7c58a959ee94c87434a0ccf92b68ead))
* rate limit integration oauth routes ([85c995d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/85c995d1680bce9ba0c7278c6d8d327980604edb))
* refresh match source activity queries ([6fa627b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6fa627be0e8de92d0925ee76b4371f2923fc2285))
* self-approve intended parent stage regressions ([d48ec99](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d48ec993d52a323564135fe35e834f3f185df399))
* self-approve surrogate stage regressions ([b87d733](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b87d733e686fe3d8d11a1957eb10394e2669c2d6))
* sync match activity aggregation ([e0d994d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e0d994dbf306ed279562a0492244e4ab727a0537))
* sync pipeline remaps across workflows and labels ([63248f2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/63248f22c666aef16c8449838effed545b6cfff0))
* update regression approval messaging for admins ([e2a9e74](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e2a9e74c6dc0666664886975639b746da4ea717a))

## [0.91.6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.5...surrogacy-crm-platform-v0.91.6) (2026-03-30)


### Bug Fixes

* expose journey timing in meta form mappings ([8981bb1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8981bb1564f6b313ec26dfdec58680c9cdc268aa))


### Maintenance

* format pipeline backend files ([bf117da](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf117da05958fe2475bab7593013e09196ccebb1))

## [0.91.5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.4...surrogacy-crm-platform-v0.91.5) (2026-03-30)


### Features

* add dynamic surrogate checklist backend ([2231614](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2231614672882fb16f8fbb5efb2fb19f9c8399ac))
* render dynamic surrogate checklist data ([b49542a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b49542a60b1b108aec1be7a5484af42b8018f117))


### Bug Fixes

* normalize integrations dropdown labels ([028e854](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/028e854d3e65f9169288b6d58f5b1ca57695ba8e))
* preserve canonical journey timing builder options ([a07674b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a07674ba31a2caecaa27a922c525ea4dbfc78a29))
* remove redundant meta crm tracked event input ([22e47ce](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/22e47ce235896ee807496b690e80fe280a5da430))
* restore checklist editing in surrogate detail ([fa6ed55](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fa6ed5506a6caa0d69d139827388a5b05304c516))
* stabilize and widen integrations settings ([8236a4e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8236a4eb86b28056e38edc93b433b6c024879397))
* upgrade cryptography security patch ([e66a4cd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e66a4cdc2c0ff3cc908e66cb56ee0b8df3e59099))

## [0.91.4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.3...surrogacy-crm-platform-v0.91.4) (2026-03-27)


### Bug Fixes

* align outbound stage mappings with pipeline stages ([6d7253b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d7253b577e6d3a4b57fa3e6b6077c1bfb21004e))
* harden legacy pipeline hydration ([57272e9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/57272e9ead19bcbe49b655cb69f60af03b9e2dc3))
* pin vulnerable web transitive deps ([e8f4a72](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e8f4a725f80a3516ab491087bcbcfcd10c4a3101))
* protect system pipeline stages ([381e7b0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/381e7b0c8777d00291a4b5497400b86cc77d6c44))
* resolve match queue labels from pipeline semantics ([65ee471](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/65ee4719cfdd56ce336e19375f03029cbe339beb))
* roll surrogate last modified forward on activity ([8d112c3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8d112c30abe24a18db546d3cde81128e06009f8f))
* sync integration mappings with pipeline stages ([1882dbc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1882dbcc286da30341d560f5fa6a709b9fb83b89))


### Maintenance

* bump vulnerable api dependencies ([e747cf7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e747cf7ab3ab90384b71fa4774139c89114454fe))

## [0.91.3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.2...surrogacy-crm-platform-v0.91.3) (2026-03-22)


### Bug Fixes

* reset release metadata to 0.91.2 ([7e91bb8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7e91bb844b603b46ae66604d2dce63ec4d0529d3))
* restore release please labeling ([ec464ab](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ec464ab59da7114e717c3dea18debd31796ebdd7))


### Maintenance

* **main:** release surrogacy-crm-platform 0.92.0 ([3aa6610](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3aa661093aaf323f36c8dce83c78831fd431833b))
* **main:** release surrogacy-crm-platform 0.92.0 ([13eea2c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/13eea2c790c4d4b35d7918e75932ca25e2b8d70a))

## [0.91.2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.1...surrogacy-crm-platform-v0.91.2) (2026-03-21)


### Bug Fixes

* exclude terminal cases from stuck filters ([a1d3669](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a1d3669e2b14d753c47a2ae66d4f17417f9c9410))
* improve lead warning tooltip contrast ([0f196a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0f196a4086d093ea05573104dc71f1da9d3b16d8))
* skip release please labeling ([fb8aebc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fb8aebc15fb08d3f7bd6eb3a2df54d2223d91540))
* stabilize date range filter width ([5a5b925](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5a5b92504d0e8ccd59f1c55f64858f53ca824af0))

## [0.91.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.91.0...surrogacy-crm-platform-v0.91.1) (2026-03-21)


### Bug Fixes

* move partner details above marital status ([2809fed](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2809fed6c76b8a299b60cc38f6fcb06063a2c3ae))
* regenerate surrogate contracts ([97dd532](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/97dd5328efba90ec91477400afd5250164d1b0db))
* surface surrogate intake warnings for state fields ([6fe095d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6fe095da9568fdfce52261a0ff9d88092a6ceb08))

## [0.91.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.46...surrogacy-crm-platform-v0.91.0) (2026-03-21)


### ⚠ BREAKING CHANGES

* restore legacy stage-definition exports required by generated stage maps and enforce non-null intended parent stage assignments in ORM metadata to match migrated schema.

### Features

* add entity-aware pipeline settings and campaign filters ([de01a47](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/de01a4759935966611e5e4271cb260b2821655f4))
* add form table field support ([bf34eb9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf34eb9016b68b306ed6890eebd79f6f0ad0ac7c))
* add match-scoped task controls on match detail ([4d9af33](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4d9af330ef1812c4b991ebd19585102740260c0a))
* expand intended parent detail schema ([496c867](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/496c8670e2ea45d9b42556f9a7303e2be2ce3d59))
* platformize intended parent pipelines backend ([7bf5dc0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7bf5dc0d4956efa48ebac492ee2e9edad9a29643))
* redesign intended parent detail tab ([1b11ca6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1b11ca62cb461ac28847acf1151373f5d2dd363c))
* refresh shared form builder workspace ([24a1e94](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/24a1e9478150b69a8bba0e7373b0934c64b030cd))
* refresh shared form builder workspace ([9941688](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/99416885835081080af459501945e57962e682cf))
* restore CI stage contracts ([6031054](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6031054835dd88f0406feaa5688039346bf30525))
* support match-scoped task creation in task api ([9b41587](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9b4158786f869ec9e66c7835f7638df990f24a74))
* wire intended parent stages into web surfaces ([e648089](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e64808902bd8176dd81eb334ca045136bf1b53f5))


### Bug Fixes

* align activity timeline rows ([10287d6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/10287d63e79b123869793938df8a181f96deef64))
* align attention stuck filter scope ([53060e0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/53060e045a66f32c5da612ef5235ba3a9f946eef))
* align pipeline settings controls ([a9b5320](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a9b5320c3a04202bf252bb7cc4d02073d68a5cfa))
* clean frontend test warnings ([9ce0d3f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9ce0d3f4fd2e1b4b0a1b9d0357545465c69cb12a))
* densify field library sheet ([0ada929](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0ada9299b767dbfc3f0eb1cb747971760148f832))
* densify form builder field palette ([9023d7b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9023d7b5c6e9b6151a9d2595f9008292edb7013e))
* humanize automation form settings dropdowns ([623718e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/623718e704ac48b127d0a4a75ed373044c06fe3f))
* humanize form builder inspector dropdowns ([cf9bf29](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cf9bf29879284d28b18ab664538869859441e319))
* keep surrogate activity details collapsed by default ([6cf1bfc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6cf1bfc25b052097ae2cbada3d60aeee443ed106))
* rename stuck attention filter label ([890c77a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/890c77a98b90d9188c3ba37b9e8e0d4f97959810))
* replace lead review card with inline warnings ([1c2f395](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1c2f3952ed6819797cbaef5777849c5ee67059cb))
* restore backend validation compatibility ([3f5f6f1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3f5f6f15564dbd1a4f1695d7b146928591b8eeb9))
* simplify form builder workspace controls ([cb0cb41](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cb0cb410a45c0de93d506e65d6199cab3989dc90))
* tighten form builder table fields ([bda76ec](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bda76ec42d4aef36dced84cccf26ddee2048613d))
* widen intended parent update status types ([b621453](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b6214539ef15ad6430ca0df7bd6967ac6de66d1d))


### Maintenance

* format analytics and workflow services ([5b9266b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5b9266b91199dc82819c993aa92370d72678c746))
* format backend helpers and tests ([050a63d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/050a63deeb2869f0269f4bca37798f0b5a19e782))
* format pipeline and journey services ([d4370c9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d4370c9b3bd1885afde7695f6f4579fcfe9bb913))

## [0.90.46](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.45...surrogacy-crm-platform-v0.90.46) (2026-03-21)


### Features

* add dynamic pipeline analytics reporting ([7644f54](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7644f54b599992cc4d6ff619d8ba33f31627f33c))
* add pipeline semantics backend platform ([51bfd2f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/51bfd2f35293a1af9986735c8b21d0a9e52e0beb))
* add preset field previews to form builders ([5ad735b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5ad735bb0ea7a28158a6d57ccee4a1ad4773ea6c))
* build draft-based pipeline settings editor ([71ee007](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/71ee007bbae44f565deb6f937de2933fc1610a09))
* enrich surrogate history timeline ([53fbbf1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/53fbbf18cae748ae2e708766efe74725acf22006))
* expand surrogate list and history api ([d368512](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d3685121b10b2ae71d515fd18e845db556ed0402))
* simplify surrogate list filters ([090b10c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/090b10cd58412af89d465f3f77cfb2e7c26b44ed))


### Bug Fixes

* correct form list saved timestamps ([2b2accd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2b2accd46212d68e06b8e744d74fe0a30388d207))
* derive campaign presets from pipeline semantics ([f22690f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f22690f06ab3da27255e6405435b3dc122959c98))
* derive lead intake review warnings from source payloads ([520d0d6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/520d0d60764ac9731e8f4eb91fa87ac6535266a3))
* drive surrogate ui behavior from stage semantics ([e9381ef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e9381ef5732236f8a04f8ffffe869bfff55b2c4a))
* expose lead intake review warnings in surrogate detail ([7077cf1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7077cf155c8e2dc274561aa960c16b973c39a532))
* flag bounced emails in surrogate intake warnings ([84c6418](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/84c6418d19ffc2ecfd5fa9fd50a8cecb22f83dd3))
* generate surrogate contract dependencies ([8652257](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8652257e69c0279818aed35e016d23d8d5eb89db))
* harden web previews and editor accessibility ([4f99ca7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4f99ca7167b3fad358121474cd7ad8bfb3cb1c01))
* move surrogate warning queries into service layer ([0956f3d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0956f3de5a06f00096a4f39989b795652a0e7f9a))
* normalize dropdown labels across the app ([b59a5f6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b59a5f625058cd7e46b9b112443fa9f2eb56bf2d))
* normalize public form option typography ([f188a6b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f188a6b0c839d6f2cc74c9bce5e2a9e43a180ccc))
* normalize surrogate search query params ([0502232](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/050223239820e4f7f809b90ba887c7dad6788a0b))
* patch frontend audit vulnerabilities ([12dd245](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/12dd2455b3055c621b5c0948d340775ea2832fae))
* preserve custom date range on first apply ([615c62d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/615c62d34c37cc66a1cff1fc97afc3d9fbd7faee))
* preserve pending profile edits in settings ([512b8fe](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/512b8fe592423c136b21b30289d2cc652535475e))
* refresh generated surrogate contracts ([215b520](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/215b5204388bbaf6475c2e14de1071fd3ac8a42f))
* remap pipeline changes across campaigns and workflows ([0f6f733](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0f6f733af7f41b676c0abf2c75b6001ff99d8904))
* render journey exports from api html ([a3b2719](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a3b2719ee608f675c61e55b3843b71293a342a06))
* render lead intake review card on surrogate overview ([8fad5e0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8fad5e0c8d3aa6a3117c71f456131b273aab8f40))
* resolve automation stages from pipeline semantics ([c2a9b9c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c2a9b9c590d0e56b311f4d7a139ab67bee894f2a))
* return null for empty surrogate form state ([fbbd1ab](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fbbd1ab5bc779d99603f68eb3d5fccb458edb332))
* simplify form template publish flow ([36f11fb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/36f11fb42cb74d8f76eb64d36b95cc8a357512d1))
* soften intelligent suggestions filter styling ([16e0e02](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/16e0e02b42a48ec9da66a370e6c1f523ecdee7ae))
* streamline surrogate filters and lead warnings ([f6b0848](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f6b0848ff9eba6f74eade1294a3a160a868484e8))
* sync settings surfaces with pipeline semantics ([944036f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/944036f9f84dd61ec51522ff82957c72a4ca9e0b))
* wire backend workflows to pipeline semantics ([6db5dc9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6db5dc98496a54bc60d7397ebeb9a5318c5eb165))


### Maintenance

* bump vulnerable api dependencies ([4927b3f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4927b3faf4524cb6394761e9f8f28fd7e0f1299e))
* ignore local gstack workspace files ([30bfe60](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/30bfe60cac5e089ab0863694504892131e09e61c))

## [0.90.45](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.44...surrogacy-crm-platform-v0.90.45) (2026-03-16)


### Bug Fixes

* restore root redirect to dashboard ([43fa762](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/43fa7626678c97d0b3148b6489b897084e165406))

## [0.90.44](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.43...surrogacy-crm-platform-v0.90.44) (2026-03-16)


### Bug Fixes

* redirect app MFA flows to dashboard ([4f0d9c6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4f0d9c65021b5c7def34afdc9f025d60cd4ca096))

## [0.90.43](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.42...surrogacy-crm-platform-v0.90.43) (2026-03-16)


### Bug Fixes

* align README version with current release ([4d1e6b0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4d1e6b040a211653f539fcb583c011fe6c0da46b))

## [0.90.42](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.41...surrogacy-crm-platform-v0.90.42) (2026-03-16)


### Bug Fixes

* document release tag flow and branch rule ([a8c22b3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a8c22b3c59cf3d3e39868c0640835a0fef699656))

## [0.90.41](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.40...surrogacy-crm-platform-v0.90.41) (2026-03-16)


### Bug Fixes

* unblock web startup probe and hard-fail routing ([566dff6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/566dff6d2844d4b3814e189fe285793c5289fd2c))
* unblock web startup probe and hard-fail routing ([421cc0c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/421cc0c1532fd15307539dbb527fbd8dc78180e3))

## [0.90.40](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.39...surrogacy-crm-platform-v0.90.40) (2026-03-16)


### Bug Fixes

* harden backend pipeline stage semantics ([5ebf895](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5ebf895befa79fc3516403e1810a32ca72e7f2f7))
* return 404 for missing tracking links ([846cdd6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/846cdd61137a1d14da0475546f943edd0d1849ff))
* use stage keys in pipeline-driven ui ([3cdbf23](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3cdbf23b549a518da6d5de404b8c7c575dc15f20))

## [0.90.39](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.38...surrogacy-crm-platform-v0.90.39) (2026-03-16)


### Bug Fixes

* grant api run overrides for scan jobs ([76c11fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/76c11fdd0b0b69067a2b231bcc41703e97b4aa69))
* let api dispatch attachment scan job ([c796fa5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c796fa571a33fb1d852ee0f4d33b31361ce067a6))

## [0.90.38](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.37...surrogacy-crm-platform-v0.90.38) (2026-03-16)


### Bug Fixes

* always include medical info in case exports ([6b70e75](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6b70e754cce05f75270193221f8c11d1a1d09108))
* dispatch dedicated scan jobs directly from API flows ([5bc7fd5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5bc7fd5833d10bdde6436f7704ad597209e7c62e))
* exclude remote scan jobs from worker claims ([b09b3b7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b09b3b72f6f6ba0f2f9464061d6551cbf2efaa34))
* improve surrogate notes tab layout and rendering ([97dbcbf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/97dbcbfb6fabee2aa7c4a906cf2ee46ab9c97a96))


### Maintenance

* force release-please onto node 24 ([e714a64](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e714a6494c724033ae6de6912ad86641eb074bf7))
* move ci and web docker to node 24 ([cb627be](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cb627bec41958e83ae87790834a11fc26fa88beb))
* set node 24 override at workflow scope ([e3e7d8f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e3e7d8f5a1fde4fe37ce5ff4d3a1395d7da78901))

## [0.90.37](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.36...surrogacy-crm-platform-v0.90.37) (2026-03-15)


### Features

* add attachment scan job dispatch ([5aa4af6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5aa4af6ae1c3d97fdd7fdfec649108fc649a45ae))
* add readable booking link slugs ([a783c4a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a783c4a28cb7fba3c889565e4e1cde06f9d8f153))
* add readable shared intake slugs ([f0e7318](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f0e73187b0f33c71faf7a6686c8b5fcc745e6a42))
* form builder improvements, combined medical/insurance card, and IP expanded fields ([10ea721](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/10ea721aa51c51f5fca2093c49331504f651c4f4))
* form builder improvements, combined medical/insurance card, and IP expanded fields ([bb301b4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bb301b44e3ba0813c6a56d6a485bb231e6f54061))
* improve calendar month overflow handling ([26009e5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/26009e5004bd3ed554093c6792bca96841a4368f))
* refine surrogate and intended parent info flows ([dfd9713](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dfd9713de1caec1b65e26bd929950c5f3b3f0aff))
* share public form field rendering ([4c0e920](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4c0e92042e182e46a43d23a7751d0361f0063f32))


### Bug Fixes

* address surrogate and intended parent review feedback ([84a34ae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/84a34ae903deb2d50e165d1f7d4e66e64294cd9a))
* bump pyjwt and pypdf for audit guard ([c4f2f68](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c4f2f689f423b43a256eea69abc8ec3e5a7d1152))
* pin flatted for pnpm audit ([bf8ef52](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf8ef5232245a3995e1c2119f298c80ba5641aa1))
* tighten public form date and height inputs ([ce97b47](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ce97b4739c0247e70ad51c61826c09940cc7013f))


### Maintenance

* include pre-existing uncommitted backend changes ([7a76f25](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7a76f254501baed00e8b97e573dc2ab4a5527663))

## [0.90.36](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.35...surrogacy-crm-platform-v0.90.36) (2026-03-12)


### Bug Fixes

* normalize intake values and repair orphaned matches ([ab0e7b6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ab0e7b6e2c3ae1e9af755b3148dc94d095317288))
* normalize intake values and repair orphaned matches ([686af45](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/686af45297d7fbd13dee40c73d3c45beb775849a))
* remove pnpm action from ci ([c8187f9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c8187f978cf3e638feee3e72b6e2039c5f1ed2c1))
* remove pnpm action from ci ([dd50b9c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dd50b9c8243413d1a76d0efed8783d3e4c7f210b))
* remove pnpm action from ci ([fb7d182](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fb7d182ca4c83330627ca1d12c0d45c55ebac59c))
* remove pnpm cache from ci ([4380b0f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4380b0f580802d58a6235d07b78815fa03276b71))

## [0.90.35](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.34...surrogacy-crm-platform-v0.90.35) (2026-03-11)


### Bug Fixes

* align surrogate detail navigation and priority ui ([a9dfdf7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a9dfdf79743c5329aee7574d144c947b12fe2c51))
* guard surrogate priority updates ([5dc1da7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5dc1da79c71e30104aa3082cc6bde3d9463df47d))

## [0.90.34](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.33...surrogacy-crm-platform-v0.90.34) (2026-03-11)


### Features

* add mobile summaries to team performance ([0252e80](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0252e805805d5d74c69e9f5ac1215466b5ed92db))
* allow click-to-add fields in form builders ([63ca936](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/63ca9363b8920b8e2b11f0660e24d1ec96fa012c))


### Bug Fixes

* add robots route for app domain ([f4c1211](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f4c1211989e7682151da732c28d438e3ae2cf8d6))
* bypass org lookup for www host ([adc7491](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/adc74913b4f5446f44bcdbea3edf2ca1468eead3))
* defer ai assistant panels until needed ([242a018](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/242a01825ca6c9b9e7c5edb195032a218e85ea06))
* harden interactive controls for accessibility ([102df3c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/102df3cecb2c06be9c0954e877a20cb9807e378f))
* keep public forms readable in dark mode ([da3457f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/da3457f313f3e70292be535472174207232bf643))
* make form builders responsive ([35f209d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/35f209d65629d97ab6fbb99fce8bd77e39be7b34))
* stabilize websocket redis pubsub ([c6d8413](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c6d8413338ecc0cfd44afc9eb767e2d0e83168e8))

## [0.90.33](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.32...surrogacy-crm-platform-v0.90.33) (2026-03-10)


### Bug Fixes

* harden proxy-aware rate limiting ([9d58766](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9d58766f505241d00e74bd3d16668bddb54ead94))

## [0.90.32](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.31...surrogacy-crm-platform-v0.90.32) (2026-03-10)


### Bug Fixes

* make public domain resolver rate limit configurable ([61fc979](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/61fc9792b2fcfcfa010d22d28d986b431e2670c2))

## [0.90.31](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.30...surrogacy-crm-platform-v0.90.31) (2026-03-10)


### Bug Fixes

* trigger release ([a46e141](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a46e141de46d74530e2ddd935c962f23017733d3))

## [0.90.30](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.29...surrogacy-crm-platform-v0.90.30) (2026-03-09)


### Bug Fixes

* clarify ops duo reset messaging ([eab274b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/eab274bc0cf431730d82f12d15ecc5e06bad0cef))
* reset duo enrollment during platform mfa reset ([253d3c5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/253d3c598c204b641fb2c7629c83056c207d803d))

## [0.90.29](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.28...surrogacy-crm-platform-v0.90.29) (2026-03-09)


### Bug Fixes

* harden surrogate status side effects ([896ebf0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/896ebf0c29932b81e1b539804dc86fa074b65e88))
* persist claimed jobs before worker handoff ([af5373f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/af5373f15f965a23e0ff92b9c02882cdb6689e62))
* remove authenticator setup from mfa ui ([ad96424](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ad964248408b2af455fc88b19d34f7fd0ec96bef))

## [0.90.28](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.27...surrogacy-crm-platform-v0.90.28) (2026-03-09)


### Features

* Enable Duo MFA setup for users who are not yet enrolled. ([8516f36](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8516f3626644ac9540e76c718dd805bdd9e720d7))

## [0.90.27](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.26...surrogacy-crm-platform-v0.90.27) (2026-03-09)


### Bug Fixes

* prevent Duo dead end after MFA reset ([83fc353](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/83fc353a1c13066d01315e7894c68811d133cb88))

## [0.90.26](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.25...surrogacy-crm-platform-v0.90.26) (2026-03-08)


### Bug Fixes

* harden meta lead reconversion ([a2685df](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a2685df90d891c21bc940c931948872bd2734b26))
* isolate meta lead conversion failure recovery ([0c548d0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0c548d0f85a368bf8a2fa1d5bcde31c9bc1e65ef))
* start outbound crm reporting at pre-qualified ([18889bc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/18889bcb82fb07ebb6947916333099944ff1940d))

## [0.90.25](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.24...surrogacy-crm-platform-v0.90.25) (2026-03-08)


### Bug Fixes

* expose zapier funnel matching fields ([83c790a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/83c790a606a7d6c63fdf8e5c3ce3689549733ace))
* surface meta form conversion blockers ([97d9a1d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/97d9a1d9d90e061535d95b60ee1f75751d060333))

## [0.90.24](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.23...surrogacy-crm-platform-v0.90.24) (2026-03-08)


### Features

* add meta crm dataset outbound integration ([c635140](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c635140322f9078950582f5f6c6ba65d5908fe93))

## [0.90.23](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.22...surrogacy-crm-platform-v0.90.23) (2026-03-08)


### Features

* add assignee filter to surrogates ([fcc1786](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fcc1786239cde9a7755a4fb47305e3b4c0ab45e0))
* add on-hold stage UI and reporting ([29b3583](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/29b35839333e7fdac4370271bfe34dc0a278cf8e))
* add surrogate on-hold stage workflow ([fa33edc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fa33edccbaae06e5efc35e984d03f56cced42d9f))
* add Zapier monitoring controls to integrations ([12132f9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/12132f9eacc2e5970bdaf9484467e995dba5a092))
* add Zapier outbound delivery monitoring ([ccdb92f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ccdb92fe1840aa0de5da95427bd70e5b2527c50c))
* support owner filters in surrogate mass edit ([d501d7e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d501d7e608f192a96508da5597f6b426466a1cfe))
* Update pypdf dependency to version 6.7.5. ([6b95b01](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6b95b01f7b750fcb6276e1bba19c0a071d70615b))


### Bug Fixes

* improve icon-only control accessibility ([f55c8b7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f55c8b7b2122bc8903a238924677adbfa02371c9))
* rate limit meta oauth routes ([d6edb5c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d6edb5cc95a37d836108e85b85d783ecd3d82091))
* restore backend verification paths ([24db38d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/24db38db452a454738997104e13ec96349682936))
* restrict surrogate owner filters by role ([5ebf867](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5ebf867b119deb6eb950ee98cae23d777a00fb25))
* sanitize uploaded csv files ([d037307](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d037307c81d41d238801241e0d27850addf1ce8b))
* stabilize automation menu tests ([c308705](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c30870565985086c7e864a727e3a4fa4aa955b7b))
* use match stats on matches page ([c696ff9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c696ff9b703cdaf4f3b24d451b9f932a1d32649e))


### Maintenance

* clean backend test lint imports ([4a252ee](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4a252eefc8064d99d1eeebc7ce00d4d19ec2c0e2))

## [0.90.22](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.21...surrogacy-crm-platform-v0.90.22) (2026-03-03)


### Bug Fixes

* allow managed personal templates to send test emails ([8a3f718](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8a3f7180f76214ef06743c8f2775667ed49e72f3))
* dedupe zoom webhooks without rolling back session ([2c33fb8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2c33fb84181ed53351a15774c22bee37146a73e6))
* exclude recently active leads from unreached attention ([7d9909f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7d9909f0780ce700da43b52f16f56dc87374de37))

## [0.90.21](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.20...surrogacy-crm-platform-v0.90.21) (2026-03-03)


### Bug Fixes

* allow cross-origin public form logo embedding ([df35fb5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/df35fb50239b3ef533b77a4dbc9b618ccdbe51c4))

## [0.90.20](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.19...surrogacy-crm-platform-v0.90.20) (2026-03-03)


### Features

* add context-aware created_at date range filtering ([98e1573](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/98e1573dc8d58a7cacde8519e5f01c927dc0d8a4))
* add created_at date availability endpoints for filters ([d065073](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d065073f5a521519de664ea23d0e5b5e67d74e70))


### Bug Fixes

* polish intelligent suggestion rules settings copy and labels ([706bacd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/706bacd75337e331f3a9b1aa2174488bc52b0008))
* use Annotated for surrogate created-dates query params ([031ea66](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/031ea661c5e6f750c0947736fa48a4d5e3f1f84a))

## [0.90.19](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.18...surrogacy-crm-platform-v0.90.19) (2026-03-03)


### Features

* add configurable intelligent suggestion workflow rules ([fe9996e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fe9996eae4fb574db0c2f8f016ae7dc2002607a0))
* add intelligent suggestion admin and notification settings ([13c89b5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/13c89b56d40f64102e09e96c397a00253db4e753))
* add intelligent suggestion backend rules and scheduling ([49168f8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/49168f883fbc4301d57a8b9c228f67e060833c12))
* add URL-driven dynamic surrogate filters ([aae5207](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aae5207d56dba8e8d6ef07a1fb602d1a95e21bb3))
* add workflow-style intelligent suggestion rule management UI ([4a281ff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4a281ff6bf469d555981371fd5f06c9a29c54c33))


### Bug Fixes

* **api:** align stats and trend date windows with timezone ([ec18ce6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ec18ce68f10ba7a8476fd79a4227cf527cb2ebf6))
* include date-only to_date in surrogate trend ([62cbe15](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/62cbe15913b4d119a335a6ef5a790d01b4dd8037))
* make google tasks sync scope-aware ([a1064ab](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a1064ab06987246cfbabaa0b082b19ce26bcb925))
* merge alembic heads for intelligent suggestions ([48c8293](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/48c82939bc8378180e7ad580a5a11121c7e0b14c))
* requeue missing attachment scan jobs on download ([185068b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/185068b8b709584fdb00d076dd68c6fe30539ddf))
* **web:** apply dashboard filters to surrogates trend ([46ac27f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/46ac27f503008c998905f595732c59b651b892f9))
* **web:** improve dashboard control labeling and filter history ([aaf3824](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aaf382463487074de24107b5b51c74d59ea6490b))
* **web:** invalidate keyed stats queries on socket updates ([eb931aa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/eb931aa21ce0ba493f07a1e36383dc6926f88993))
* **web:** stabilize offline fetch interception ([f69dc0f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f69dc0fee73ab554308df28f0bfd186cf44076c7))

## [0.90.18](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.17...surrogacy-crm-platform-v0.90.18) (2026-03-02)


### Bug Fixes

* **web:** associate labels with controls across task and public form UIs ([54d2ba4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/54d2ba45611cef6bf61ba843bae8ee28a3fb2d58))
* **web:** reduce react-doctor warning hotspots ([0816699](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/081669989487935dde5edf681ed5d4f45a61193c))

## [0.90.17](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.16...surrogacy-crm-platform-v0.90.17) (2026-03-02)


### Features

* **history:** surface assignment user names in surrogate activity ([006e78c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/006e78c94cdafbcdfa079eb1aa20ce57dc3116b6))


### Bug Fixes

* harden fallback audit and isolated alert FK handling ([c7208a8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c7208a88531523c9877e19bebf1ca7bf780e08ed))
* **migrations:** bind JSON payloads with typed params in stage cutover ([5d083e5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5d083e581d2718960f0687e8921715702791cfb0))
* suppress repeated workflow metric 404 requests per session ([4e31e14](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4e31e145ddc2aeb876ce4a6b513678fa3c49ab5c))
* **web:** add id/name attributes across form controls ([0ccc47b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0ccc47bad60875adcbea4f247fba52312c98c0fb))

## [0.90.16](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.15...surrogacy-crm-platform-v0.90.16) (2026-03-02)


### Maintenance

* enforce backend coverage and diff-cover ci gates ([756e20a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/756e20ab1f4dd200f6a0d70e30cbea2dc161a28a))
* relax global coverage floor and keep diff-cover gating ([88e2978](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/88e29782d738297da3b0c853e3356ab27088227f))

## [0.90.15](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.14...surrogacy-crm-platform-v0.90.15) (2026-03-01)


### Features

* add bulk complete selection in tasks list ([07d63c0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/07d63c0f06e6c13a8ff175dde437643b0a5a7b21))
* add workflow path metrics instrumentation ([b11bf8b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b11bf8ba2734026f415c86d00ed87b2fc6c2ebc8))
* cut over forms APIs to shared intake and identity resume ([df60513](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/df60513a42267cec67f615676d5f7dd7da3012da))
* migrate web intake and send flows to shared links ([6554946](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6554946cd01e875fa8bd1f87ec755281d711d4db))


### Bug Fixes

* add csv download confirmation safeguards ([25004ff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/25004ff46030b38f518d546ba5cd042eb0ace536))
* apply owner filter from surrogates URL params ([91ffd83](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/91ffd83db280d901e5df9e350f657d255dac1b34))
* bump pypdf to 6.7.4 for audit guard ([c09f6b8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c09f6b8fc88b3127ceba4d0909e7076b044b52e6))
* defer form fingerprinting until debounce ([e7376c2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e7376c2c2e7cbe5a3fe17726630ba24765806ea4))
* harden auth and zoom webhook security ([309e3f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/309e3f5327a2ffec2775cd5c53296e434e707458))
* improve upload and surrogate accessibility ([ddc3b75](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ddc3b75af927d62aa80b68d26d48ae66edd7aa8f))
* keep journey tab available with pre-match empty state ([24ab542](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/24ab542e6eb2429fdba8da79968c3e364cf1b185))
* optimize surrogate and unified search queries ([374af3a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/374af3aeb87464d2752571ff1a6fa94dfaf5a9a8))

## [0.90.14](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.13...surrogacy-crm-platform-v0.90.14) (2026-02-27)


### Features

* add configurable profile header and custom details export ([15e0385](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/15e03850dc1b3c4f569c74b1142d4c7d368a8f33))
* add configurable Zapier conversion buckets and dedupe ([1c59860](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1c598604079cb037e2d8850686ae9ec44c915576))
* add editable profile header and per-section custom Q&A ([d607fee](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d607feedfea5ba37860d2fe303bc8da85581bea8))
* add workflow action and seeded Zapier conversion template ([b17808a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b17808a22f494fb77126f7f736c9af82013b51d1))
* add Zapier mapping health badges and OPS sample workflow ([7a45a14](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7a45a14427ba7f5825441692a6ff880f57a90a9e))
* align web stage and analytics contracts with pre-qualified keys ([a773016](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a7730166e3473ee25aaf2376a9bc37d053018dde))
* cut over pipeline stages to immutable stage keys ([f320d9e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f320d9e4a0c375c02952853d6aa73f91cb5648fe))


### Bug Fixes

* guard baseline postgres extensions by dialect ([5455d91](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5455d9104f51acb4162cea3448660d0763955f79))

## [0.90.13](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.12...surrogacy-crm-platform-v0.90.13) (2026-02-27)


### Bug Fixes

* harden attachment uploads for GCS S3 compatibility ([9cafca7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9cafca7650bba604ab4ca1dfa44edd4d1d27d893))

## [0.90.12](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.11...surrogacy-crm-platform-v0.90.12) (2026-02-27)


### Bug Fixes

* use activity-log timestamp for surrogate last modified ([9addd89](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9addd89be3d8f16d4ce04ae7c2412a2d41eebaf1))

## [0.90.11](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.10...surrogacy-crm-platform-v0.90.11) (2026-02-27)


### Features

* add floating horizontal scrollbar UX for surrogates table ([3c8be1d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3c8be1d9c0e74ae049735a61e0b09bf7ef68763f))
* add surrogate mass archive apply endpoint and date filter parity ([371eadf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/371eadf0e28defb9eb4663bfb04ff6e9237b7823))
* extend mass edit modal with archive action and date overrides ([c41bc25](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c41bc25aadab9677bde2c12c32fb0a2bd41fb14b))


### Bug Fixes

* bump pypdf to 6.7.3 for audit guard ([14fcbb4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/14fcbb4dfd3ce73d8c3d9aaa1e6f0c3e04281d83))
* patch rollup and minimatch audit vulnerabilities ([8156f57](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8156f57a9aa16c7736a3fe81d12081ca439c5dcd))

## [0.90.10](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.9...surrogacy-crm-platform-v0.90.10) (2026-02-25)


### Bug Fixes

* add s3 signature fallback for gcs clamav uploads ([034e42d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/034e42d80644ec869b56fabf5d86237e8a474157))

## [0.90.9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.8...surrogacy-crm-platform-v0.90.9) (2026-02-25)


### Bug Fixes

* support gcs-compatible s3 signing for clamav uploads ([b1fdffd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b1fdffd5e1183c8b073f686ee92211350c9a53be))

## [0.90.8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.7...surrogacy-crm-platform-v0.90.8) (2026-02-25)


### Bug Fixes

* avoid streaming signature mismatch in clamav archive upload ([716883b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/716883bd9b6524ca7ac6a7122d99552e434d0e61))
* use display_name in queue member responses ([ff86ded](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ff86ded8dcaa0eec7fab0549e6885b4d6dbc7759))

## [0.90.7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.6...surrogacy-crm-platform-v0.90.7) (2026-02-25)


### Features

* default ai assistant to fresh chat sessions ([b4a30e2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b4a30e268157bde721433960c5fbb54cca1aa9db))


### Bug Fixes

* enforce global-only mode in ai assistant ([a61765f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a61765f478a6652ac67f6b790ea803f4e53fc97f))

## [0.90.6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.5...surrogacy-crm-platform-v0.90.6) (2026-02-25)


### Bug Fixes

* harden clamav signature update upload path ([5bbc1cc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5bbc1cc3249fb0dc9d4616432d6b264292794175))
* improve surrogate history details and rolling 24h lead stats ([7fa1b86](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7fa1b86c3786f23c21848f678fa14d357ef2e5cc))

## [0.90.5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.4...surrogacy-crm-platform-v0.90.5) (2026-02-25)


### Features

* add important in-app notification settings and routing ([02e83a5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/02e83a58b5ce81205eb058dde2f11563151e9c6c))
* add important notification controls and workflow types ([01a4466](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/01a4466f8932e584820acded81a6410b67c3f261))
* add self effective permissions endpoint for audit visibility ([4e260f8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4e260f86ab2cd7594038b3c419e992011cf495a6))
* add self-service URL samples in email template previews ([a0e0ac9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a0e0ac9a1b4b4e8753194a401b91535bec43b800))
* add semantic audit events for core crm write flows ([40dbd57](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/40dbd57aa5c87694ac1ade10109b3693a56cfdde))
* add unified recipient manage appointment page ([29c021f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/29c021fc66caf0d8bc11c56e6f2db2f6985edc29))
* add unified self-service manage appointment flow ([ac9e716](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ac9e716d2acd4cfcb520c9482c9843c3511e8306))
* **api:** add interview outcomes logging and intake follow access ([886272b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/886272b70e54ba62015f23811706b74e18a3a127))
* expand mock data seeding scenarios and summary output ([b1943dc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b1943dca07b227bf5590a59892cc5491713cf0e3))
* expose appointment self-service template variables ([65a1072](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/65a1072a762cf2af933fee7d8172d2287fce8b05))
* improve workflow execution entity readability ([06d5a2f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/06d5a2f71167c78e5f008a00dca7b0610ff1aab8))
* show bounced email details in surrogate activity ([5a37d45](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5a37d45559945026e4e1d218001e78a02e61f6fb))
* **web:** add interview outcome dialog and activity timeline support ([2365ee9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2365ee922736a4fe971bbf03fcf3b04f07b0e3ef))


### Bug Fixes

* add mutation fallback logging and audit enum consistency ([6b4c5ba](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6b4c5ba161ffe20c1e4aea4109b44ce527b38c7a))
* align platform alert filters with supported enums ([e7a4373](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e7a43735169177ceb92625da4410862203b3cc7a))
* align queued reminder handlers and contact reminder scheduling ([f881c1f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f881c1f63da68ca8bad58c5e0c8b40da359c5c83))
* **api:** drop match compatibility score field ([ba66b56](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ba66b564277dd42b7edbd360ab8c51f95f545fa8))
* enforce fail-closed image sanitization ([42a50e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/42a50e3a0bb992a7bcc86fdfb8facc182425417e))
* fail closed on malformed resend webhook secrets ([28c76e8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/28c76e83747556240fa3e3791cfaec59191b6727))
* gate surrogate header actions by stage progression ([37afbcb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/37afbcbc9f2a6cf1375cfb74afa1ba0f35d9d01a))
* harden notification websocket polling fallback ([7a290f8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7a290f886e77e662b0f09a19f6f786069f09f786))
* improve inline and upload accessibility behavior ([0cfd01d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0cfd01dc1aee1b0511344912c99fbde141a6a055))
* improve ops error message handling ([21b8aca](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/21b8aca529531461f5034de293ed00153e74a223))
* isolate and harden system alert persistence ([c3ac17c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c3ac17cda8a4d46c5b81b35c39e8ca2abbed1f4d))
* make dev seed idempotent with role-complete users ([031c561](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/031c56110ff97a653e35dc6e103e057eead97b40))
* make reschedule integration tests date-stable ([1926da9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1926da9b07731fb44367de861e7b0c94528642a9))
* pass db to interview modification guard ([20273d8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/20273d870f1e22da0fcaa84a12af32496b6be506))
* persist audit logs in compliance and integration flows ([8e8f5ae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8e8f5aefa2aaae37a9fd3f9ec7d4fa8fa2aaf251))
* reconcile workflow status with resend delivery failures ([4ea78d7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4ea78d74b801a5d0f8f7812cb2249ce1b2fb0826))
* remove extra surrogate last-activity query ([e6789f9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e6789f914ef87c40866f2d8ff0b5487a6eb5c075))
* stabilize search results while typing ([fe91370](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fe913709de1a876ef9b65e9655d5020491d1b855))
* switch compose attachments to drag-and-drop only ([9569ae9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9569ae94ce63f1090a903c8741f327a1a2d6fb68))
* **web:** remove match compatibility UI and client fields ([b35820b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b35820b14b376dad78f0163ac8b13923b97f5613))

## [0.90.4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.3...surrogacy-crm-platform-v0.90.4) (2026-02-23)


### Bug Fixes

* add form submission correction actions and manual relink UI ([61b9a7f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/61b9a7fce3e6c36fffda69e1279a77dbade1266e))
* add per-form submission history and approvals shortcut ([d4c6c62](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d4c6c62c83b6554b44baf14092888c69d56cb2ab))
* add submission match retry flow with duplicate-safe lead reuse ([8511d43](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8511d4364b52871a5bef356ea3db394acc3f30b1))
* improve form delivery card layout and add quick share actions ([4196144](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4196144d470c92020f0579aba59ccaf14b6f8b05))
* resolve form-scoped workflow templates by published form name ([af672d6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/af672d645f58e8bef374656816761464449d4b62))
* route form builder back navigation to forms list ([2980c58](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2980c58e1018f96e03659c5573c215d72b8dc3d3))
* seed approval-gated intake auto-match workflow template ([fd9484c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fd9484c2fd4c5566fade4dbc6cedfea9e58b910c))
* seed separate approval-gated intake workflow templates ([e216397](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e216397ad43d3bdf656d56b0ba1a363c77a0ee5a))
* seed surrogate pre-screening questionnaire ops template ([98f0d97](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/98f0d97f192bcd14035bcd427726bb56b79c777b))
* stabilize mobile public form input rendering ([55f520d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/55f520d1a3c79756a76af7ffac2369b0100f0e19))


### Maintenance

* harden terraform storage IAM handling ([e585e1a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e585e1a5340eb4f0c8e015abc08c8d177aa81a90))

## [0.90.3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.2...surrogacy-crm-platform-v0.90.3) (2026-02-23)


### Features

* open slot picker when drag-rescheduling appointments ([cf9513b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cf9513b0c50aaae4365e99f15fe461a3a77cb8e9))


### Bug Fixes

* return 503 for storage outages and refresh README ([830792b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/830792b7ac267d027fed2f8241f40d9ac6ce37d6))

## [0.90.2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.1...surrogacy-crm-platform-v0.90.2) (2026-02-23)


### Bug Fixes

* add intake routing actions to workflow builders ([bbd4559](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bbd455998007354a709995456a6c12d08e168093))
* align pre-1.0 release versioning with patch policy ([e868c59](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e868c59ca81a6510314b2e849405e9415b3f06d3))
* break org-form-email template fk cycle in metadata ([d088fd1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d088fd135ace85c025e809ed542941d8002da6e1))
* declare default surrogate application index in org model ([21697a7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/21697a7f1ba8ca6a2901f4d5ae0a0a30795716ce))
* enforce default surrogate application form guardrails ([766ff0e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/766ff0e08332ce073d988816e6e9b1fbb05dcc69))
* include owner context in google meet reschedule failures ([c5eaf41](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c5eaf4131e481fd6b3e96e7e7de30e0cedb286f9))
* prevent stale autosave during form template hydration ([9c084fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9c084fd1c601fe5b275f0f56f00ac43eede6e086))
* route intake submissions through workflow-driven matching ([6b14f8b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6b14f8b64206fe024a9f3f3f5eb829611dd56543))
* streamline application sharing with auto QR and default sends ([f60e574](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f60e574f994165d1838a1fedc84ab2bc0bec8f1e))

## [0.90.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.90.0...surrogacy-crm-platform-v0.90.1) (2026-02-23)


### Bug Fixes

* gate ticketing UI to developers and harden intake migration ([6a549ef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6a549ef7644fede4d342912d75a42e4dcb3dc2fb))

## [0.90.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.89.0...surrogacy-crm-platform-v0.90.0) (2026-02-23)


### Features

* gmail journal ticketing ([b34d7af](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b34d7afef26216f1425b421e472874a636522c0a))


### Bug Fixes

* enforce surrogate ACL on email contact routes ([8633663](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8633663b8e5d6af6831650643500ec1f7bc0b9d3))
* make mailbox sync idempotency run-scoped ([f700bb8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f700bb8f46650e03f03ddc6bf04550d23444629f))
* resolve duplicate alembic revision 20260222_1700 ([d2693c0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d2693c06a05a69aee9b23c71f282845157508d4a))


### Maintenance

* merge main and resolve db model export conflict ([d65fcb3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d65fcb3a9ce02f6e1b0c02675d8d76d93f1fa74d))

## [0.89.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.88.0...surrogacy-crm-platform-v0.89.0) (2026-02-22)


### Features

* add dual-mode intake schema and migrations ([673a926](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/673a9263cd28e2d66ebd99b8b5f985e9c09b71ff))
* add forms submissions workspace and shared intake page ([ec61dc5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ec61dc5a5a56478dcd65c29f121150152c4a23ce))
* extend forms frontend API for intake links and queues ([263a26b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/263a26bdd7a75d995ea9aac0f9370938bce6ec7a))
* implement dual-mode intake endpoints and matching services ([dd640f3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dd640f3ad9de176acd01e19eaeee2cc919fefd29))
* improve dedicated surrogate application send workflow ([bb6ed16](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bb6ed168dff0d16dc00ba0fd3ce98f9d177b1b04))


### Bug Fixes

* Update pypdf to version 6.7.1 to address a CVE and add a test to enforce the minimum security-compliant version. ([b6d41ab](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b6d41ab0c7c9d47baf7d1eb712bc4780bc88d48c))

## [0.88.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.87.0...surrogacy-crm-platform-v0.88.0) (2026-02-21)


### Features

* improve appointment rescheduling workflow and tab defaults ([952b561](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/952b56172f9548e8eba2e739a0e6b9bbb61be9ff))


### Bug Fixes

* add manual google calendar sync with integration diagnostics ([a0088be](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a0088be10da72689ad6e8d798a1854399789cbb2))
* align app and browser notification icons ([4504e41](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4504e412e0a5f6828a60245af71e746bf7c39045))
* coerce unknown task types to safe fallback ([857bba0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/857bba0b83273d04ebeab507d6df0a58fbfa2588))

## [0.87.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.86.1...surrogacy-crm-platform-v0.87.0) (2026-02-21)


### Features

* add combined surrogate export UI and print view ([5cabd3d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5cabd3d37abc88f8671953d0e04a0b0f95691794))
* add combined surrogate packet export backend ([8f6eb6d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8f6eb6d0551b1799fa6ef047507fe75ce1d6439b))


### Bug Fixes

* **api:** allow priority-only surrogate updates without edit permission ([9f75198](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9f751984781166efb38206c1bf53a533d0b89889))
* **api:** normalize bmi calculations and expose contact note previews ([8fbcac0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8fbcac01efa0edf2bd9137225af123e3ab7c05fe))
* **api:** sync outbound surrogate email activity and audit logging ([f8bc247](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f8bc24763d74a2d866bb5d55032f60a8ea1f5a1e))
* restore immediate Google sync in async workers ([9e71228](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9e712289fd8845c18a50ae51c12cf4614ba5e74e))
* upgrade pypdf to 6.6.2 for security vulnerabilities ([f4a789d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f4a789dd71391a89d4f89b002ef65f1740a55e85))
* **web:** resolve sidebar, template editor, and activity preview regressions ([0e2b47e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0e2b47e84e53ec656247d8ec67634316b27a5cc2))


### Maintenance

* **api:** apply ruff formatting drift fixes ([fdb34a6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fdb34a6bf94e63354bcd60d0867275274192c584))

## [0.86.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.86.0...surrogacy-crm-platform-v0.86.1) (2026-02-20)


### Bug Fixes

* add google tasks access diagnostics and assigned task sync ([39bb57f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/39bb57fa79d79416d3edbd51e2db0e8d3a90cde9))

## [0.86.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.85.3...surrogacy-crm-platform-v0.86.0) (2026-02-20)


### Features

* **api:** add surrogate send attachment validation and provider routing ([a97862d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a97862d80327ed1dae619e04f24ab48b80d780d6))
* **api:** persist and deliver email attachments across providers ([4430a67](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4430a67165063036af0b09640655e9d67ef8c627))
* **web:** add drag-drop compose attachments with send gating ([539cd59](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/539cd592a64c02a648b6af816a5d404b925e1efe))


### Bug Fixes

* add source-level regression guards for hook fixes ([c37df08](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c37df08e948b2ce2fd8cc984e8136234087e804e))
* always use personal signature in surrogate email send and preview ([85d3dd5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/85d3dd57a4536254c698a6c1edcc804e0afa3f9e))
* auto-refresh Google calendar events in tasks view ([1c89ba8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1c89ba8c0f5f3ca1b5a444f3a5ddd1206578996e))
* default blank Google event titles to no-title fallback ([dffa333](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dffa333181df0035505f485901a4c99bb7572cdb))
* enforce strict provider policy for surrogate and campaign sends ([9969f99](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9969f99c807af0f00c66cbca09f4eaab465d4410))
* enforce strict provider rules for surrogate and org email flows ([bcbe4be](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bcbe4beef85df0524c5176b320d70e528f77df0c))
* guard ops agencies effects against stale async updates ([f10ab2f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f10ab2f36e30e6a075cd0730a2be1d03b5f471d2))
* harden keyboard interactions for clickable surfaces ([ccd3a32](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ccd3a32dfc2a7c392708a42eece33fa72eaddbb5))
* harden mass-edit defaults and import state handling ([70f78ae](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/70f78aeaf0f75a410dcee92e32a0fb278add4d1e))
* hide terminal pregnancy tracker and show real status transition ([a655a50](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a655a50423b26f5d802f79cb54bc620bb5a3bf4e))
* hoist team report sort icon component ([304ca64](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/304ca643d7e48b3ea59ad4eafd327af36c366b70))
* implement google tasks two-way task sync ([dbd1a1e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dbd1a1e380e84429287161bbe554eb8f41f477bd))
* modernize global font and navigation semantics ([a73164c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a73164ce82f529e6b75ac2626dd6cea84a6d603a))
* move apply token parsing to server page wrapper ([1403a15](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1403a15d397bb16e605ccbcd36cf1e95191f970b))
* preserve aria radio semantics in apply options ([e959fcf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e959fcfe46ac11418e2080c6d217e0d3caa75055))
* reduce expensive backdrop blur on auth pages ([76127d5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/76127d5f2aceb3c0a53e439c456c1f23e859fa09))
* remove autofocus and stale state update patterns ([13fa8fa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/13fa8fafc8e7c3cd8950cd509cc2bf9488fb529e))
* remove effect-driven derived state in web flows ([c482183](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c482183c50af9325a1f97df4aa221456ce159346))
* replace unstable index keys in dynamic ui lists ([008659e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/008659ea4ad1efa99bd1e0452066120cf841562f))
* split public application page for metadata and suspense ([580142a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/580142afb70577a153271d9e6f1ac7f780e4a533))
* stabilize default array props in scheduling and surrogate tabs ([28acb93](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/28acb93b5b6171fe067fe303284412ae271dc833))
* stabilize publish dialog defaults and label wiring ([c62e8ee](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c62e8ee5ba22a21bd8ae6d749b77f58bbc623fae))
* stabilize workflow builder row keys ([5de592b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5de592beaa6df78cd28891561b4a369c3c1c0b91))
* tighten automation wizard labels and stable keys ([9b742e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9b742e31992aa917a5846cab3c298603c959e4fb))
* tighten label associations in scheduling and campaign forms ([7caa1c0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7caa1c037be2a56ae05961b926a0a897ce4d14ac))
* use semantic interactive elements for click targets ([099c901](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/099c901a265b4998485bf37d611c0093e26e2ed3))

## [0.85.3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.85.2...surrogacy-crm-platform-v0.85.3) (2026-02-19)


### Bug Fixes

* add appointment link email template variable ([baba14a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/baba14a3dd76176b869498b543a9aab564c36034))
* add missing surrogate template variables test mock ([3f5aaf7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3f5aaf76a6d5f5ce6a916ab10ead7945c38b3585))
* add surrogate template variable preview endpoint ([b1eba5c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b1eba5c9a8a71e7bf3864e0fb2d93cbc6249cc5c))
* **api:** allow admin and developer edits for personal templates ([464d3d9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/464d3d92761ab1829d90e6aaedf20b081cbbfb85))
* correct email editor form label associations ([2f4aca1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2f4aca17840aba309f9ec6550273f81927d691c4))
* enable email customization directly in preview mode ([558f26a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/558f26a1ad1bd015ee3415fe1c825d9f0438ba82))
* keep booking links stable without regeneration ([8e59021](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8e5902117c29263de7105dc547b90bd89e016312))
* render resolved template values in email preview ([9ef961e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9ef961e9e7d5905b5dcb8ceec26846047c0180ec))
* reuse active form submission tokens for surrogates ([15b45ef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/15b45ef449e6277837931ac83470f79fa1697a84))
* sync Google Calendar events across visible calendars ([7a1c741](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7a1c74148b688cd5724fb4249195d3536d57e85f))
* update preview samples and booking link settings UI ([2e02742](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2e02742bb87f6ca4eb6fcbc06dc0d451c794ede2))
* URL-encode Google Calendar IDs in event API paths ([9916db6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9916db62b7b697567090deee6cecf7889db5aba4))
* **web:** allow privileged editing and hide inactive email templates ([2f9b807](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2f9b80718d0a627c985fd247370de33e9814fc4a))

## [0.85.2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.85.1...surrogacy-crm-platform-v0.85.2) (2026-02-19)


### Bug Fixes

* add google calendar push-channel watch lifecycle ([c4dd6fa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c4dd6fad639c3d9fa4c1188fd784af9d21f08b3d))
* add google calendar sync and watch test coverage ([8d42e4b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8d42e4b6a4305a413684b4ecd46e76b560ef19f0))
* align google calendar watch index with model metadata ([f86e409](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f86e4099a1172595f4c0bdddf2968e9573c4e4e8))
* move google calendar model access out of routers ([80c9831](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/80c983176ea0b141ac1367c8697799c08e37fa17))
* reconcile google calendar events into appointments ([2d8f4a2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2d8f4a27b0e38074a52e0b4dc4bd3bfc4602cbbc))
* schedule google calendar sync and watch refresh jobs ([b4fc20b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b4fc20be2ac9373bce82aa32acd94b95ac2df5e2))
* trigger ci on latest main ([c1e552f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c1e552f447e9742391fb14192752b5decb2f0484))
* **web:** add type annotation to resolveTemplateLabel callback in EmailComposeDialog ([16f2f67](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/16f2f67cf4ddaf260aba7c9e428f7d663349e576))
* **web:** default email compose to preview mode and fix template hydration ([b89c738](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b89c7381cec698e2efd2576ca369e7e2d4f182dd))

## [0.85.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.85.0...surrogacy-crm-platform-v0.85.1) (2026-02-19)


### Bug Fixes

* **api:** add unit tests for meta lead monitoring organization scoping ([205bc25](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/205bc259d23712b10ad10f1ace55c371d7e7e8d4))
* **api:** enforce organization scoping for meta lead monitoring and dev endpoints ([2679573](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/26795737113cf9224ca6cb446a5678d77bd449d5))
* **ci:** implement retry logic for pnpm audit to handle transient registry errors ([c689107](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c689107dcbb1a7e989871fb376eb65342be79384))
* resolve email templates preview/test loop and stabilize tests ([b3afb90](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b3afb90919c634927a1c180c3343e7536e5de645))
* **tests:** add edge case coverage for integer-only height formatting ([841c6bc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/841c6bc782dd9c851eccf73866d1f3f162834765))
* **web:** add unit tests for signature preview in email templates page ([80b33dd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/80b33dd4ccf3395b0c089ad1693ac465e66a730c))
* **web:** display active signature type in email template preview ([722412a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/722412a98978f227b386290fdeb9f8227080052f))
* **web:** handle string-serialized decimals in height formatting and restore assignee submenu ([438eaf0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/438eaf0a0d8849b3084237deecdf886acbfcf453))
* **web:** improve template name resolution and signature preview in email composer ([f091812](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f091812feffe8ff06d5125d07ba56f3a97371a0f))

## [Unreleased]

### Bug Fixes

* **api:** enforce organization scoping for meta lead monitoring and dev endpoints ([2679573](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/26795737))
* **api:** add unit tests for meta lead monitoring organization scoping ([205bc25](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/205bc259))
* **ci:** implement retry logic for pnpm audit to handle transient registry errors ([c689107](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c689107d))
* **tests:** add edge case coverage for integer-only height formatting ([841c6bc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/841c6bc7))
* **web:** handle string-serialized decimals in height formatting and restore assignee submenu ([438eaf0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/438eaf0a))

## [0.85.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.84.0...surrogacy-crm-platform-v0.85.0) (2026-02-19)


### Features

* **api,web:** allow case managers to manage lost and disqualified stages ([0b50fa1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0b50fa176432b471933b660519a14b4e6666d82b))
* **api:** implement flexible height parsing (feet.inches shorthand) ([dd28910](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dd28910b7278a47bc6d6db32b9ad1002c279c41e))
* **web:** improve height formatting and display in surrogate profiles and IP matches ([0362cc7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0362cc735bf8553f0254a3e770d1e79d20f3c55b))


### Bug Fixes

* **api:** secure pipeline management endpoints with MANAGE_PIPELINES dependency ([f49177a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f49177a8d616378c9efbfcb03167428138475db2))

## [0.84.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.83.0...surrogacy-crm-platform-v0.84.0) (2026-02-19)


### Features

* **api:** grant manage_appointments permission to intake specialists ([311f16c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/311f16c9336a9f09dc1d022b4f47a00aa08089e4))
* improve email emoji rendering with native font stack and enable editor emoji picker ([27e3026](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/27e3026f0c9fc9f66fdcacc8c1c8022997ffd71d))
* **web:** add emoji picker support to rich text editor and surrogate notes ([3501d94](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3501d945a1c2454ce8b61ee3550560e2e90bbe15))


### Bug Fixes

* **web:** use timezone-aware date keys in public booking calendar ([ad2cf4a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ad2cf4a9fe50508f4a1b2e2d2007afe1294bebd7))

## [0.83.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.82.0...surrogacy-crm-platform-v0.83.0) (2026-02-18)


### Features

* **api:** expand AI assistant access to intake specialists and case managers ([3376fe4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3376fe4bd853d08ea3050632c5c237300a5a5174))

## [0.82.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.81.0...surrogacy-crm-platform-v0.82.0) (2026-02-18)


### Features

* implement RBAC for integrations and team settings, update invite resend logic ([1194f9e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1194f9ef51b1621d07395ed89d89e7985ab29ef0))


### Maintenance

* **web:** override minimatch to 10.2.1 for security compliance ([0678f9d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0678f9d4488a427125976f1130c69cb3a6d71c65))

## [0.81.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.80.0...surrogacy-crm-platform-v0.81.0) (2026-02-18)


### Features

* **ops:** refine support session dialog and add tests ([68b86e3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/68b86e3392cae0dc2305a28bc258cff0a18275d5))

## [0.80.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.79.0...surrogacy-crm-platform-v0.80.0) (2026-02-18)


### Features

* enhance attachment handling with content-type preservation and error surfacing ([d0b1b87](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d0b1b87742185e9f793c6b42320186d91b90cdec))
* enhance support sessions with environment checks and safety guards ([7617ebf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7617ebfe84b2546287253f2de059b03b2ae724ce))


### Maintenance

* improve accessibility and UI robustness of frontend components ([6cfd5ab](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6cfd5abccf878df3276e0d83314fc02383114324))

## [0.79.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.78.1...surrogacy-crm-platform-v0.79.0) (2026-02-13)


### Features

* allow orgs to hide published form templates from their library ([7d11cd8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7d11cd81548196a51e72c7a697d1f6278505310a))


### Bug Fixes

* reuse expired invite rows instead of creating duplicates ([a96202f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a96202f67a09a95a6c89d375ecb3f60bb27057d2))


### Maintenance

* add ruff 0.15.1 to test dependencies ([e10d5f8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e10d5f83fc426a836eb9da5ea95c4b6d08cbb6b5))

## [0.78.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.78.0...surrogacy-crm-platform-v0.78.1) (2026-02-11)


### Bug Fixes

* **migration:** add fallback when base form template row is missing ([2bb531b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2bb531bf6e28f79adf54a97c4f50f5203dec0bd7))

## [0.78.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.77.0...surrogacy-crm-platform-v0.78.0) (2026-02-11)


### Features

* **normalization:** add race key normalization utilities with alias support ([519911c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/519911c3ee20f9f0f4898ebaa2ff9cfb672e3b8b))
* **web:** update race label overrides and mass edit helper text ([a8bbac8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a8bbac8330987f4818ce15b419ff3762cb6ba4c1))


### Bug Fixes

* **deps:** bump cryptography 46.0.4 -&gt; 46.0.5 (CVE-2026-26007) ([9ea1164](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9ea1164bd747a51fd8086b68cde1bb52b4fee30a))

## [0.77.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.76.0...surrogacy-crm-platform-v0.77.0) (2026-02-09)


### Features

* **platform:** Add template delete functionality and improve listing ([ec6ba6a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ec6ba6aeabd27e1bc0acb99452ae4b2257c32250))


### Maintenance

* **db:** Add migration for surrogate full application form template ([3350ec0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3350ec05ca6cdc328c1a845df46195b59c4a04d7))

## [0.76.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.75.0...surrogacy-crm-platform-v0.76.0) (2026-02-09)


### Features

* Implement mass edit stage functionality for surrogates ([99ab76f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/99ab76f06dde1f2f78b3b8bfe5e098de7667b01a))

## [0.75.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.74.1...surrogacy-crm-platform-v0.75.0) (2026-02-08)


### Features

* improve accessibility of AI Chat Panel buttons ([b035969](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b03596903bf58db61d7fec452a09a56a2a582beb))


### Bug Fixes

* **a11y:** improve task calendar keyboard accessibility ([e247847](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e247847e0722ca7ded304d555b3d05a760c6af8d))
* **perf:** reduce DB queries in dashboard stats endpoints ([2ad67f6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2ad67f68907083d593ffbbc6d2158202864ee47b))
* **security:** add HTTP security headers to Next.js responses ([964b464](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/964b46487f8f02de188c0839695b5fca27cad73a))
* **security:** add size and row limits for CSV import ([a406414](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a40641472395b83af3189b6b55c14d87def63311))
* **security:** use constant-time comparison for shared secrets ([02ffda9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/02ffda9b94c46c2f8b704abdefd8897af63dd9b9))
* **ui:** add Applications filter to notifications page ([afb0b66](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/afb0b66a8ec7c00bd40696711040bee136668771))
* **workflows:** add form_submitted trigger for application submissions ([0b9c360](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0b9c360b1c263fd909b95968a19697b1687b5d80))

## [0.74.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.74.0...surrogacy-crm-platform-v0.74.1) (2026-02-07)


### Bug Fixes

* **ci:** use longer JWT_SECRET to suppress PyJWT warning ([ea461fc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ea461fcc8c22f6241f5aab1663acdbb214398378))
* **forms:** add form deletion with confirmation dialog ([ae19781](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ae197815a3477ccb92e67bae17679288a4dcf6c2))
* **release:** use always-bump-minor versioning strategy ([8d767b2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8d767b2c115b996d4e5bd2d106e5f2d9edb8487b))
* **ui:** temporarily hide Unassigned Queue from sidebar ([aa48ef6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aa48ef6caa2d3103f7b4d4e0b521441d705a5330))
* **workflows:** add retry button for failed workflow executions ([9e08ed0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9e08ed0727ac6438606196310c20aef3466251dc))
* **workflows:** extract get_execution helper to workflow_service ([affaf11](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/affaf11fda6351093605b7473b1fab7528f1524b))

## [0.74.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.73.0...surrogacy-crm-platform-v0.74.0) (2026-02-07)


### Features

* add server-side form draft autosave ([55bfe8b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/55bfe8b23af9997658e72011e3a2ffde3c7b61d5))
* **ops:** add Support Session dialog for role impersonation ([e9ab727](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e9ab7271cf1ab0b80295c2943092aa154009d36d))
* **workflows:** add form_started trigger and email recipient options ([dc0c562](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dc0c562ed8de11aedcb4480b84f09da98f741236))
* **workflows:** implement email recipient resolution in action execution ([19d7511](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/19d7511f5c12f9fcdb629dfbf35d28a92003d9a5))


### Bug Fixes

* improve notification delivery and unassigned queue access ([f7eac14](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f7eac14d56aefe2fdcda6d176ebab31afebb31bf))

## [0.73.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.72.0...surrogacy-crm-platform-v0.73.0) (2026-02-06)


### Features

* add Unassigned Queue for intake specialists ([c06055b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c06055b9f6d8b2489992ab9dde7b784d50c26910))
* **api:** add presentation utility for humanizing identifiers ([6e266c1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6e266c170f5f71c7d462599df410eb66db0aab27))
* **email:** add option to ignore opt-out for test emails ([c601942](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c601942c6ae5fab4cd21f5730e932b859a630794))


### Bug Fixes

* **api:** make utils package import-safe for tooling scripts ([4c3993d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4c3993d4d1ef811e892a61b702850dc885886f9b))
* **email:** improve invite email role formatting ([2e89bbc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2e89bbce2bd429fcf04f7784ef54e04fca199356))
* use humanize_identifier for consistent label formatting ([3dbaac6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3dbaac6f8db087b833ba402ae8063bb01ff79b77))
* **web:** improve email template UI and test cases ([4d4bc7e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4d4bc7e2007d6f29c5204b40697d533e37011909))


### Maintenance

* minor fixes and improvements ([6d05dfd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d05dfd5e5b3d2e6fa75c2d4c1f84e1f0f64c3b1))

## [0.72.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.71.0...surrogacy-crm-platform-v0.72.0) (2026-02-06)


### Features

* **campaigns:** add include_unsubscribed option to campaigns ([b46668a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b46668a7b465716b1cf0040d5336b95c2e343160))
* **campaigns:** update models and routers for include_unsubscribed ([2127bd3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2127bd3a791e2c64c44258fecaa7f442abf27152))
* **email:** implement one-click unsubscribe and improve signature rendering ([b0c87f6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b0c87f6f56c148cf1c560ae2dc257a58fb43e3d4))


### Bug Fixes

* **email:** improve template variable resolution and unsubscribe URL building ([0c42022](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0c42022882f7ecf27187522cc50056c067e0e610))
* **email:** wrap email body with consistent typography ([a2f957d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a2f957d7f7a3437ac7b49815300e29bc3058cfd9))

## [0.71.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.70.0...surrogacy-crm-platform-v0.71.0) (2026-02-06)


### Features

* improve accessibility of Surrogates page ([07c4ebf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/07c4ebf58a9049e5759b12a8cd1ea214b3d0660a))


### Bug Fixes

* email background processing, formatting, and test environment stability ([e2258d8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e2258d8e25b8641d397372c52744bf99b6b55567))

## [0.70.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.69.0...surrogacy-crm-platform-v0.70.0) (2026-02-06)


### Features

* **email:** enhance signature rendering, Gmail error handling, and variable catalog ([66c4e61](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/66c4e61bcb2cd83b4aec06d9b52fc24c00847039))
* **email:** improve template scoping, permissions, and workflow selection ([d93681c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d93681cced2f17db8f0562e77babd2542a5baa04))
* **platform:** refactor system template management to service layer ([79b18cd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/79b18cd547254558cc77bdae42ed4d0d7674eac5))
* **platform:** support custom system templates and implement safety filters ([57731cb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/57731cbf6479026624914b0162d21454201c201c))

## [0.69.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.68.0...surrogacy-crm-platform-v0.69.0) (2026-02-06)


### Features

* **a11y:** add aria-labels to file upload buttons ([3c02a66](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3c02a66fdb887d835bb1a04081b5a819c5e49576))
* **email:** add template variable catalog and frontend picker component ([bf89d5c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bf89d5c1fabb7d191aa5ac7af9fefe1f2b273705))
* **email:** implement test send feature for email templates ([2336b08](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2336b08b866836df4d04494334b40d2177074d9e))
* **email:** implement test send service and template HTML rendering ([3254b41](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3254b41cf884e9522651cd2c223feaded954d4a7))
* **platform:** implement test send for platform templates ([368355a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/368355a16ad70749c514a81fb6514fa916cf7e65))
* **web:** add accessible name to surrogate actions menu ([c46858b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c46858b084e9f4da0f341a6cf48913e5375f7a71))


### Bug Fixes

* **platform:** organization slug update and audit logging for test sends ([611d53f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/611d53f83d073e120af84743a80a124d6f664abc))
* surrogates-optional-totals ([d93e456](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d93e456d0a9693b602663e04eb0c4eb54062b73b))

## [0.68.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.67.0...surrogacy-crm-platform-v0.68.0) (2026-02-02)


### Features

* **templates:** add jotform application template and improve form builder versioning ([b3bf815](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b3bf8159e22133e2dd59c411b2807deabf723e6a))


### Bug Fixes

* **db:** reassign orphaned surrogates to unassigned queue ([5d190d4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5d190d443f9d2984a557d47dcfb69830af13136c))
* **web:** improve dashboard trend chart stability and lookback windows ([4e6c297](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4e6c297f8bc353584b42c1437b0cd86a04f8efec))

## [0.67.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.66.0...surrogacy-crm-platform-v0.67.0) (2026-02-02)


### Features

* **api:** improve platform logo upload robustness with error handling ([bfd866b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bfd866bf7c38f3d0dc9f0dcb0a8703b7b799c3ac))
* **web:** improve form builder versioning and apply page navigation UI ([e81e142](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e81e142c1fa78297dbdd061a4a9a761c4ec356df))


### Maintenance

* **web:** remove unused tiptap underline extension from editors ([3c707de](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3c707de47920475924aae2d8f6121d5c54b6e8b9))

## [0.66.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.65.0...surrogacy-crm-platform-v0.66.0) (2026-02-02)


### Features

* Add Content Security Policy & Security Headers ([ffd8986](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ffd89869b437f9df18f2ca367b5444f2daa93087))
* **ops:** enhance platform template management and form application flow ([cc3bcc6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cc3bcc653cd39b499fd5210522c0fc44ac00ccf3))
* **platform:** implement platform branding logo upload and management ([d610aff](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d610affea0463ef069de6520888bff0b7637d428))
* **templates:** add jotform-based surrogate intake platform form template ([736b0d8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/736b0d81f4ae740db1942d19fe0bdb55f983f625))
* **ui:** improve notification bell accessibility and styling ([3390613](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/33906135d8e57b88968c89a200fe5755b87d4538))


### Bug Fixes

* replace favicon ([6ba04c1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6ba04c1365fbc6f3f09c253bbcd9690be74167f8))

## [0.65.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.64.0...surrogacy-crm-platform-v0.65.0) (2026-02-02)


### Features

* **api:** enhance admin import/export services for better data portability ([02afc3c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/02afc3cb8c20a2a6500adf89a83c1fcc937630d8))
* **appointments:** refine meeting mode logic and hash-based idempotency ([a53cdb3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a53cdb39f19c3bd967648e0965a201d9dcb2a396))
* support multiple meeting modes for appointment types and extend idempotency key length ([828104c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/828104c07a9bc1dcaceb1ac7bef56a0dc451513d))

## [0.64.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.63.0...surrogacy-crm-platform-v0.64.0) (2026-02-02)


### Features

* **api:** add platform branding service for global assets ([3ce609b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3ce609be8f00aad85f79c8a7276e2b3c68bad515))
* implement platform-wide system email templates ([226345a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/226345a0613e0a5dbe47f390e9ea4889d77fb669))
* migrate organization invites to use platform system templates ([8953cf8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8953cf811df332a20a0ed5106ce55f7fadc9478a))
* **ops:** add system email template management dashboard ([327411d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/327411d4846fb2d001270afd51354d0bc8158ba2))
* **web:** add insert logo button to email template editor ([4960168](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4960168ba8292f9f5715f193f4ad031e4866f879))


### Maintenance

* minor ui enhancements and code formatting ([987ba62](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/987ba625186f276bfd14de4afe3056012803aa16))

## [0.63.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.62.0...surrogacy-crm-platform-v0.63.0) (2026-02-02)


### Features

* support organization logos in email templates ([366afcd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/366afcdb1dbd8d3bafe39f50940f0425ec51e736))

## [0.62.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.61.0...surrogacy-crm-platform-v0.62.0) (2026-02-02)


### Features

* **import:** expose deduplication breakdown in surrogate import history ([aab00e7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/aab00e757165e61fab9202306d4fde12215be1bf))


### Bug Fixes

* **web:** improve trend chart date labels and Zapier dialog layout ([eb9994a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/eb9994a16ee2d1e3a83abf3dbb1c53ba8e3718f8))


### Maintenance

* **docs:** formalize TDD and bug reproduction rules ([8e16f1a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8e16f1ace782b62ea319a2813f9a9196a12df9a4))

## [0.61.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.60.1...surrogacy-crm-platform-v0.61.0) (2026-02-01)


### Features

* **email:** implement hybrid template editor and expand branding variables ([4bc22bc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4bc22bc197f06ed8bd276e55f7accd4b222f4111))
* **web:** enhance rich text editor with alignment and underline support ([d06fdef](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d06fdef2f10853a3a14feca7c3b3899a8d13368f))


### Bug Fixes

* **api:** allow OAuth callback host validation on API domain ([c2f6970](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c2f6970c9266e27f6720cde50ee3515efc169e03))
* seed workflow templates with ids ([ba9ac1d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ba9ac1d60bba091391811e88e1861d3780990390))
* **web/ops:** stabilize organization context and template studio loading ([ef8943c](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ef8943c4fa82b9d744c98f2dbd9df65e46d81fed))

## [0.60.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.60.0...surrogacy-crm-platform-v0.60.1) (2026-02-01)


### Bug Fixes

* invites now ignore past memberhsip ([022cb73](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/022cb737a20ecf4f31d2ba7c3193f479ec9ee199))

## [0.60.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.59.1...surrogacy-crm-platform-v0.60.0) (2026-02-01)


### Features

* **email:** release premium organization invite design (v2) ([3f6d667](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3f6d667c96266b741ce292b2675543e3c9313236))
* **ops:** implement invite resending for platform admins ([2aea8fb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/2aea8fbb594653ececf1ec0a437f6e0c65174d80))


### Bug Fixes

* **auth:** auto-accept pending invites for existing users during login ([f3c56dc](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f3c56dcf43d163c8edf1be6665da1688ff85690a))

## [0.59.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.59.0...surrogacy-crm-platform-v0.59.1) (2026-02-01)


### Bug Fixes

* **web:** allow MFA route initialization on platform ops subdomain ([6ec8544](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6ec854413f7dd08678acbaac0c53e2d7d14db8cc))

## [0.59.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.58.0...surrogacy-crm-platform-v0.59.0) (2026-02-01)


### Features

* **api:** implement mfa fallback for platform admins on ops portal ([de68e65](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/de68e659db9d2c7a18838cfe14380e6d69e3a37c))

## [0.58.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.57.0...surrogacy-crm-platform-v0.58.0) (2026-02-01)


### Features

* **api/web:** add platform template management API and hooks ([d1c214d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d1c214d3082d0adbd57c25dd4a78a5107229dca9))
* **api/web:** integrate template library for organizations ([c36221a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c36221a2419a779e1c80528a395cd763f0c33b38))
* **api:** enhance attachment storage and validation ([68749d8](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/68749d8d41699d74e7e808b66226173e989728d6))
* **api:** implement platform template studio database schema ([64d933a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/64d933ad9089e880c6ce55d5cac9b4a62b12afc2))
* **web/ops:** implement platform template studio UI ([be9e8f0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/be9e8f0fc30918ee64f64aec0852a91030a8ea90))


### Bug Fixes

* **web/ops:** refine organization management and deletion flows ([80a4092](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/80a40924a3bbf6863a4715a596c1eef5baf05658))


### Maintenance

* **api/web:** core infrastructure and CORS refinements ([01aed2d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/01aed2d261e7c519292924d429ffb9ff6e8104f0))

## [0.57.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.56.0...surrogacy-crm-platform-v0.57.0) (2026-02-01)


### Features

* **platform:** implement immediate organization deletion and ops route auth optimization ([da064f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/da064f59fb6d254caa83940571ca8c5f2839bafd))

## [0.56.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.55.0...surrogacy-crm-platform-v0.56.0) (2026-02-01)


### Features

* **email:** update organization invite template with premium design ([95c17eb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/95c17ebe2c781b7a743faae083f344bdc58079ea))
* **forms:** implement platform-level form templates ([b83d3af](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b83d3afe15251859619ddc2d4305ebaf7674d003))
* **import:** enhance column detection for C-section and Meta leads ([5de7eed](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5de7eedbfe9f5d94913b0ecc019ae9e245927386))
* **integrations:** modernize Meta and Zapier settings with metrics ([9338218](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/93382181d67f246cf5068ef6f22ae3e5f3adc7ce))
* **surrogates:** refine application intake UI for single-form orgs ([8dfd757](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8dfd7575bb8eb4ee0aa347e3f5b0c8a20d183d3f))

## [0.55.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.54.0...surrogacy-crm-platform-v0.55.0) (2026-02-01)


### Features

* **meta:** implement Meta form deletion ([84b69e2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/84b69e27618411f9feda59e825d09c0a5b32cf03))
* **web/ai:** enable global chat and ephemeral history in AI Assistant ([d8fc620](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d8fc62035415c6f6e2351867b2ac97aaef415593))
* **zapier:** enhance inbound webhook management and field extraction ([e21f192](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e21f192f1b92d38647bfd95b12fc4eabef20df42))


### Bug Fixes

* **api/tests:** ensure JWT_SECRET is set in test environment to satisfy production safeguards ([8c81a38](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8c81a389c64985cfc5c740195ebe9feebdc9dc3f))
* **web/ai:** refine chat history persistence and state initialization ([7a6a537](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7a6a5378d8652cdfbd9c80c8df71d44971440909))
* **web/forms:** improve field property synchronization in form builder ([fdf3850](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fdf3850c0d491c9296cdbe1c01b72d629fb261e8))
* **web/integrations:** stabilize AlertDialog rendering and webhook selection ([48c3c10](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/48c3c1093e22201705f94961508746d164507688))
* **web:** accessibility and test refinements ([7224035](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7224035bab3b8955cb5d8a3d5c9af21323e68cbe))


### Maintenance

* **api:** refine app versioning and RELEASE_PLEASE support ([40b8eaa](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/40b8eaab6c7d4e35c9528dc9d84bb59ee1d4d7af))
* **api:** update fallback app version to 0.54.0 ([cba13cf](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cba13cf8114c92aa4e42490a3c89d330bde872d3))

## [0.54.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.53.3...surrogacy-crm-platform-v0.54.0) (2026-01-31)


### Features

* **api:** add backend support for repeatable tables and conditional field rendering ([4a9c4e9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4a9c4e9fd6b5f3491b2faac562e11c1da645cd90))
* **forms:** add repeatable tables, conditional logic, and Jotform templates ([f66bd99](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f66bd99fa389b5dc3bf7bdab6725fcda20885f3f))
* **integrations:** support multiple Zapier inbound webhooks ([1477b3d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1477b3db4a4767a3c82db21e806dffd4aecdb31d))
* **web:** implement repeatable table fields and conditional visibility in intake forms ([ff5dc9f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ff5dc9f25de65d8b54479e1d2d07559feb61eafd))


### Bug Fixes

* **forms:** map conditional logic and table columns in form builder ([e81ab65](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/e81ab657bf4237a77c678af0cb605f5d67a3c535))
* **web/api:** reliability improvements for dashboard and imports ([9969c5a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9969c5a436869369697be38c4e40d67a15cb0b9c))


### Maintenance

* **ai:** cleanup AI streaming and remove debug overlay ([c9a2f5a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c9a2f5ad0c8a7af42e78be6953ffb2d7a6dd763b))
* **infra:** security cleanup and infrastructure refinements ([003b727](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/003b72777721e56c9267f6dd550456790f41cc82))

## [0.53.3](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.53.2...surrogacy-crm-platform-v0.53.3) (2026-01-31)


### Bug Fixes

* **web:** abort AI streaming on entity context change in AIChatPanel ([72b9038](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/72b9038885ea5cad6e9717dba6ff685949a6ab15))
* **web:** explicitly handle null/undefined in entity context tracking for AIChatPanel ([9ed2c64](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9ed2c64e40e6a2685987b9074571cc798d018b45))

## [0.53.2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.53.1...surrogacy-crm-platform-v0.53.2) (2026-01-31)


### Bug Fixes

* **api:** implement heartbeat mechanism for AI chat streaming ([ef97203](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ef97203e20bcb0f5076044d1d27d5580543e6ef6))
* **web:** improve error handling and debug tracking in stream client ([9bfe8bb](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9bfe8bb4f080cb6d73e4d3c5c36a0f99f7c1ceec))

## [0.53.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.53.0...surrogacy-crm-platform-v0.53.1) (2026-01-31)


### Bug Fixes

* **api/web:** enhance AI stream reliability and add debug overlay ([d1b80a4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d1b80a4579dc16da3e8750a7cd2b0cb0aff66aa3))
* **api:** implement dedicated database session handling for AI streaming ([0651c21](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0651c21478f60fe6de8014b07e74f5060083224b))
* **api:** optimize SSE headers and CORS for reliable cross-origin streaming ([30b079d](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/30b079d7117a18be895a71f059d2a6f0435e01b2))
* **web/auth:** prevent duplicate Duo MFA verify attempts in callback ([8be2662](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8be2662e393f78ed97a87102ef3de329e9950e26))
* **web:** resolve multi-line data parsing in SSE client ([954964e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/954964e10ebd351bb6efd63ffa942d1d063e67f1))

## [0.53.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.52.0...surrogacy-crm-platform-v0.53.0) (2026-01-31)


### Features

* **api:** improve SSE streaming reliability with preambles ([00b7ac6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/00b7ac6cacf89e7ae74b0c945500f6d4530a7bab))


### Bug Fixes

* add clamav user in worker image ([719ecad](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/719ecadd90c73599b55f8f6d950ef933804299c0))

## [0.52.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.51.0...surrogacy-crm-platform-v0.52.0) (2026-01-31)


### Features

* **web:** add intelligent mapping alerts for detected Zapier forms ([62f5995](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/62f599540301943e7a4bb43e50b58b32a5a3aa9f))


### Bug Fixes

* **api:** ensure stable form identifier in Zapier webhooks for consistent lead mapping ([139efb7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/139efb77612329cc709c4f5096787658c5435fee))
* Fixed the typecheck errors ([c2306f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c2306f55f780f7dd31e64fd94f8111f2826a6155))

## [0.51.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.50.0...surrogacy-crm-platform-v0.51.0) (2026-01-31)


### Features

* **ai:** optimize chat scrolling and enhance SSE stream parsing robustness ([50f11b9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/50f11b9e36d7d9b69d6a3f03a62e92ca0019607b))
* **api:** improve global search with fallback partial matching for surrogates ([300a387](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/300a38739b94b0c880486cc73098a0f27a6e244f))
* **import:** enhance deduplication and add flexible source channel detection ([f9c7796](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f9c77965f80f70e3fe94b8a59c975f38c9d85004))
* **surrogates:** expand lead sources and refine dashboard rendering ([a7679b9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/a7679b911ce05d296ffda5e74aaf746c79fa293d))
* **zapier:** implement detailed status messages for webhook lead processing ([5a7943f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5a7943f6524a2b33db17084ea76cbfa673cc0843))


### Bug Fixes

* narrow surrogate source filter type ([7c84306](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7c843069865c08c4e998fa265f02383a04cc3ba2))

## [0.50.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.49.1...surrogacy-crm-platform-v0.50.0) (2026-01-31)


### Features

* **api/interviews:** refactor interview summarization to use services ([3fa71fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3fa71fd6aa3174eed28c541eb8d43bd2c5b6c789))
* **api:** implement AI streaming with Server-Sent Events (SSE) ([c29448e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c29448e403c336c411abbba44dc93b43f1a3df09))
* **campaigns:** enhance campaign wizard with state filtering and quick-send ([1a94848](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1a948486e079ac6aa2ad9cf6ff2521fbc49fdb6b))
* **web/api:** improve CSV import with AI streaming suggestions ([159aa1f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/159aa1f96890a38a8c2f003a1a1e44cb15266364))
* **web:** add global session expiration detection and dialog ([1649fd9](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1649fd9ac06702672906484cb80fe196c2f100a0))
* **web:** add support for AI streaming and real-time UI updates ([7ac6c03](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/7ac6c03fa94841df034201fddffd1934cb9ae571))


### Bug Fixes

* **api:** fix quote formatting in interview streaming route ([ab97501](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ab97501ad5ca55397e64d5acd2ac31b8f6c93285))


### Maintenance

* **api/services:** clean up imports and typing in domain services ([cbe3fd6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/cbe3fd68c4dfaa670b042b50fc6995841338e943))
* **main:** release surrogacy-crm-platform 0.49.1 ([d27e420](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d27e4205e4404cdd9f58f02bf31a0018fd826def))
* **main:** release surrogacy-crm-platform 0.49.1 ([61ea3fd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/61ea3fd33463a5c23e64e879a6533f38bcf9f7a3))

## [0.49.1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.49.0...surrogacy-crm-platform-v0.49.1) (2026-01-31)


### Bug Fixes

* Fixed the Bandit B104 ([ebc9247](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ebc9247499e256daed2ce1d2d626b5cbdc7f29eb))
* Fixed the campaign detail test mocks ([62ea76b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/62ea76b4382bafd58cfd7766a1ca79538c77a2dc))

## [0.49.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.48.0...surrogacy-crm-platform-v0.49.0) (2026-01-31)


### Features

* **ai:** normalize model defaults and improve Gemini provider support ([396fee1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/396fee1088a5e2603e8444115414a711c69740a1))
* **campaigns:** add stop functionality and edit support for scheduled campaigns ([1ae812a](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/1ae812a705b3b34a0ec4a2c6e2a271cfd8789caf))
* implement consistent race data normalization and display ([b918ec1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/b918ec1af9646988084e77b20caf3e65bcf1078e))


### Maintenance

* migrate worker from Cloud Run Job to Service with auto-scaling ([13256f5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/13256f5e29b7b75060fa3d8482ea1d5ff98809d0))

## [0.48.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.47.0...surrogacy-crm-platform-v0.48.0) (2026-01-31)


### Features

* **ai:** improve chat history loading and add HTML sanitization to previews ([9c0e0ba](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/9c0e0ba5e1540bdcde9615d95cff4fcb6b2e6fd4))
* **compliance:** add pagination to legal holds and improve management UI ([728641f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/728641f2953e5ae1a2192ec23af82d66d7825770))
* **security:** add download-only mode for ClamAV signatures and improve update reliability ([c070a29](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/c070a2981b2e324f1e7f16b3994fb5e7b5e49ef7))
* **settings:** use qrcode.react for TOTP and add sanitization to signature previews ([6d8e0d5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d8e0d53ced35caf87f3f16fa445fdd71e6bef4d))


### Bug Fixes

* more fixes ([19e4eb7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/19e4eb7a1651c2a4cf21266597a3477c90222944))
* updated dependencies version ([0422947](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0422947edd53e7e3ade06f326bd8292ef4d3d3a3))

## [0.47.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.46.0...surrogacy-crm-platform-v0.47.0) (2026-01-31)


### Features

* **api:** add ClamAV for virus scanning of uploaded attachments ([04bcf17](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/04bcf17d8e8cfe4ac136ab85c048466388e611ba))
* enforce virus scanning for form submission file uploads ([3bbf6dd](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/3bbf6dd0175257dc9d5a7acc05ef00e231dd1b81))
* integrate ClamAV scanning for attachments and worker signatures ([43297d1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/43297d15807e9f2e9099c1dc984c1aa4ecde2b90))


### Maintenance

* maintenance cleanup and sync contract tests across AI services ([6d0a667](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/6d0a6674f545eab6f0a4ea37005ec1813089c27f))

## [0.46.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.45.0...surrogacy-crm-platform-v0.46.0) (2026-01-30)


### Features

* **api:** refactor AI provider and transcription architecture ([bee397f](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/bee397f34491c60c132f327ab11b9c64dc4f1808))
* enhance import system with validation modes and flexible transformers ([8da37f7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8da37f70bda9da78345204673967bd975ab44495))


### Maintenance

* **api:** update dependencies in pyproject.toml and uv.lock ([d4ad435](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d4ad4357f2be04b5aefe9f7081150a5d73e7a71c))
* update .gitignore to include .pnpm-store ([eda0cf6](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/eda0cf6468257e030441d772dc66e300bf7c7fba))
* update api dependencies and cleanup documentation ([fb2d72b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/fb2d72b7cabdf8acef2c93917c806c6c174d3264))
* **web:** update dependencies and pnpm peer dependency rules ([475d1d5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/475d1d52b64b97d0bf53827f3a111911bb664f88))

## [0.45.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.44.0...surrogacy-crm-platform-v0.45.0) (2026-01-30)


### Features

* add personal vs organization scope for email templates ([ab221c5](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/ab221c5996758b61936ce9ce8ef4f04b5ddfb75e))
* add template_name_exists utility for scoped validation ([0fb10f7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/0fb10f701078ef425ccd59716191fd49b2940501))
* AI assistant and workflow builder enhancements ([dd2d923](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/dd2d92350ef7b678b437eec099aed8661f894225))
* appointment system enhancements and auto-approval logic ([75677f4](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/75677f4da4e6083d47993629b406c00d1467142b))
* automated signature injection for workflow emails ([195c741](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/195c741c98486cbc47894518fbea153cf22737da))
* enhance automation UI for scoped templates and workflows ([d3f7d8b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/d3f7d8b276cf859ed0782176e6d20c058fa19d3b))
* enhance email template models and UI logic ([8fb0af1](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/8fb0af1ae8ac13cb1d5a280006e1122a03230c03))
* enhance signature preview with org-only mode support ([38227ad](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/38227ad8917de266192586450ea8ec9ca28dbbba))
* form system enhancements with file uploads and mapping snapshots ([4f3d30e](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/4f3d30ef239f8e2f57c167e41247ebc73e698b31))
* implement scope-aware validation for workflow email templates ([355351b](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/355351b3c0c2052c1bd34bd7d775affcbdcced5d))
* switch from OpenAI to Gemini/Vertex AI for all AI features ([f6d8fb7](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/f6d8fb78181ae4250d11dd5cf2937b9c4dd5b018))
* update dashboard KPIs to track 24h lead conversion ([053ed89](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/053ed89bb251ceb2f38c7e6ecc1c85818316c760))


### Bug Fixes

* **web:** improve form builder stability and application tab safety ([5c3df61](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/5c3df6183f87e861898f623c402f43f1a6088f36))
* **web:** refine workflow types and automation UI state ([07f1ea2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/07f1ea29c242dec43bf8ef5000f5549adf5e2eae))


### Maintenance

* cleanup and final test refinements for automation and forms ([344e456](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/344e45615315e788d37d60eaad2ff9f5eaebf98e))
* update CHANGELOG.md and minor UI/dependency cleanup ([44672a2](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/commit/44672a255fc70622ea335edf26fbe1dc2eb1be24))

## [0.44.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.43.0...surrogacy-crm-platform-v0.44.0) (2026-01-30)

### Features

- Baby gender and weight tracking for surrogate delivery outcome
- Client-safe redacted journey export
- Delivery tracking and future-only scheduling for campaigns
- Enhanced Duo MFA security with state cookies and UA hashing
- Enhanced surrogate import workflow and error reporting
- Workflow engine multi-entity testing support
- Zapier lead ingestion with batch support and auto-mapping
- Modernized Meta integration and OAuth handlers
- Overhauled tasks page with modular components
- Organization AI status sync and improved integration settings UI

### Bug Fixes

- Accessibility and consistency improvements across settings and automation pages
- Preserved handler signature in FailOpenLimiter decorator
- Refined automation page error handling and UI helpers

---

## [0.43.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.42.0...surrogacy-crm-platform-v0.43.0) (2026-01-29)

Consolidated release including changes from 0.19.2 through 0.42.0.

### Major Features

**Multi-Tenant Platform**
- Multi-tenant subdomain routing with org resolution and slug management
- Ops console for platform administration with dedicated subdomain
- Session host validation and wildcard tenant routing
- Organization soft delete with scheduled purge via worker job

**Authentication & Security**
- Duo MFA integration with TOTP fallback
- Double-submit CSRF token pattern
- Platform admin MFA reset capability
- Rate limiter with fail-open behavior and Redis fallback

**Email & Campaigns**
- Resend platform email service with webhook handling
- Email unsubscribe and suppression management
- Email engagement tracking for invites
- Failed recipients tab with retry-failed endpoint

**Meta Integration**
- Meta OAuth infrastructure for Facebook Login for Business
- Meta form mapping and lead conversion UI
- Meta performance analytics with automated reporting
- Ad-level platform breakdown for attribution

**Import & Data Management**
- Import templates with custom field mapping
- AI-assisted CSV import with auto-match and mapping correction
- CSV content storage in DB with backdate flag support
- Cursor-based pagination for high-volume lists

**Workflow & Automation**
- Personal workflow scope with permission-based access control
- Workflow email provider resolution based on scope
- Zapier integration for inbound leads and outbound events
- Cancel match request workflow

**Appointments & Calendar**
- Zoom and Google Meet integration
- Webhook registry for appointment integrations

**AI & Analytics**
- Vertex AI WIF support
- Centralized AI prompts with output validation
- Normalized identity fields for search
- Monitoring endpoints and analytics improvements

**Observability & Infrastructure**
- Health probes and monitoring webhook infrastructure
- GCP Cloud Run deployment with Cloud Build 2nd gen triggers
- Redis pub/sub backplane for WebSocket
- Monitoring alerts, billing budgets, and weekly cost reports

### Bug Fixes

- Stabilized import routing and hardened preview/approval responses
- Fixed org-scoped status change lookup and storage rollback
- Resolved sidebar navigation and org context issues
- TypeScript compatibility for Next.js 15+ params/searchParams
- MFA flow refinements and session persistence fixes

---

## [0.41.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.40.0...surrogacy-crm-platform-v0.41.0) (2026-01-28)

### Breaking Changes

- Full rename of Cases entity to Surrogates across the stack

### Features

- Multi-tenant subdomain routing with org resolution
- Duo MFA integration with TOTP fallback and platform admin reset
- Resend platform email service with webhook handling
- Import templates with custom field mapping
- Health probes and GCP Cloud Run deployment
- Surrogate journey timeline with featured images and PDF export
- Zoom and Google Meet integration for appointments

---

## [0.40.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.39.0...surrogacy-crm-platform-v0.40.0) (2026-01-28)

- Health probes and monitoring webhook infrastructure

---

## [0.38.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.37.0...surrogacy-crm-platform-v0.38.0) (2026-01-27)

- Webhook registry appointment integrations
- Next.js 15+ compatibility updates

---

## [0.37.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.36.0...surrogacy-crm-platform-v0.37.0) (2026-01-26)

- Personal workflow scope with permission-based access control
- Workflow email provider resolution based on scope

---

## [0.36.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.35.0...surrogacy-crm-platform-v0.36.0) (2026-01-26)

- Import templates and custom fields support
- Attachment scanning service (ClamAV)

---

## [0.35.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.34.0...surrogacy-crm-platform-v0.35.0) (2026-01-26)

- Resend configuration API and webhooks
- System email template management UI

---

## [0.34.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.33.0...surrogacy-crm-platform-v0.34.0) (2026-01-25)

- Organization deletion with restore capability
- Platform admin email service

---

## [0.33.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.32.0...surrogacy-crm-platform-v0.33.0) (2026-01-24)

- Duo MFA initiation and platform MFA management
- Org context in invite acceptance flow

---

## [0.32.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.31.0...surrogacy-crm-platform-v0.32.0) (2026-01-24)

- Multi-tenant subdomain infrastructure
- Public org resolution and slug management APIs

---

## [0.31.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.30.0...surrogacy-crm-platform-v0.31.0) (2026-01-22)

- Ops subdomain support with dedicated routing
- Database migration checks in readiness probes

---

## [0.30.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.29.0...surrogacy-crm-platform-v0.30.0) (2026-01-21)

- GCP Cloud Run deployment infrastructure
- Configurable DB connection pooling and Redis client

---

## [0.29.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.28.0...surrogacy-crm-platform-v0.29.0) (2026-01-20)

- Security hardening and ops readiness for launch
- Double-submit CSRF token pattern

---

## [0.28.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.27.0...surrogacy-crm-platform-v0.28.0) (2026-01-18)

- Redis pub/sub backplane for WebSocket
- Monitoring alerts, billing budgets, and weekly cost reports

---

## [0.27.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.26.0...surrogacy-crm-platform-v0.27.0) (2026-01-17)

- Enhanced surrogate import with AI mapping and file hashing
- CSV import backdating support

---

## [0.26.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.25.0...surrogacy-crm-platform-v0.26.0) (2026-01-16)

- Zapier integration for inbound leads and outbound events
- Cancel match request workflow

---

## [0.25.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.24.0...surrogacy-crm-platform-v0.25.0) (2026-01-15)

- Zoom and Google Meet integration for appointments
- Journey timeline with featured images and PDF export

---

## [0.24.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.23.0...surrogacy-crm-platform-v0.24.0) (2026-01-14)

- AI assistant privacy and access controls
- Compliance service with activity tracking

---

## [0.23.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.22.0...surrogacy-crm-platform-v0.23.0) (2026-01-12)

- Surrogate journey timeline
- Tab navigation and activity timeline

---

## [0.22.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.21.0...surrogacy-crm-platform-v0.22.0) (2026-01-11)

- 'Run Now' support for surrogate imports
- Welcome page for new users

---

## [0.21.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.20.0...surrogacy-crm-platform-v0.21.0) (2026-01-10)

- Portal domain support
- Session management page

---

## [0.20.0](https://github.com/Chasonnnn/GenAI-assited-CRM-Tool/compare/surrogacy-crm-platform-v0.19.2...surrogacy-crm-platform-v0.20.0) (2026-01-09)

- Error boundaries and not-found pages
- Rate limit handling in API client

---

## Pre-Release History (2025-12 - 2026-01)

### [2026-01-05] Workflow Approval System
- Human-in-the-loop approvals with 48 business hours timeout
- Business hours calculator with timezone support
- Email signature enhancement with 5 templates
- Team performance report with per-user conversion funnel analytics
- AI assistant analytics tools with dynamic function calling

### [2026-01-04] Interview Tab
- Interview recording and transcription support
- AI-powered interview summaries

### [2026-01-03] Contact Attempts & Security
- Contact attempts tracking with automated reminders
- Security headers middleware

### [2025-12-31] Profile & Access
- Profile card enhancement with inline editing, sync, hidden fields, and PDF export
- Intake specialist view access for post-approval cases (read-only)

### [2025-12-29] Form Builder & Search
- Complete form builder backend with JSON schema structure
- Token-based secure public form submissions
- Global search command (Cmd+K / Ctrl+K)
- GCP Cloud Monitoring integration

### [2025-12-27] RBAC & Calendar
- Calendar push (two-way sync with Google Calendar)
- Advanced full-text search with PostgreSQL tsvector
- RBAC standardization with centralized ResourcePolicy definitions

### [2025-12-26] MFA & Calendar Tasks
- Multi-factor authentication with TOTP and Duo Web SDK
- Calendar tasks integration
