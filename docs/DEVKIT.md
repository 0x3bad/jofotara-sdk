# Offline developer kit / أدوات التطوير المحلية

Run from repository root:
```sh
python -m pip install ./python
PYTHONPATH=python python -m jofotara_devkit.cli serve --port 8765
PYTHONPATH=python python -m jofotara_devkit.cli build examples/devkit/invoice.json
PYTHONPATH=python python -m jofotara_devkit.cli validate examples/devkit/invoice.xml
PYTHONPATH=python python -m jofotara_devkit.cli explain INVALID_XML
```

The simulator is a loopback-only HTTP service, not a website or official sandbox. Consult simulator.py for request routes. Node's DevKitClient wraps the simulator; the native builder is independent. Error explanations are local guidance, not an authoritative catalogue of all ISTD error codes. XSD validation is optional with a trusted local schema entry point and lxml; no network schema download. The simulator does not send anything to ISTD, and responses have simulated=true, official=false, accepted=false.

المحاكي يعمل محلياً فقط. لا يرسل أي فاتورة حكومية ولا يصدر QR صالحاً. المدقق يتحقق من بنية XML وقواعد الأعمال والحسابات التي تم نمذجتها، وليس بديلاً عن التحقق الرسمي. لا توجد واجهة مرئية أو MCP.
