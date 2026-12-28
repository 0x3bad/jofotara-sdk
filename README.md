<p align="center">
  <img src="images/cover.png" alt="JoFotara SDK — One Invoice. Five SDKs." width="100%">
</p>

<h1 align="center">JoFotara SDK</h1>

<p align="center">
  <strong>Build, validate, and test Jordanian electronic invoices without touching the government system.</strong><br>
  One open-source toolkit. Five native SDKs. An offline-first workflow.
</p>

<p align="center">
  <strong>v1.0.0</strong> &nbsp; · &nbsp; MIT License &nbsp; · &nbsp; Independent / unofficial
</p>

<p align="center">
  <a href="#quick-start"><strong>Get started</strong></a> &nbsp; · &nbsp;
  <a href="#sdk-languages"><strong>Choose your SDK</strong></a> &nbsp; · &nbsp;
  <a href="#security--verification"><strong>Security &amp; verification</strong></a>
</p>

<p align="center">
  <a href="https://github.com/0x3bad/jofotara-sdk/actions/workflows/ci.yml"><img alt="PHP CI" src="https://github.com/0x3bad/jofotara-sdk/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/0x3bad/jofotara-sdk/actions/workflows/devkit.yml"><img alt="SDK CI" src="https://github.com/0x3bad/jofotara-sdk/actions/workflows/devkit.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/0x3bad/jofotara-sdk/actions/workflows/security.yml"><img alt="Security CI" src="https://github.com/0x3bad/jofotara-sdk/actions/workflows/security.yml/badge.svg?branch=main"></a><br>
  <a href="https://github.com/0x3bad/jofotara-sdk/actions/workflows/fuzz.yml"><img alt="Continuous fuzzing" src="https://github.com/0x3bad/jofotara-sdk/actions/workflows/fuzz.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/0x3bad/jofotara-sdk/actions/workflows/codeql.yml"><img alt="CodeQL" src="https://github.com/0x3bad/jofotara-sdk/actions/workflows/codeql.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/0x3bad/jofotara-sdk/actions/workflows/supply-chain.yml"><img alt="Supply chain security" src="https://github.com/0x3bad/jofotara-sdk/actions/workflows/supply-chain.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <strong>Engineering by Zaid Al Taleb</strong><br>
  <a href="https://github.com/0x3bad">GitHub</a> &nbsp; · &nbsp;
  <a href="https://www.instagram.com/1337_3bad/">Instagram</a>
</p>

> [!IMPORTANT]
> JoFotara SDK is an independent project, not an official ISTD product. Version 1.0.0 identifies the source version, not government certification. Government XSD validation and independent compliance review are still required before production. Registry publication and release tags have not yet been completed.

## Why JoFotara SDK?

An invoice is not just XML. Its totals, tax profile, identifiers and submission outcome must agree. This toolkit brings that logic into reusable, inspectable code for developers building Jordanian POS, ERP and accounting systems.

- Native invoice builders in PHP, Python, JavaScript/TypeScript, Go and C#.
- Precise decimal calculations for totals, discounts, sales tax and special tax.
- Invoice and credit-note generation; modeled support for 36 profile codes and 18 currencies.
- Local XML validation and a loopback-only submission simulator.
- Explicit opt-in production clients with bounded requests, no automatic retries and safeguards against confusing mock responses with official acceptance.
- Open-source security testing and a continuous CI pipeline.

## Quick start

Clone the repository and generate a synthetic invoice without government credentials.

```sh
git clone https://github.com/0x3bad/jofotara-sdk.git
cd jofotara-sdk
python -m pip install ./python
jofotara build examples/devkit/invoice.json > invoice.xml
jofotara validate invoice.xml
```

The validator checks the implemented profile rules and arithmetic. It does not establish government acceptance. For optional XSD validation, install `./python[xsd]` and pass a trusted local UBL schema with `--xsd`.

### Try the local simulator

```sh
jofotara serve --port 8765
```

The simulator listens on `127.0.0.1` and never forwards invoices. Its mock references and QR values are not valid government identifiers. [Offline tooling guide](docs/DEVKIT.md)

## SDK languages

| SDK | Supported runtime | Source / usage |
| --- | --- | --- |
| PHP | 8.2+ | [src/](src) · [Offline example](examples/offline.php) |
| Python | 3.11+ | [python/](python) · [CLI guide](docs/DEVKIT.md) |
| JavaScript / TypeScript | Node 20+ | [node/](node) · [Usage](node/README.md) |
| Go | 1.22+ | [go/](go) · [Usage](go/README.md) |
| C# / .NET | .NET 8+ | [dotnet/](dotnet) · [Usage](dotnet/README.md) |

### PHP

```sh
composer install
composer test
php examples/offline.php
```

Requires DOM, BCMath, cURL and ctype. The example uses an in-process mock; no real submission takes place.

### JavaScript / TypeScript

```js
import { buildInvoice } from './node/index.mjs';
import { readFileSync } from 'node:fs';

const invoice = JSON.parse(
  readFileSync('examples/devkit/invoice.json', 'utf8')
);
console.log(buildInvoice(invoice));
```

The native builder is independent of Python. Install the Python SDK for the cross-language tests and simulator.

### Go and C#

```sh
python -m pip install ./python
(cd go && go test ./...)
dotnet run --project dotnet/JoFotaraSdk.Tests/JoFotaraSdk.Tests.csproj
```

Each SDK has its own native builder and explicit production client. See the language-specific documentation for examples.

## From transaction to invoice

```text
Synthetic invoice data
        |
        v
Native SDK  -->  UBL invoice XML
                        |
                        v
                 Local validation
                        |
                        v
                Local simulation
```

Live submission is a separate, opt-in operation and is **never used by tests**. A real integration needs authorized credentials, official profile review, durable accounting records, tenant isolation and reconciliation.

## Security & verification

- Tests for XML entity handling, malformed input, forged responses, credential handling, arithmetic manipulation and duplicate simulation.
- Coverage-guided Go fuzzing, deterministic Python and Node fuzzing, and PHP/.NET property tests.
- CodeQL, Semgrep, Trivy, Gitleaks, OpenSSF Scorecard, dependency audits and Dependabot.
- Pinned CI action references and restricted workflow permissions.

See the [current CI runs](https://github.com/0x3bad/jofotara-sdk/actions) for actual results. Successful execution of a scanner does not mean the code is free of vulnerabilities; review alerts and release gates.

[Security testing](docs/SECURITY-TESTING.md) · [Threat model and roadmap](docs/SECURITY-ROADMAP.md) · [Report a vulnerability](SECURITY.md)

## Documentation

| Guide | Description |
| --- | --- |
| [Specification](docs/SPEC.md) | Implemented rules, reference sources and limitations |
| [Verification](docs/VERIFICATION.md) | Recorded test evidence |
| [Operational guidance](docs/OPERATIONS.md) | Safe handling of production submissions and outcomes |
| [Ecosystem research](docs/RESEARCH.md) | Review of alternative libraries |
| [Release gates](docs/RELEASE.md) | Verification required before distribution |

## Contributing

Contributions, fixes and security reviews are welcome. Use synthetic fixtures only, run the offline tests and avoid including taxpayer data or credentials. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Released under the [MIT License](LICENSE).
