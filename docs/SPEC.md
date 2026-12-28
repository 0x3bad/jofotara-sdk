# Technical specification mapping / مطابقة المواصفات التقنية

Reviewed 2026-12-28. Primary source: ISTD Arabic technical linking guide v1.5, dated 2026-05-12 and approved 2026-05-14. Official source: [guides index](https://istd.gov.jo/AR/List/الادلة_الارشادية_لنظام_الفوترة_الوطني); [technical guide PDF](https://istd.gov.jo/ebv4.0/root_storage/ar/eb_list_page/الدليل_التقني_للربط_مع_نظام_الفوترة_الوطني.pdf); [linking procedures](https://www.istd.gov.jo/ebv4.0/root_storage/en/eb_list_page/procedure_manual_for_linking_to_the_jordanian_national_electronic_invoicing_system.pdf).

This document maps the implemented candidate to guide pages; it is not a substitute for the source or a certification. The guide contains examples and wording that must be interpreted with the account's actual tax profile.

| Guide pages | Rule | Implementation |
|---|---|---|
| 5–10, 95–96 | Device credentials; HTTPS POST, JSON with Base64 XML | Credentials, Client, CurlTransport |
| 11–22 | Income document, no tax totals | InvoiceType::Income, XmlBuilder |
| 23–31 | Return of income document | ReturnReference |
| 32–44 | General sales invoice | Line, XmlBuilder |
| 45–56 | General sales return | ReturnReference |
| 57–71 | Special sales invoice | Line.specialTax, VAT base includes special tax |
| 72–84 | Special sales return | ReturnReference |
| 85–94 | Consumer price profile | Consumer-price field and arithmetic implemented; independent review pending |
| 97–102 | Business result, errors and formatting | SubmissionResult, XML namespaces |
| 103–107 | Persistence, repeat submission and verification | Host outbox guidance; no auto-retry or fake approval |

## Identifiers and monetary model

Invoice codes: first digit 0 = local; digits 1–5 model other scopes in the guide; second digit 1 = cash, 2 = receivable; third digit 1 = income, 2 = general sales, 3 = special sales. Document code 388 = new invoice, 381 = return. A return retains the original type, payment and currency; the caller must enforce this with the original record. The new return has its own ID and UUID.

The XML currency header supports JOD, USD, EUR, SAR, AED, OMR, GBP, QAR, KWD, BHD, AUD, CAD, JPY, CHF, TRY, SYP, EGP, SEK. Monetary element attribute is JO in the government examples; the SDK intentionally follows this profile rather than generic ISO currency formatting. Invoice date is YYYY-MM-DD; ICV begins at 1 and is supplied by the host system. Line IDs are sequential and unique per invoice.

For line quantity q, unit price p, line discount d, special tax s, general percentage r:
- Gross = q × p
- Net = gross − d
- General tax = (net + s) × r / 100; s is zero for general sales. If consumer price exceeds unit price, substitute quantity × consumer price for net in the tax base. The special-tax consumer-price example appears inconsistent with the stated formula; the implementation follows the formula, pending independent review.
- Payable = net + s + general tax.
- Header gross = sum gross, allowance = sum d, header tax = sum general tax only, payable = sum line payable.
- The guide treats TaxExclusiveAmount as the pre-discount gross; do not substitute the usual post-discount convention.
- Income lines do not include a TaxTotal.
- Amounts are processed at nine decimals with half-up rounding at multiplication and percentage calculations; strict local validation requires exact calculated amounts at nine decimals; any government-specific rounding tolerance requires independent confirmation.
- General taxes: 0, 1, 2, 3, 4, 5, 7, 8, 10, 16 percent. Category S for a positive rate, Z for exempt and O for zero-rated as shown in the guide. The taxpayer determines the actual category/rate.
- Special tax is already calculated by the accounting system. The special tax subtotal uses OTH; the VAT subtotal uses VAT.
- Cash above JOD 10,000 and receivable invoices require a buyer name. As a conservative unverified rule, foreign-currency new invoices require buyer information regardless of amount; scope 2 requires buyer TN. Nonlocal scopes currently require zero general tax. The return profile uses fixed customer shell according to examples. Optional buyer identifiers and governorate codes are supported; tax-ID existence is not verified.
- XML escaping is provided by DOM. No external entity declarations are accepted by submitXml. No XSD schema files are bundled; optional Python XSD validation can use a trusted local schema, but official schema verification is a separate release gate.

## API and state

POST https://backend.jofotara.gov.jo/core/invoices/
Headers: Client-Id, Secret-Key, Content-Type: application/json.
Payload: {"invoice":"BASE64_XML"}.

HTTP status and business state are distinct. Treat SUBMITTED and ALREADY_SUBMITTED with HTTP 200 and a nonempty QR as reported acceptance; all mock results are explicitly simulated and accepted() is false. NOT_SUBMITTED, unknown statuses, missing QR and transport errors are not accepted. Invalid JSON or missing business state raises TransportException; reconcile before retry. Both EINV_SIGNED_INVOICE and the historical misspelling EINV_SINGED_INVOICE are recognized.

## Arabic summary

المرجع الأساسي هو الدليل الرسمي 1.5 (مايو 2026). تمثل النسخة ستة نطاقات و18 عملة؛ لا يعني ذلك أن كل التوليفات مصرح بها رسمياً. عند تجاوز سعر المستهلك سعر البيع، تستخدم الكمية مضروبة بسعر المستهلك أساساً للضريبة العامة قبل إضافة الضريبة الخاصة. يوجد مثال غير متسق مع صيغة الدليل؛ اعتمدنا الصيغة ولا ندّعي اعتمادها رسمياً. المجاميع مبنية على سعر قبل الضريبة وخصم للسطر وضريبة خاصة محسوبة مسبقاً ثم ضريبة عامة، مع تجنب الأرقام العائمة. المعرّف ورقم UUID والعداد يولدها أو يحفظها النظام المضيف، ولا تتولى المكتبة تخزينها. عند إعادة الإرسال يجب استخدام البيانات نفسها. لا يُعد اختبار المحاكاة إثبات اعتماد حكومي. يجب مراجعة XSD والقواعد الحكومية كاملة قبل تشغيل الإنتاج.
