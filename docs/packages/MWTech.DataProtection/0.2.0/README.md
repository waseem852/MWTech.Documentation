# MWTech.DataProtection 0.2.0

Bounded persistent string/binary protection for net10.0 using isolated Microsoft Data Protection providers and certificate-protected filesystem keys. No EF, SQL Server or ASP.NET shared-framework requirement. Published version 0.2.0; applications must qualify custody, recovery and production environments separately.

Install `MWTech.DataProtection`. The optional `MWTech.DataProtection.EntityFrameworkCore` package adds explicit EF conversion; the application supplies its database provider.

## Provision, then run

An administrator supplies a private RSA wrapping certificate (at least 2048 bits), secure directory ACLs, stable installation GUID, approved active ID and complete historical inventory. PFX custody/passwords belong to the consumer's approved secret mechanism. This example loads existing artifacts without installing certificates into an OS store:

```csharp
using System.Security.Cryptography.X509Certificates;
using MWTech.DataProtection;

string Required(string name) => Environment.GetEnvironmentVariable(name)
    ?? throw new InvalidOperationException($"Missing {name}.");
using var certificate = X509CertificateLoader.LoadPkcs12FromFile(
    Required("MWTECH_WRAPPING_PFX"), Required("MWTECH_WRAPPING_PASSWORD"),
    X509KeyStorageFlags.EphemeralKeySet);
var directory = Path.GetFullPath(Required("MWTECH_KEY_DIRECTORY"));
var installation = Guid.Parse(Required("MWTECH_INSTALLATION_ID"));
// Explicit administration only: run once under an administrative write pause.
var key = KeyRingAdministration.CreateKey(directory, certificate,
    DateTimeOffset.UtcNow.AddMinutes(-1), DateTimeOffset.UtcNow.AddDays(90));
// Persist key/installation authority separately from the ring and database.
var configuration = new DataProtectionConfiguration(installation, directory,
    key, new[] { key }, new[] { certificate });
using var protection = DataProtectionService.Open(configuration);
var context = new ProtectionContext("customer.contact/v1", new byte[] { 1, 2, 3 });
var stored = protection.ProtectString("synthetic@example.invalid", context);
var plaintext = protection.UnprotectString(stored, context);
var bytes = protection.UnprotectBytes(protection.ProtectBytes(new byte[] { 1, 2 }, context), context);
```

For ordinary startup **omit CreateKey**, loading trusted existing active/required IDs and every required private wrapping certificate. Do not infer trusted inventory from the ring. Open is read-only and validates readiness. Metadata/materialization alone do not prove historical identity: retain one synthetic verification record per actual historical key and verify after restoration.

```csharp
using Microsoft.Extensions.DependencyInjection;
var services = new ServiceCollection();
services.AddMWTechDataProtection(configuration);
using var application = services.BuildServiceProvider();
var service = application.GetRequiredService<DataProtectionService>(); // Startup readiness.
```

DI owns singleton disposal. Caller owns supplied certificates; the service owns copies/native providers. Host Data Protection registrations/keys remain independent. Keep the singleton alive for all consumers.

Default maximum plaintext: 65,536 UTF-8/binary bytes. The original constructor/API/constants remain compatible. An explicit immutable policy permits 1..16,777,216 plaintext bytes:

```csharp
var limits = new DataProtectionPayloadLimits(1024 * 1024); // Illustrative consumer policy.
var boundedConfiguration = new DataProtectionConfiguration(installation, directory,
    activeKeyId, requiredKeyIds, wrappingCertificates, limits);
using var bounded = DataProtectionService.Open(boundedConfiguration);
var capacity = bounded.PayloadLimits; // PlaintextBytes, CiphertextBytes, EncodedCharacters.
var readiness = DataProtectionDiagnostics.Check(boundedConfiguration, verifyRoundTrip: true);
```

Use trusted existing inputs as in the provisioning example. All readers and storage must support the larger policy before larger writes. 0.1.0 reads 0.2.0 values within the original limit with the exact keys/context; larger values are not downgrade-compatible. Reducing limits after larger writes can make those values unreadable. Reconcile or restore consistently before rollback; never use plaintext fallback. Per-operation limits do not impose a process memory budget: consumer admission and concurrency must be bounded. EF0.2.0 rejects services above64KiB to preserve column contracts; use a separate default-bound service for mapped EF properties.

Readiness checks a fresh read-only snapshot, complete inventory, supplied private wrapping material, approved eligible key and native encryptors; an optional public one-byte probe verifies a current round trip. Reports contain key/certificate validity dates without identities, configuration secrets or payloads. Certificate dates inform custody planning and do not assert PKI chain validity. An expired wrapping certificate may remain usable for historical unwrap. Probe success does not prove historical application decryption; retain independently trusted historical canaries and verify representative data. Run diagnostics at controlled startup/administrative cadence; they reopen providers and are not a cheap per-request health check. No mandatory ASP.NET health-check dependency.

Strict UTF-8, randomized authenticated encryption and canonical MWDP v1 envelope are preserved. Explicit purposes/context are stable and case-sensitive; context bytes are copied. Tenant/record identity must be trusted and canonically encoded. The library does not supply authorization, search, a secret vault, streaming, host hardening or protection from process compromise. Application memory contains plaintext.

Only the approved eligible key encrypts; expired fallback rejects. Retain historical keys/certificates. Rotation/revocation requires stopping writes/every running instance, administratively changing trusted authority, verifying backups/proofs and restarting. Warm external revocation is unsupported; rotation does not re-encrypt old rows. Never automatically delete history.

The repository's admin executable is a demonstrator, not a production administration tool. Consumers own durable inventory/proof custody, ACLs and coordinated exclusion. IIS, Azure App Service and Linux deployment recovery remain consumer qualification requirements.

Documentation: https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.DataProtection/0.2.0/index.html

Apache-2.0. Authors: MWTech. Original package licensing and dependency terms remain applicable.
