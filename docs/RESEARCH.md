# Ecosystem review / دراسة المكتبات

Search date: 2026-12-28. Method: GitHub repository searches for "jofotara" and "jofatora" (31 + 2 matches at retrieval), public web searches targeting Packagist, npm, and the official ISTD documentation. Inspected available README excerpts for core SDKs, related examples and duplicates. Search results are not guaranteed exhaustive, and registry versions/downloads can change. Claims below are repository descriptions, not verified production acceptance or independent performance measurements. No third-party implementation code was copied into this SDK.

## Main alternatives

| Project | Language / distribution | Advertised scope | Assessment |
|---|---|---|---|
| [jafar-albadarneh/jofotara](https://github.com/jafar-albadarneh/jofotara) · [Packagist](https://packagist.org/packages/jafar-albadarneh/jofotara) | PHP, MIT, Composer | Broad builder, validation, multiple invoice types, automatic totals | Direct established competitor; Packagist snapshot listed 1.0, PHP ^8.3, cURL, 3,573 installs, 24 stars. README includes unit tests. Not evidence all profiles were live verified. |
| [balwahidi/jofotara-kit](https://github.com/balwahidi/jofotara-kit) · [npm](https://www.npmjs.com/package/jofotara-kit) | TypeScript, npm, MIT | Builder, validator, mock server, safe submission, bilingual docs | Strong offline tooling; npm profile showed 0.4.0. Existing competitor already offers mock testing. Consider interoperability, not duplication. |
| [malik7mb7/jofotara-kit](https://github.com/malik7mb7/jofotara-kit) | PHP, JS, Python; source checkout | Exact decimal arithmetic, offline fake server, experimental WooCommerce | Strong close competitor; README states not registry-published or live tested, excludes some profiles. |
| [AbdAlrahmanAlQaroot/jofotara-go](https://github.com/AbdAlrahmanAlQaroot/jofotara-go) | Go | UBL builder, returns, mock server | Early/unreleased, guide v1.5, no live verification claimed. |
| [sham-devs/EFatoraJo](https://github.com/sham-devs/EFatoraJo) | .NET / NuGet, MIT | Typed models, async API, multi-currency, bilingual docs | Relevant for ERP and desktop POS; not direct PHP alternative. |
| [jafar-albadarneh/jofotara-sdk-node](https://github.com/jafar-albadarneh/jofotara-sdk-node) | Node repository | README unavailable (404) | Existence verified, features and npm release unverified. |
| [NBrain-Studio/nbrain-jofotara-levant-einvoice](https://github.com/NBrain-Studio/nbrain-jofotara-levant-einvoice) | Python/CLI | Jordan plus multi-country VAT arithmetic | README claims Jordan submission envelope. Not an independent validation. |
| [NBrain-Studio/nbrain-mena-einvoice-php](https://github.com/NBrain-Studio/nbrain-mena-einvoice-php) | PHP | Regional tax helpers and integer arithmetic | README lists Jordan VAT but full Jordan-specific clearance capability and registry listing unverified. |
| [Heratics/JoFotaraGuidLinesAndNotes](https://github.com/Heratics/JoFotaraGuidLinesAndNotes) | Rust examples/XML | Community implementation notes and sample profiles | Reference, not full SDK. |
| [SamiHajbi/ERPNEXT-JORDAN-E-Invoicing](https://github.com/SamiHajbi/ERPNEXT-JORDAN-E-Invoicing) | ERPNext | Multi-company integration | Application-specific; archived Sept 2026. |
| [malikqattoum/jofotara-invoicing-and-connector-system-ISTD](https://github.com/malikqattoum/jofotara-invoicing-and-connector-system-ISTD) | Laravel app | POS and ERP integration | Full application rather than reusable PHP SDK. |
| [Zaid-Mone/JoFotara_Integration](https://github.com/Zaid-Mone/JoFotara_Integration) | ASP.NET Core example | XML/Base64 API | Example HTTP integration; not a package. |
| [visioncoreteam/Jofotara-E-Invoicing---Jordan](https://github.com/visioncoreteam/Jofotara-E-Invoicing---Jordan) | Manager.io integration | Integration app | App rather than SDK. |

## Other matches screened

GitHub also returned the following. Names and README similarities were reviewed when available; non-SDK and duplicate candidates are not counted as distinct mature libraries:
- msaifi255/jofotara, soofdev/jofotara, aliultra/jofotara, DevLakes/JoFotara: README mirrors the Jafar project; independent capabilities unverified.
- hamzajuwaihan/jofotara_integration: README looks like the ASP.NET integration example.
- aboameen22/National-E-invoicing-System-JoFotara: documentation collection.
- montserZalloum/jofotara_integration: README unavailable.
- moayadalqam2019-byte/grams-jofotara-releases, a7madmukk-bot/loyverse-jofotara, WPPlugins/fawtara-sync-for-jofotara-and-woocommerce, rawaerp/jordan-jofotara-pos-integration-guide: integration/release/guide candidates, not independently audited.
- The remaining search matches were related ERP/POS, regional libraries, finance datasets/specs or incidental mentions: rawaerp/rawaerp.github.io, NBrain-Studio/dbt-nbrain-mena-finance, basel29896-ctrl/liquor-store-pos, NBrain-Studio/nbrain-mena-graphql-asyncapi-specs, rawaerp/jordan-restaurant-pos-benchmark, NBrain-Studio/nbrain-agent-skills, NBrain-Studio/nbrain-mena-einvoice-dotnet, NBrain-Studio/nbrain-mena-einvoice-rs, and erpnext_jordan_invoicing (owner unconfirmed).

Packagist web searches identified the established Jafar package; npm identified jofotara-kit. A direct complete registry API enumeration was not available in this environment. New, unindexed, differently named, private or unpublished packages may exist.

## Differentiation strategy

A new SDK is not the first Jordanian one, and safety/decimal arithmetic are not unique in the whole ecosystem. Compete on:
- PHP-native immutable typed inputs and precise decimal strings (BCMath).
- Explicit separation between offline mock and actual production submission; mock cannot report actual acceptance.
- Minimal dependency surface, inspectable XML and explicit limitations.
- Bilingual examples tailored to Jordanian POS and Laravel developers.
- Test corpus traceable to the current guide, optional trusted-local XSD validation and interoperability with other community tooling.

The established alternatives have broader functionality in some areas. Do not advertise superiority without evidence. Consider collaboration after independent review; the useful goal is community adoption and reliability, not simply a new package name.

## ملخص عربي

يوجد بالفعل منافس PHP ناضج نسبياً وحزمة TypeScript للمحاكاة المحلية، وكذلك مشروع متعدد اللغات حديث. لذلك لا ندّعي أن المشروع الأول أو الأفضل. فرص التميز: بساطة PHP، العزل الآمن، الدقة الحسابية، توثيق عربي واضح، ومراجعة الاختبارات على الدليل الرسمي. البحث شامل بقدر المصادر المفهرسة المتاحة وليس ضماناً بحصر كل المستودعات.
