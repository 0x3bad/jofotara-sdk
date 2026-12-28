# Verification — v0.3.0 candidate

Executed locally on 2026-12-28. No credentials or requests to the government endpoint.

| Area | Result |
|---|---|
| Python 3.12 | 58 unittest tests passed; includes 648 combinations of 36 profile codes × 18 currencies, XML rules, loopback, returns, duplicate tests, synthetic local XSD |
| Node 24 | 12 tests passed; native builder output independently checked against Python validator for 648 profile/currency combinations; local client and guard tests |
| PHP | Source and tests authored; PHP/Composer unavailable, not executed |
| Go | Source and tests authored; Go compiler unavailable, not executed |
| .NET | Source and console tests authored; .NET unavailable, not executed |
| TypeScript | Type declarations authored; tsc unavailable |
| Official XSD | Not available; no official schema verification performed |
| Government API | Not contacted; no official acceptance or test invoice submission |

70 executed test cases total, with matrix cases inside individual tests. Matrix results establish consistency with our own implemented validator, not legality or government acceptance. Follow the current GitHub Actions results for runtime checks not executed locally. No official certification; no registry publication. See SECURITY-TESTING.md for security controls.

## العربية
نجح 58 اختباراً في Python و12 في Node. اختبار التوليفات داخل الاختبارات يثبت التوافق مع مدققنا لا الحكومة. اختبارات PHP وGo و.NET غير منفذة بسبب غياب المترجمات؛ وTypeScript لم يفحص بالمترجم. اختبار XSD المتاح استخدم مخططاً اصطناعياً فقط.
