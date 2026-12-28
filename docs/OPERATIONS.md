# Host application integration (Laravel, ERP, POS)

Use the SDK server-side only. Do not send invoices directly from React Native or a browser. One credential pair and income source per authorized device/tenant. Encrypt secrets and restrict access to invoice data.

## Durable outbox

Recommended database fields:
- tenant_id, invoice_id, invoice_uuid, counter, status, attempts, last_attempt_at
- immutable xml payload and SHA-256 hash; response payload and government IDs
- encrypted QR/signed invoice, created/updated timestamps

Use unique constraints on (tenant_id, invoice_id, invoice_uuid) and the counter sequence applicable to the device. Allocate counter and invoice UUID inside the same database transaction as the sale and outbox creation. Never use a newly generated UUID for an attempted resend. Store only synthetic data in development databases.

A Laravel job should lock the relevant outbox row (or acquire a tenant/invoice mutex), read the previously persisted XML, and invoke the live client only if production is enabled and the business record is authorized. Do not auto-retry blindly. Example pseudocode (not a drop-in runnable program):

```text
lock invoice attempt; ensure not already accepted
if not explicitly live-enabled: return without submitting
read persisted XML and verify SHA-256
try submit same XML once
if accepted: store identifiers, QR, signed invoice; set accepted
if NOT_SUBMITTED: store errors; set rejected, review manually
otherwise: set unknown; reconcile in government portal
if transport exception: set unknown; reconcile before retry
release lock
```

For duplicate responses, compare the record reference to the intended document in the official portal. Do not mark an ambiguous timeout as a definitive failure. Use the official portal and Sanad verification for an actual accepted invoice. The SDK does not generate government QR data. Never print or treat a mock QR as genuine.

## Production gates

- Tests on PHP versions targeted by the deployment.
- Independent UBL XSD and Jordan profile checks.
- Accountant review of rates, exemptions, returns and scope.
- Confirm account credentials and taxpayer type with ISTD.
- Test with an authorized account only under agreed procedures, on genuine transactions; do not create fake fiscal invoices.
- Keep audit trails, access controls, secure retention and incident response.

## Multi-company

No global static credentials or mutable shared configuration. Instantiate a production client per tenant and device. The SDK is stateless and does not enforce database-level uniqueness, cumulative return quantity or the invoice counter policy itself.
