# Security and operational boundaries

These packages provide bounded technical capabilities. The consuming application owns user/tenant authorization, secrets, persistence, schema rollout, recovery, retention and deployment policy.

- Authenticate and authorize before selecting a file key, database row, idempotency scope or stored response. Identifiers and prefixes are not permission checks.
- Keep secrets outside source and static site assets. Do not log tokens, connection strings, raw provider responses, plaintext payloads or credential-bearing URLs.
- Bound ingress, rows, archive expansion, generated output and concurrent work. Per-operation limits do not guarantee fixed process memory use.
- Respect borrowed stream lifetimes. Keep streams and buffers alive until awaited operations finish, and close readers before deleting files.
- Treat a failed or canceled dispatched write/send as potentially committed or accepted. Reconcile uncertain outcomes before repeating the operation.
- Preserve historical keys, ciphertext recovery proofs and records subject to retention/legal hold. Cleanup changes replay and recovery behavior.
- Use normal TLS validation, approved credential authority, private filesystem ACLs and explicit container provisioning. Check existing resource permissions separately.
- Keep required durable audit independent of nondurable forwarding queues. Provider acknowledgment is not inbox, device or SIEM ingestion evidence.

## Report an issue

Use the [documentation issue tracker](https://github.com/waseem852/MWTech.Documentation/issues) for public documentation defects. Describe the package/version and a minimal synthetic reproduction. Do not include secrets, customer data or sensitive infrastructure details in a public issue. For a sensitive package concern, use the package's verified NuGet contact route to request private coordination.

Compilation and safe local demonstrations are described in the [qualification summary](assurance/MWD-D01/05-snippet-qualification.json). They do not establish universal provider compatibility, production readiness or compliance certification.