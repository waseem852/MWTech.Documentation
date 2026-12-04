# Common.Helpers 2.0 migration

Version 2.0.0 removes the three public legacy writer paths: `CryptoService.Encrypt(string)`, `ICryptoService.Encrypt(string)` and the string `Encrypt(ICryptoService)` extension. Recompile all consumers. Previously compiled writers cannot be made compatible by replacing only the DLL; expect compile failure for source callers and possible missing-method failure for an incompatible deployed binary. No hidden adapter, obsolete writer, redirect or new encryption engine remains.

The package's [LICENSE.txt](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/license.html) grants scoped MIT terms for MWTech-owned source code and associated code documentation. [THIRD-PARTY-NOTICES.txt](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/third-party-notices.html) identifies separate component/artwork scope. Dependencies, framework components, artwork/logos/trademarks and other MWTech packages are not relicensed; optional `MWTech.DataProtection` 0.2.0 retains its Apache-2.0 terms.

## Historical values and reader registrations

Keep existing `CryptoService(SecurityConfiguration)`/`ICryptoService` registration, `Decrypt`, the string `Decrypt` extension, `ComputeSha256Hash`, `ToSha256Hex` and legacy `ToMd5Hash` use where persisted compatibility requires them. Namespaces and reader signatures remain unchanged. Keeping the reader type avoids unrelated registration/reader rewiring; its documented role is historical read only.

The configured `CryptoAESKey` remains **32 UTF-16 characters encoding to exactly 32 raw UTF-8 bytes**. Preserve the original bytes without trim, Unicode normalization, hex/Base64 decoding, derivation, truncation or padding. Construction rejects null configuration and invalid key length. A 32-character ASCII hex-looking value supplies its 32 ASCII bytes, not 16 decoded bytes. Key length is not entropy evidence. Never copy a real key into documentation, logs or tests.

The historical reader consumes Base64 of `16-byte IV || AES-CBC/PKCS7 ciphertext`. It preserves historical UTF-8 replacement decoding and SHA256/MD5 digest representations. Null/empty direct reader inputs pass through; null/whitespace string-extension inputs become empty. Base64 formatting whitespace is still accepted. Nonempty decoded envelopes require at least 32 bytes and a multiple-of-16 length; malformed Base64 throws FormatException, malformed length/padding throws CryptographicException. IV-only input rejects, while valid padded-empty ciphertext reads empty.

Successful legacy decryption is **not authenticity**. A deterministic synthetic test changes the first plaintext byte by modifying the IV and still decrypts. The reader has no tag, purpose, key identity or version. It remains for historical recovery, with host authorization, admission/concurrency limits and sanitized failure handling. The host must prevent untrusted mutation/reader exposure; response text alone does not eliminate CBC timing-oracle risk. No arbitrary default size cap is introduced that could strand stored values.

## Explicit new-write destination

The application can adopt published `MWTech.DataProtection` 0.2.0 as a separate optional dependency. Its actual published README/nuspec/API and synthetic executable behavior were checked; Common does not import it or implement its envelope. Its default plaintext limit is 65,536 UTF-8/binary bytes; larger policies are explicit and need storage/all-reader approval. Long-lived data needs complete key-ring/certificate/authority custody and deployed recovery qualification; a local roundtrip is insufficient.

Use existing administrator-provisioned `DataProtectionConfiguration` and trusted `ProtectionContext`. Ordinary runtime uses `DataProtectionService.Open(configuration)` and must not create keys, infer trusted historical IDs from untrusted ring files or silently rotate them. The administration example in the published package is not an application startup recipe. Load wrapping material through the host's established secret mechanism; do not store keys/passwords in source.

Store explicit application metadata, for example `legacy-cbc-v0` or `mwtech-dataprotection-0.2-mwdp-v1`, beside the unchanged protection API output. These are **application labels**, not package API constants or an automatic schema change. Bind a stable approved purpose and canonical trusted tenant/record/property context; authorization belongs to the host. The following application-owned example selects the persisted format explicitly:

```csharp
switch (format)
{
    case "legacy-cbc-v0": return legacy.Decrypt(value);
    case "mwtech-dataprotection-0.2-mwdp-v1":
        return protection.UnprotectString(value, trustedContext);
    default: throw new InvalidOperationException("Unsupported stored protection format.");
}
```

There is no catch/fallback branch. Destination authentication, context, malformed-input or unsupported-format failure stays a failure. Do not retry CBC, plaintext, alternate purposes or guessed keys. New writes explicitly call `protection.ProtectString(plaintext, trustedContext)` and store the destination label. The switch is consumer code, not a new Common reader abstraction.

## Rollout and rollback

1. Inventory actual writer/reader binaries, fields, ciphertext/key custody, empty values, maximum lengths, and failure exposure. Repository searches find only the retired Common forwarding path; external consumers are not proven absent.
2. Remove every old writer call, replacing required new writes with an explicitly approved destination call. Do not put another unauthenticated CBC writer into production as a workaround. Rebuild and deploy complete compatible application/package closures; v2 is not a drop-in writer binary replacement.
3. Provision the destination's stable installation ID, trusted active/complete historical IDs and private wrapping material; verify filesystem ACLs, independent backups and representative historical canaries after a real restore. Deploy explicit-format readers everywhere **before** destination writes.
4. Approve destination storage growth, plaintext/encoded limits and concurrency. Preserve an authorized recovery plan for old oversize data before reducing reader limits. Payload limits are not a total process memory budget.
5. Turn on destination writes through an explicit application release decision. This library update performs no backfill, data rewrite or rotation. Any later migration must separately authorize resumable transactions, concurrency checks, preserved original ciphertext/format, independent verification and sanitized progress.
6. After destination writes, rollback needs an explicit-format reader plus retained destination rings/private wrapping material/authority. Old CBC-only binaries cannot read destination data. Restoring old code alone cannot reverse new writes. A coherent pre-write database restore is a separate explicitly approved recovery action, with acknowledged loss/concurrency implications.

Read-only compatibility does not remove historical CBC integrity risk. Retain the exact legacy key/reader only for the approved historical lifetime. Retire the remaining historical reader only after independent inventory and recovery-lifetime approval.

## Evidence and limits

Applications own verification of historical data, migration, key recovery, deployment and cryptographic provenance. This guide does not establish production acceptance.
