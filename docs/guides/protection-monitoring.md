# Protection and security monitoring

`MWTech.DataProtection` 0.2.0 and `MWTech.SecurityMonitoring` 0.2.0 are independent reference libraries with their own dependencies and licenses. They are not mandatory dependencies for unrelated helper packages.

[!code-csharp[](../../samples/Integrations/ProtectionAndMonitoring.cs)]

These methods were compiled against exact public distributions. They were not executed with production keys, a hosted service or a collector.

## Persisted data protection

Open only an operator-provisioned, trusted configuration with its approved active key, complete historical inventory, stable installation identity and required private wrapping certificates. Ordinary application startup must not create or rotate keys. Protect the key directory and certificate custody independently from the data store.

Use a stable explicit purpose and trusted canonical tenant/record context. Reconstruct the exact same context for reading. Application authorization must happen before protection or decryption; encryption does not grant access. Plaintext exists in application memory. Do not use plaintext fallback when decryption fails.

The default plaintext limit is 65,536 bytes. A larger explicit payload policy requires all readers and storage to support it before larger writes. Per-operation bounds are not a concurrency or process-memory budget. Historical keys/certificates and independent synthetic recovery proofs must remain available; a current round trip does not prove old data can be recovered.

Rotation does not re-encrypt old rows. Coordinate all writers, authority changes, backups and restarts. Restore and verify representative historical ciphertext before accepting recovery. The optional EF companion's column policy is separate; this guide's example does not configure EF conversion or migrate stored values.

## Security event forwarding

Register the library once in the application's host and publish only after hosted services start. Persist required business/security audit independently before optional forwarding. Allowlist safe event fields; do not send arbitrary headers, request bodies, secrets or sensitive entity payloads. A tenant/actor field describes an event and is not authorization evidence.

Inspect every destination result. `Buffered` means queue admission. A file flush, HTTP acknowledgment or Syslog socket write establishes its own stage, not SIEM indexing or alerting. Queues are nondurable: crash, saturation and shutdown can lose events; ambiguous outcomes and retries can duplicate delivery. There is no exactly-once or durable-outbox guarantee.

Managed mode is opt-in and process-local. The consuming application owns persistent desired state, authorization/MFA, credential encryption and reconciliation. A runtime emergency disable must be persisted by the host if it should survive restart. Native TLS trust, revocation infrastructure, egress and protected file storage require deployment qualification. Drain/shutdown cancellation is cooperative.

Live key recovery, hosted behavior, PKI and external collector ingestion were not qualified by these documentation samples.