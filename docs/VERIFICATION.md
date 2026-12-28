# Verification — v0.3.0

2026-12-28: locally executed 58 Python tests and 12 Node tests. All GitHub Actions workflows also passed on source commit `b890eab73a863068308b974b132e183863bebc1d`.

| Area | Verified result |
|---|---|
| Python 3.11, 3.12, 3.13 | 58 tests per version; 648 profile/currency combinations |
| Node.js 22 | 12 tests; 648 cross-language XML cases; TypeScript declaration check |
| PHP 8.2, 8.3, 8.4, 8.5 | 38 tests per version; Composer validation, lint and offline example |
| Go 1.22 | Offline tests and go vet passed, including 648 combinations |
| .NET 8 | Offline assertions including 648 combinations; pack succeeded |
| Security regression and dependency workflows | All 3 jobs passed; npm and pip audits found no known vulnerabilities, Composer has no package dependencies to audit |
| Official XSD | Not available; synthetic local schema only |
| Government API | Not contacted; no official acceptance or test invoice submission |

CI evidence: [PHP](https://github.com/0x3bad/jofotara-sdk/actions/runs/52285792427), [multi-language](https://github.com/0x3bad/jofotara-sdk/actions/runs/52285792455), [security](https://github.com/0x3bad/jofotara-sdk/actions/runs/52285792371).

70 local test cases; CI repeats tests on multiple runtime versions. Matrix cases establish consistency with the implemented validator, not legality or government acceptance. No official certification or package registry publication. A clean dependency audit does not prove the absence of flaws in SDK source.

## العربية
نجحت اختبارات اللغات الخمس وفحص TypeScript، وكذلك مجموعات الاختبار الأمني في GitHub Actions. لم يظهر تدقيق تبعيات npm وPython ثغرات معروفة؛ لا يوجد حزم Composer خارجية لتدقيقها. لم يتم استخدام مخطط حكومي رسمي أو إرسال فواتير اختبار إلى الحكومة.
