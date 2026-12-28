# Security assurance and threat model — v0.3.1

All security testing is against synthetic local data or mocked responses. Do not test the ISTD government service or include real credentials/invoices.

## Evidence recorded locally
- 65 Python unit/regression tests, 12 Node tests.
- 20,000 deterministic Python and 20,000 Node mutation/property cases; no unexpected failure.
- Strict calculated total equality at nine decimal places, ambiguous XML containers rejected, same UUID or seller/invoice ID cannot be reused, cross-seller return rejected, concurrent duplicates produce only one initial simulated submission.
- A 2 MiB XML limit, bounded scalar values and monetary amounts. This is a conservative local profile; it is not a government certification.

## First scan remediation
Semgrep flagged stdlib XML imports in builder, simulator and validator. Parsing switched to defusedxml with DTD, entity and external resource access explicitly forbidden; one narrow builder-only exception documents that the stdlib is used solely for serialization, never parsing. Re-run CI to validate the change.

## Ongoing mechanisms
- CodeQL: Python, JavaScript/TypeScript, C#, Go and workflows (not PHP); alerts require review.
- Semgrep: error-severity source scan; secrets scan with Gitleaks; Trivy vulnerability/misconfiguration scanning.
- OpenSSF Scorecard with SARIF results, Dependabot weekly update configuration, PR dependency review.
- Pinned action commit IDs, minimal token permissions, no checkout credentials persisted, job timeouts.
- Continuous deterministic Python/Node fuzzing, native Go coverage-guided fuzzing, PHP/.NET arithmetic property tests; nightly extended runs.
- Coverage reporting (initial 70% gate; raise based on measured coverage, prioritizing security-critical branches).

## Remaining independent gates
- Review all scanner findings; a successful scanner invocation does not establish absence of alerts.
- Enable GitHub private vulnerability reporting, push protection, dependency graph and branch rules; require successful checks and an independent reviewer. Keep maintainer accounts protected by 2FA. These repository settings require explicit configuration by the owner.
- Map applicable OWASP ASVS 5.0 controls and OpenSSF OSPS Baseline requirements to evidence. Track exceptions; no conformance claim yet.
- Publish immutable, signed provenance/SBOMs using trusted publishing; SLSA Build L3 is a goal, not achieved.
- Independent manual review, authorized local penetration testing, further fuzz targets for C# and PHP, full official schema review before production.
- No third-party scanner can guarantee zero unknown vulnerabilities. Never publish sensitive findings in public issues.

## Scope limitations
The simulator is development-only. The Node native submission transport screens unsafe XML and bounds request/response size but does not implement full XML parsing; use the separate validator before any authorized production use. Real deployments must enforce user authentication, tenant isolation, persistent accounting state and rate limits. No developer website, integrations or MCP.
