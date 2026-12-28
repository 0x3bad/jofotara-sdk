# مكتبات JoFotara للفوترة الأردنية

**v0.3.1 — MIT — مشروع مستقل غير رسمي** | [English](README.md)

مكتبات PHP وPython وNode.js (مع تعريفات TypeScript) وGo وC#، ومدقق XML ومحاكي محلي بدون واجهة مرئية. الغرض تسهيل الربط لمنشآت الأردن ومطوري نقاط البيع، مع اختبار آمن دون مخاطبة النظام الحكومي. هذه نسخة تطوير مستقلة وليست معتمدة حكومياً.

نجحت جميع مجموعات اختبارات GitHub Actions للغات الخمس والفحص الأمني للإصدار 0.3.0. راجع نتائج الإصدار 0.3.1 الحالية. أضيفت اختبارات أمنية مستمرة؛ راجع [خطة الأمان](docs/SECURITY-ROADMAP.md). راجع [نتائج الاختبارات](docs/VERIFICATION.md).

## التشغيل المحلي

- PHP 8.2+ مع DOM وBCMath وcURL: شغّل `composer install` ثم `composer test` ثم `php examples/offline.php`.
- Python 3.11+: نفذ الأمر التالي من جذر المشروع لإنشاء XML تجريبي والتحقق منه.
```sh
python -m pip install ./python
PYTHONPATH=python python -m jofotara_devkit.cli build examples/devkit/invoice.json > invoice.xml
PYTHONPATH=python python -m jofotara_devkit.cli validate invoice.xml
PYTHONPATH=python python -m jofotara_devkit.cli serve
```
- Node.js 20+: استورد الدالة `buildInvoice` من `node/index.mjs` لإنشاء XML مستقلاً؛ الاختبار `cd node && npm test`.
- Go 1.22+: `cd go && go test ./...`
- C# / .NET 8: `dotnet run --project dotnet/JoFotaraSdk.Tests/JoFotaraSdk.Tests.csproj`

## النطاق

تمثيل 36 رمزاً للحالات من 6 نطاقات ونوعين للدفع و3 أنواع ضريبية، وإصدار الفواتير والمرتجعات و18 عملة مذكورة في الدليل. لا يعني ذلك أن جميع التوليفات مقبولة حكومياً. الحساب بالأرقام العشرية الدقيقة، وحقول سعر المستهلك، وتحويل XML، وتفسير أخطاء محلي بالعربية والإنجليزية. يلزم توفير XSD موثوق محلياً لاختبار المخطط.

لا ترسل بيانات أو فواتير اختبار للحكومة. الإرسال الحقيقي يتطلب موافقة صريحة في إعداد العميل وبيانات اعتماد حقيقية ومعاملة نظامية بعد مراجعة المواصفات والضرائب. لا تعتبر استجابة المحاكي قبولاً رسمياً.

- [المواصفات والقيود](docs/SPEC.md)
- [نتائج الاختبارات](docs/VERIFICATION.md)
- [الاختبارات الأمنية](docs/SECURITY-TESTING.md)
- [المحاكي والمدقق](docs/DEVKIT.md)
- [مراجعة المكتبات الأخرى](docs/RESEARCH.md)
- [التجهيز للنشر](docs/RELEASE.md)

التكاملات مع الأنظمة والأطر، MCP وواجهة المطورين مستبعدة من هذه النسخة. المكتبة مفتوحة المصدر بترخيص MIT.
