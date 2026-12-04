# MWTech.SecurityMonitoring

**Secure. Structured. Connected.**

MWTech Enterprise Technology — Engineering Excellence.

Vendor-neutral security event forwarding for .NET applications. `MWTech.SecurityMonitoring` supports structured events, rotating JSON files, HTTPS JSON delivery and Syslog over TLS. Independent bounded queues, configurable retries, runtime secrets and historical diagnostics keep transport work separate from immediate event publication.

Targets **net10.0**. Version 0.2.0 preserves startup configuration and adds opt-in, process-local runtime management.

Supported capabilities include event validation/sanitization, configuration and dependency injection, multiple independent destinations, cooperative cancellation/shutdown and trusted custom destination extensions. Transport completion does not establish SIEM ingestion. Queues are nondurable; keep mandatory application auditing independent.

## Installation

Install published version 0.2.0 from public NuGet:

```powershell
dotnet add package MWTech.SecurityMonitoring --version 0.2.0
```

The library depends on Microsoft.Extensions.Options.ConfigurationExtensions and Microsoft.Extensions.Hosting.Abstractions 10.0.15. It does not bundle a complete application host.

## Managed mode in 0.2.0

Use `AddManagedSecurityMonitoring(ManagedSecurityMonitoringPolicy)` to opt in. The host starts with no active destinations and applies a complete set through `ISecurityMonitoringRuntime`. Deployment fixes approved profiles, credential authority, trust, egress and storage limits. The consumer controls authorization, MFA, persistent desired state, encrypted credential storage and independent audit.

Replacements use isolated queues and resources. Old queues are discarded. JSONL replacement within the same namespace requires disable, confirmed cleanup and reapply. Emergency disable is process-local and must be persisted by the consumer when it should survive restart. Use the public API reference and the managed-mode configuration and operational policies described here.

Windows JSONL and trust paths are canonicalized and restricted to supported local drives. Network/UNC, extended/device and drive-relative paths are rejected. Use service-controlled protected storage.

## Quick start

ASP.NET Core .NET 10 startup example, using the configuration below:

```csharp
using Microsoft.Extensions.DependencyInjection;
using MWTech.SecurityMonitoring;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSecurityMonitoring(
    builder.Configuration.GetSection("SecurityMonitoring"));
var app = builder.Build();
await app.StartAsync();

var publisher = app.Services.GetRequiredService<ISecurityEventPublisher>();
var result = await publisher.PublishAsync(new SecurityEvent
{
    EventCode = "APP.START", EventType = "Lifecycle", Category = "Application",
    CorrelationId = Guid.NewGuid().ToString("N"), Outcome = SecurityOutcome.Success
});
// Inspect result.Destinations: Buffered is queue admission, not transport completion.
// The safe configuration below returns Disabled until forwarding is enabled.
await app.WaitForShutdownAsync();
```

Generic Host applications can register the same section with AddSecurityMonitoring; the application supplies its host. Publish after hosted services start. Register monitoring once per IServiceCollection. Host lifetime owns draining and disposal.

## Registration and publication

Replace angle-bracket path placeholders with approved existing absolute local paths before enabling routes. The placeholders are not valid runtime paths; JSON Windows paths require escaped backslashes.

```csharp
builder.Services.AddSecurityMonitoring(builder.Configuration.GetSection("SecurityMonitoring"));
// Publish after the host has started its hosted services.
var result = await publisher.PublishAsync(new SecurityEvent
{
    EventCode = "AUTH.LOGIN", EventType = "Authentication", Category = "Identity",
    CorrelationId = "application-correlation-id", Outcome = SecurityOutcome.Success
}, cancellationToken);
```

Import `MWTech.SecurityMonitoring` and resolve `ISecurityEventPublisher` from DI. Generic Host owns startup and shutdown. Before startup, enabled routes reject with `NotRunning`; after shutdown begins they reject with `Shutdown`. Custom destinations remain supported: register a thread-safe singleton `ISecurityEventDestination` with a unique Provider name before registering monitoring. Custom providers and secret resolvers are trusted extensions and must honor cancellation and bound their I/O. Constructors must not perform external work. Built-in providers open files/connections and resolve secrets only for enabled routes receiving events.

Call AddSecurityMonitoring once per IServiceCollection. A second call throws a fixed InvalidOperationException before adding configuration or hosted-service entries; independent service collections may each register once. Configurations are not merged.

## Configuration

```json
{
  "SecurityMonitoring": {
    "Application": "ExampleApp", "Environment": "Production", "Instance": "instance-1",
    "ExternalForwardingEnabled": false,
    "MaxConcurrentPublications": 16,
    "ShutdownDrainTimeoutMilliseconds": 5000,
    "Destinations": [{
      "Name": "collector", "Provider": "HttpsJson", "Enabled": true,
      "MinimumSeverity": "Information", "Categories": ["Identity"],
      "QueueCapacity": 128, "OperationTimeoutMilliseconds": 10000,
      "MaxAttempts": 3, "DeliveryTimeoutMilliseconds": 30000,
      "RetryBaseDelayMilliseconds": 100, "RetryMaxDelayMilliseconds": 2000,
      "Options": { "Endpoint": "https://collector.example/ingest", "Authentication": "Bearer" },
      "SecretReferences": { "Credential": "env:SIEM_INGEST_CREDENTIAL" }
    }]
  }
}
```

### JSON File, HTTPS JSON and Syslog TLS examples

This complete multiple-destination configuration is disabled globally for safe initial setup. Replace synthetic paths/endpoints with approved deployment settings, provision credentials and certificates, then deliberately enable forwarding. Each destination has its own queue and worker.

```json
{
  "SecurityMonitoring": {
    "Application": "ExampleApp",
    "Environment": "Production",
    "Instance": "host-01",
    "ExternalForwardingEnabled": false,
    "Destinations": [
      {
        "Name": "local-file", "Provider": "JsonFile",
        "Options": {
          "Directory": "<absolute-local-log-directory>",
          "FilePrefix": "security",
          "MaxFileBytes": "10485760", "RetainedFiles": "10"
        }
      },
      {
        "Name": "https-collector", "Provider": "HttpsJson",
        "Options": {
          "Endpoint": "https://collector.example/ingest",
          "Authentication": "Bearer", "RevocationMode": "Online"
        },
        "SecretReferences": { "Credential": "env:SIEM_INGEST_CREDENTIAL" }
      },
      {
        "Name": "syslog-collector", "Provider": "SyslogTls",
        "Options": {
          "Host": "syslog.example", "Port": "6514",
          "Facility": "16", "RevocationMode": "Online"
        }
      }
    ]
  }
}
```

The JsonFile route needs a protected local directory. The HTTPS route posts JSON and optionally resolves a Bearer or ApiKey credential. The Syslog route uses RFC5424/RFC5425 over TLS, with no plaintext fallback. Configure only the destinations required by your deployment. Provider-specific settings and failure behavior are described below.

Forwarding is disabled by default, including file output. Enable it explicitly only with approved destinations. Application/environment/instance are required and stamped from configuration. Settings are fixed for the publisher lifetime. Unknown fields and invalid binding fail host startup with fixed messages. Disabled providers do not require valid provider-specific settings, initialize workers, resolve secrets, create files or connect.

| Setting | Default / bounds |
|---|---|
| Destinations | At most 16; unique ordinal names |
| MaxConcurrentPublications | 16 / 1-256; immediate admission, no waiting publishers |
| ShutdownDrainTimeoutMilliseconds | 5000 / 0-60000 |
| QueueCapacity | 128 / 1-1024 per destination, at most 4096 across enabled routes |
| OperationTimeoutMilliseconds | 10000 / 1-60000 |
| MaxAttempts | 3 / 1-10 including first attempt |
| DeliveryTimeoutMilliseconds | 30000 / 1-300000, starts when dequeued |
| RetryBaseDelayMilliseconds | 100 / 1-60000 |
| RetryMaxDelayMilliseconds | 2000 / base delay through 60000 |
| MinimumSeverity | Information; Trace, Information, Warning, Error, Critical |
| Categories | Empty matches all; at most 32 ordinal exact matches |
| Options / SecretReferences | At most 16 pairs each; keys 64 and values 256 characters |

Provider option keys are case-sensitive and allowlisted. SecretReferences contains identifiers, never secret values. Default `ISecuritySecretResolver` resolves `env:VARIABLE_NAME` at each authenticated send; applications can register a replacement resolver before `AddSecurityMonitoring`. Missing, invalid, oversized or throwing secrets yield fixed `SecretUnavailable` diagnostics. No credential appears in diagnostics.

### JsonFile

Options: required absolute local `Directory`, optional `FilePrefix` (default `security`, 1-48 ASCII alphanumeric/hyphen/underscore), `MaxFileBytes` (default 10485760; 16385-1073741824), `RetainedFiles` (default 10; 1-1000 including active file). No secret references.

Writes UTF-8 JSON Lines with one sanitized event per line and FlushAsync after each event. `LocallyFlushed` means flushed to the operating system, not stable-media fsync, crash durability or downstream collection. A hash of application/environment/instance/destination determines the ownership namespace. An exclusive lock rejects simultaneous owners of that identity. Each restart creates a new sequence file; rotation creates the replacement and flushes its first line before deleting matching older sequence files. Creation/write failure preserves retained history. Retention may temporarily exceed the configured count by one owned file. Unrelated files and other identities remain untouched. Event fields never form paths. Existing reparse points are rejected.

Use a dedicated operator-controlled directory with service-account-only write/delete permissions; untrusted users must not modify entries. Parent symlinks/junctions and existing reparse points are rejected, but checks do not guarantee resistance to hostile privileged path replacement or hard-link manipulation. Configure stable, unique instance IDs for independent writers. Inventories over 1001 owned files fail safely; a new file requires fewer than 1001 existing files. Failed owner initialization is removed from the cache, allowing bounded retries or later events to recover; successful owners remain exclusive until disposal. A failed first write removes only the current writer's never-flushed replacement. If deletion fails, subsequent events attempt that cleanup before creating another file. Disposal attempts the same cleanup. Partial writes into previously flushed files attempt truncation; unrecoverable rollback disables that writer until recreation and may leave a partial final line. File calls include synchronous OS operations, so timeouts and shutdown require a responsive local filesystem.

If retention fails after an event was flushed, Completed/LocallyFlushed still records that delivery, while Failure=FileSystem and health is Degraded. It is not retried or counted as a failed/undelivered event. Later events attempt pending cleanup before writing and fail safely if it is still blocked; no additional files are created while cleanup is blocked. Disk exhaustion does not trigger deletion of history to conceal failed replacement creation. Operators must restore capacity/permissions. Abrupt process loss or deletion blocked through disposal can leave unsuccessful files; after restart their history is unknown and they are preserved until normal successful-write retention. Legacy inventories at the limit require operator-approved archival/reconciliation before creation; the library never deletes history to manufacture recovery. Controlled partial-write/delete/creation failures are qualified; genuine disk exhaustion, power-loss and hostile filesystem races remain deployment qualification.

Storage sizing is per identity: MaxFileBytes × RetainedFiles. Defaults allow 100 MiB per file route (1.5625 GiB for 16 default routes); legal maxima allow 1000 GiB per route and 15.625 TiB for 16 routes, plus temporary rollover space/filesystem overhead. Other instances and retired identity namespaces add storage independently and are not deleted by another identity's retention. Use dedicated storage away from application/system volumes, appropriate quotas and disk-space monitoring; select lower limits for restricted hosts.

### Operator reconciliation at the inventory limit

1. Stop and dispose every writer for the affected identity; coordinate overlapping application instances. Do not manipulate active files.
2. Verify the intended protected directory, namespace and owner, and restore storage capacity/permissions. Do not change identity merely to evade retention.
3. Preserve an inventory with filenames, sizes, timestamps and checksums. Inspect complete JSON lines and possible partial tails using authorized tools; treat unknown files as records requiring preservation.
4. Review organizational retention/legal-hold requirements and obtain explicit authorization before archival or deletion. Prefer verified archival to approved protected storage outside the active directory; record provenance and verify copied checksums before moving originals.
5. Reconcile only inspected files in the affected namespace under that authorization. Leave unrelated files and other identities untouched. Do not bulk-delete history, truncate unknown files or infer that an empty-looking file can be discarded without review.
6. Once the active inventory is below the creation limit and storage is healthy, restart one writer with the original stable identity. Confirm new LocallyFlushed completion and diagnostics; investigate remaining FileSystem failures.

The library does not implement automated reconciliation, replay or a durable journal. A verified archive remains subject to your retention policy.

### HttpsJson

Options: required `Endpoint` (HTTPS only), `Authentication` (`None`, `Bearer`, `ApiKey`), `HeaderName` (API key only, default `X-Api-Key`), optional absolute `TrustRootPath` to a DER/PEM public root certificate, plus the shared revocation options below. Authentication requires `SecretReferences:Credential`. Headers controlling routing, content, proxying, cookies or connection semantics are rejected. Endpoints reject userinfo, fragments and sensitive query-key names; never place secrets anywhere in endpoint configuration. Failed client initialization is removed from the cache so later deliveries can recover after prerequisites return; successfully initialized HttpClient/trust objects are reused until disposal. Missing/malformed trust material reports fixed Tls failure; surfaced I/O/permission failures report FileSystem. Diagnostics include no trust path or raw exception. Changing trust files does not reload a working client's trust policy; recreate the host/service to apply a planned trust change.

Posts the versioned event JSON as application/json. Redirects, cookies and proxies are disabled. Response headers are bounded to 16 KiB; bodies are neither read nor drained. A 2xx response yields `RemotelyAcknowledged` at the HTTP endpoint only. 401/403 are authentication failures; 429 is rate limiting; 408/500/502/503/504 and network failures are retryable. Other statuses, including redirects, are permanent rejections. Positive Retry-After delta/date values are honored without shortening; a delay exceeding the retry ceiling or remaining delivery budget ends delivery instead of retrying early.

Endpoint configuration is a trusted administrator-controlled egress boundary. Untrusted application users and event attributes must not select destinations. Scope credentials to their intended collector and enforce egress rules in the consuming deployment. The library does not implement DNS/IP allowlists or blanket private-address blocking; legitimate private enterprise SIEM destinations remain supported. Timeouts after submission can leave remote outcomes unknown. No idempotency header or collector deduplication is assumed; EventId remains stable.

### SyslogTls

Options: required `Host`, optional `Port` (6514, 1-65535), `Facility` (16/local0, 0-23), `TrustRootPath` and shared revocation options as below. No secret references. Uses one bounded TCP/TLS connection per attempt, disposing it after writing; reconnects on subsequent attempts/events. No plaintext fallback.

RFC5424 version 1 header uses UTC microsecond timestamp, NILVALUE hostname/structured data, bounded ASCII app/instance/event-code headers, and a BOM-prefixed UTF-8 JSON message preserving full identity. RFC5425 octet counting counts bytes, including BOM. Severity maps Trace=7, Information=6, Warning=4, Error=3, Critical=2. A completed socket write is `Transmitted`, not collector acknowledgment or ingestion.

Both network providers require TLS 1.2/1.3 with chain, expiry, server-authentication purpose and hostname validation. An explicit custom root replaces system trust; it is not a validation bypass. `RevocationMode` is case-sensitive: `Online` (default), `Offline` (approved cached-status deployment), or `NoCheck`. NoCheck requires a nonempty safe `RevocationExceptionReason` (up to 256 characters) documenting the explicit deployment exception; the reason is rejected with other modes. Startup validates active routes. No mode is downgraded after validation failure, and NoCheck does not waive chain/name/expiry/purpose validation.

Online/Offline use the platform certificate engine; unknown/unavailable revocation evidence rejects the TLS operation. Retrieval timeout is explicitly two seconds rather than an unlimited default. AIA issuer downloads are disabled: collectors must send required intermediates or provide them through approved local platform provisioning. This limits extra issuer egress; CRL/OCSP retrieval follows platform network/cache policy and needs deployment authorization. The retrieval bound is not an unconditional wall-clock guarantee around synchronous OS certificate work or shutdown.

Public CA deployments should provide reachable revocation infrastructure. Private CAs should publish internal CRL/OCSP or approved mirrors. Offline mode requires fresh, usable cached status; lack of network is not proof of a good certificate. Restricted networks need approved status distribution or an explicitly owned/time-bounded NoCheck exception with compensating short-lived certificates, rotation and credential revocation procedures. Revocation outages degrade forwarding without silently accepting unknown status; mandatory application auditing remains independent. Deployment CRL/OCSP reachability, cache freshness and platform retrieval latency require qualification.

For a private CA, add `"TrustRootPath": "<absolute-public-root-certificate-file>"` to the network route's Options. It must contain an approved public root certificate, never a private key. The collector must present required intermediate certificates, or the host must have approved local provisioning. Missing intermediates are rejected when a chain cannot be constructed without AIA issuer downloads.

An exceptional deployment may configure both `"RevocationMode": "NoCheck"` and a nonempty `"RevocationExceptionReason"`. The reason records justification; it does not prove organizational approval. Chain, hostname, expiry and server-purpose checks remain active. The reason is rejected with Online/Offline modes.

## Delivery and lifetime

Each destination has one independent bounded queue and worker, plus at most one active event. Publication validates and creates an immutable snapshot, then uses non-waiting queue admission. Saturated routes return CapacityExceeded without delaying healthy destinations. `Buffered` proves only local queue acceptance. Acceptance owns delivery: caller cancellation before acceptance aborts publication; cancellation afterward does not cancel queued work. Different destinations may independently accept or reject the same event.

Workers preserve EventId and timestamp through bounded attempts, per-operation timeout, total delivery budget and jittered exponential backoff. The delivery budget excludes queue residence. Shutdown closes queues, drains to the configured deadline, then cancels active work and counts remaining events as Undelivered. Workers are joined before provider disposal. Cancellation is cooperative: custom extensions or blocked synchronous OS calls can delay that join. Configure the host's shutdown budget to allow this drain.

The drain timeout is a cooperative drain deadline, not a guaranteed process termination time. Custom destinations and secret resolvers must promptly observe cancellation and bound every external operation; arbitrary managed tasks cannot safely be forcibly stopped. The library does not abandon active tasks and dispose providers underneath them. ASP.NET Core host cancellation and IIS/App Service recycling may end the process before draining finishes; configure compatible host budgets and accept in-memory loss on forced termination. Built-in handshake/HTTP waits and cancellation paths are tested, but a genuinely pending authenticated production Syslog-frame write and deployed IIS/App Service behavior remain unqualified.

`ISecurityMonitoringDiagnostics.GetDestinations()` exposes bounded per-destination counters, queue occupancy, fixed failure classifications and last successful stage/timestamps, without event payloads, secrets or exception/response contents. Health reflects past local operations, not a collector probe or ingestion proof. Failed counts exhausted/permanent deliveries; Undelivered counts shutdown-aborted work. LastOperationStage records the last successful operation's stage.

The public destination GetHealth extension point is caller-invoked/advisory; the publisher does not poll it or merge it into historical delivery diagnostics. Retention maintenance failure can coexist with a successful LocallyFlushed stage as described above.

### Diagnostics example

```csharp
var diagnostics = app.Services.GetRequiredService<ISecurityMonitoringDiagnostics>();
foreach (var route in diagnostics.GetDestinations())
{
    Console.WriteLine($"{route.Name}: accepted={route.Accepted}, completed={route.Completed}, " +
        $"failed={route.Failed}, undelivered={route.Undelivered}, lastStage={route.LastOperationStage}");
}
```

These counters are retrospective and bounded. Handle configuration/validation failures in your application, and do not add payloads or credentials to logs while troubleshooting.

### Custom destinations and secret resolvers

Register trusted thread-safe singleton extensions before AddSecurityMonitoring. Constructors must not perform external I/O. Each SendAsync call represents one attempt; the existing worker owns retries. Return only a stage you established and throw DestinationOperationException with a fixed classification for failures. Honor cancellation and bound every I/O operation.

```csharp
builder.Services.AddSingleton<ISecurityEventDestination, ExampleDestination>();
builder.Services.AddSecurityMonitoring(builder.Configuration.GetSection("SecurityMonitoring"));

sealed class ExampleDestination : ISecurityEventDestination
{
    public string Provider => "ExampleLocal";
    public bool ValidateConfiguration(DestinationConfiguration configuration) =>
        configuration.Options.Count == 0 && configuration.SecretReferences.Count == 0;
    public DestinationHealth GetHealth(DestinationConfiguration configuration) =>
        DestinationHealth.Unknown;
    public ValueTask<DeliveryStage> SendAsync(SecurityEvent securityEvent,
        DestinationConfiguration configuration, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        // This demonstration consumes locally without forwarding or retaining the event.
        return ValueTask.FromResult(DeliveryStage.LocallyAccepted);
    }
}
```

Select the custom provider using a destination's `"Provider": "ExampleLocal"`. A replacement ISecuritySecretResolver can also be registered as a singleton before monitoring. Resolve references at runtime, return null when unavailable, never log secrets and promptly honor cancellation. An extension that ignores cancellation can delay shutdown; the library does not dispose resources underneath an active call.

Queues are process-local and not durable. Process failure, saturation, exhausted retries and shutdown expiry can lose events. Ambiguous network results and retries can duplicate delivery. There is no exactly-once guarantee, replay, durable outbox or global ordering. Queue acceptance, file writes, HTTP acknowledgments and socket writes do not prove SIEM indexing. Mandatory application auditing remains independent of this forwarding library.

## Event and security rules

Schema version 1 uses camelCase JSON, string severity/outcome, GUID EventId and UTC DateTimeOffset timestamp. EventCode, EventType, Category and CorrelationId are required. Optional tenant, actor, resource and source-IP fields are caller-provided data, not authorization evidence. `SecurityEventValidation.Serialize` validates and sanitizes standalone output; general-purpose serialization of raw caller input bypasses these controls.

Fields are limited to 256 UTF-16 code units. Identifiers reject control, format and surrogate characters. Attributes are strings only: at most 32, keys 64 characters, values 1024. Values replace control/format/surrogate characters with spaces. Keys containing normalized password, passwd, secret, token, authorization, cookie, apikey, privatekey, connectionstring, certificate or credential are redacted. Serialized sanitized events are limited to 16 KiB including escaping. Destinations receive frozen attributes. Callers must not mutate their input collection during publication.

Valid supplementary Unicode surrogate pairs are also rejected in identifiers and replaced in attributes under the current code-unit policy. Supplementary Unicode support is not included in this version.

Redaction cannot recognize arbitrary sensitive values under innocuous names. Applications must allowlist safe data and establish tenant/actor identity and authorization. The library captures no arbitrary entities, HTTP headers or request bodies and logs no event/exception payloads.

## Known limitations and deployment qualification

In-memory nondurable queues can lose events on crash, saturation, exhausted retries or forced shutdown. Ambiguous transport outcomes can duplicate delivery; there is no exactly-once guarantee. File flush is not power-loss durability, HTTP acknowledgment is not SIEM ingestion, and Syslog writes have no ingestion acknowledgment. Cancellation/shutdown are cooperative. Endpoint administration, protected storage, per-instance ownership and certificate lifecycle are deployment responsibilities. Health is retrospective. Supplementary Unicode is restricted.

No SQL/outbox, replay, distributed coordination, tenant-specific routing, OpenTelemetry provider, native vendor-specific adapter or threat-detection feature is included. Generic HTTPS/Syslog support is not universal native SIEM compatibility.

Genuine disk exhaustion/abrupt power loss, deployed CRL/OCSP infrastructure constraints, IIS, Azure App Service, external SIEM ingestion and genuinely pending production-frame Syslog writes remain unqualified. Validate these against the consuming application's environment and requirements; no deployment certification is claimed.

## License

Licensed under the Apache License, Version 2.0 (`Apache-2.0`). The package includes the complete canonical LICENSE and its informational NOTICE. Dependency licenses and applicable upstream notices remain their own terms.

The source repository remains private. Apache 2.0 addresses redistribution and modification in source or object form, subject to its conditions; this README does not modify those terms or promise public repository access. The license provides an AS IS warranty disclaimer, not guaranteed security, compliance or support.
