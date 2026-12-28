# JoFotara SDK Suite

**v0.3.1 · MIT · Unofficial, independent project** — [العربية](README.ar.md)

Native PHP, Python, Node.js (with TypeScript declarations), Go and C# libraries for Jordan's national electronic invoicing system, plus an offline XML validator and a localhost simulation server. No government integration tests, official certification or production readiness are claimed. No framework integrations, developer portal or MCP.

[![PHP CI](https://github.com/0x3bad/jofotara-sdk/actions/workflows/ci.yml/badge.svg)](https://github.com/0x3bad/jofotara-sdk/actions/workflows/ci.yml) [![SDK CI](https://github.com/0x3bad/jofotara-sdk/actions/workflows/devkit.yml/badge.svg)](https://github.com/0x3bad/jofotara-sdk/actions/workflows/devkit.yml) [![Security CI](https://github.com/0x3bad/jofotara-sdk/actions/workflows/security.yml/badge.svg)](https://github.com/0x3bad/jofotara-sdk/actions/workflows/security.yml)

[![Fuzzing](https://github.com/0x3bad/jofotara-sdk/actions/workflows/fuzz.yml/badge.svg)](https://github.com/0x3bad/jofotara-sdk/actions/workflows/fuzz.yml) [![CodeQL](https://github.com/0x3bad/jofotara-sdk/actions/workflows/codeql.yml/badge.svg)](https://github.com/0x3bad/jofotara-sdk/actions/workflows/codeql.yml)

See [security assurance roadmap](docs/SECURITY-ROADMAP.md) for current evidence and limitations.

## Quick start (offline)

Clone/extract this repository. All inputs in examples are synthetic.

### PHP 8.2+
```sh
composer install
composer test
php examples/offline.php
```
PHP requires DOM, BCMath, cURL and ctype. The example uses MockTransport, never a live endpoint.

### Python 3.11+
```sh
python -m pip install ./python
PYTHONPATH=python python -m jofotara_devkit.cli build examples/devkit/invoice.json > invoice.xml
PYTHONPATH=python python -m jofotara_devkit.cli validate invoice.xml
PYTHONPATH=python python -m unittest discover -s python/tests -v
PYTHONPATH=python python -m jofotara_devkit.cli serve --port 8765
```
Optional schema validation: install the Python package with its xsd extra, then add `--xsd /path/to/trusted/UBL-Invoice-2.1.xsd`. No government XSD is bundled. The simulator binds to loopback and never forwards invoices.

### Node.js 20+ / TypeScript
```js
import { buildInvoice } from './node/index.mjs';
import { readFileSync } from 'node:fs';
const xml = buildInvoice(JSON.parse(readFileSync('examples/devkit/invoice.json','utf8')));
console.log(xml);
```
Native builder requires no Python service. DevKitClient can separately call the offline Python simulator. Run `cd node && npm test` (cross-language tests require Python).

### Go 1.22+ and .NET 8
```sh
(cd go && go test ./...)
dotnet run --project dotnet/JoFotaraSdk.Tests/JoFotaraSdk.Tests.csproj
```
See [Go](go/README.md) and [.NET](dotnet/README.md) for API examples. All five language implementations passed offline CI in 0.3.0; check current Actions results for 0.3.1.

## Coverage and limitations

Builders model six scope codes, cash/receivable, income/general/special sales, new documents and returns, and 18 listed currencies. These are supported modeled fields, not proof that each combination is permitted by ISTD or the taxpayer's registration. Fixed-point decimal math; automatic totals; consumer-price fields; XML escaping; explicit live opt-in. Some guide rules are ambiguous and must be confirmed. Retries, storage, account-specific tax determination and governmental acceptance are not implemented by the library.

All production submission clients require an explicit opt-in; never use them for testing. A simulated status or QR is never government approval. Review [technical specification](docs/SPEC.md), [verification](docs/VERIFICATION.md), [security testing](docs/SECURITY-TESTING.md), [offline tools](docs/DEVKIT.md), [operational guidance](docs/OPERATIONS.md), [research](docs/RESEARCH.md) and [release gates](docs/RELEASE.md).

## License
MIT. Contributions welcome; use synthetic fixtures only. See [CONTRIBUTING](CONTRIBUTING.md) and [SECURITY](SECURITY.md).
