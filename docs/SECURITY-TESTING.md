# Security review and regression tests / الاختبارات الأمنية

Threat model: malicious XML, untrusted responses, malformed credentials, untrusted simulator traffic, accidental credential disclosure and misuse of live submission. All test invoices and credentials are synthetic. No production endpoint contact.

## Controls and evidence
- Reject DTD/entities, invalid UTF-8, oversized XML and excessive nesting in Python; optional XSD parsing disables entities and network access. PHP, Go and .NET also check UBL root; Node's transport only screens unsafe/oversized XML, so run the separate validator before real use.
- Fixed production endpoint, explicit live authorization, no redirects or automated retries. PHP/Python/Go/.NET explicitly disable ambient HTTP proxy settings.
- Loopback-only simulator: strict host and origin, JSON body limits, reject ambiguous content length and transfer encoding, mock credentials, no invoice forwarding.
- Local/mock status, explicit unofficial flags and known mock QR never qualify as real acceptance.
- Redact credential debug output; block PHP/Python serialization. Never log or publish secrets or response payloads.
- Bounded response size and network timeouts. Host applications must enforce authentication, tenant isolation, durable storage, audit trails and request limits.

Executed 58 Python tests and 12 Node tests locally. This includes 13 newly added security regressions; also includes previous security tests. PHP, Go and .NET tests also passed in GitHub Actions, as did TypeScript and all three security jobs. npm audit and pip-audit reported no known vulnerabilities; Composer had no package dependencies to audit. See [verification evidence](VERIFICATION.md).

Not tested: government acceptance, professional penetration testing, real endpoint TLS operation, production traffic load, full official schema conformance. No claim of a complete security audit.

## العربية
تختبر المجموعة حقن XML والكيانات الخارجية، حقن ترويسات الاعتماد، تجاوز أحجام البيانات، رفض الاستجابات المزيفة، وعزل المحاكي. لم يجرِ إرسال أي فاتورة حقيقية ولم تُستخدم مفاتيح حكومية. يجب إجراء مراجعة أمنية مستقلة قبل استخدام النظام في الإنتاج.
