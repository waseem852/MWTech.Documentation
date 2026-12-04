# Consumer guide

The package README contains a complete console quick start without ASP.NET Core or another MWTech library. It deliberately keeps delivery disabled. Examples show configuration; they do not establish provider grants.

## Static and environment configuration

Register `services.AddMWTechEmail(configuration.GetSection("Email"))` once. Use
`ConfigurationBuilder().AddJsonFile("appsettings.json").AddEnvironmentVariables()` in a
console application. JSON/environment provider packages are consumer choices, not mandatory
library dependencies. Example configuration:

```json
{
  "Email": {
    "Default": {
      "ConfigurationId": "installation-default", "Version": 1, "Enabled": false,
      "Provider": "SendGrid", "SenderAddress": "sender@example.test",
      "SendGrid": { "Region": "Global", "ApiKey": {
        "Namespace": "application", "Name": "sendgrid", "Version": "1"
      }}
    },
    "Named": {
      "Finance": {
        "ConfigurationId": "finance", "Version": 1, "Enabled": false,
        "Provider": "Smtp", "SenderAddress": "finance@example.test",
        "Smtp": { "Hostname": "smtp.example.test", "Port": 587, "TlsMode": "StartTls",
          "Username": "finance", "Credential": {
            "Namespace": "application", "Name": "smtp-password", "Version": "1"
          }
        }
      }
    }
  }
}
```

Environment keys use double underscores, for example
`Email__Default__SendGrid__Region=Europe` and `Email__Default__Enabled=false`.
Trusted static binding can supply `Email__Default__SendGrid__ApiKey__LiteralValue` from
the application's protected environment, together with Namespace/Name/Version. Never
commit a real literal secret. Dynamic snapshots carry references, not literal secrets.
Environment changes do not automatically reload configuration; JSON reload needs
`reloadOnChange:true`. Do not concurrently mutate a bound `EmailOptions` object. A replaced
options instance is captured per call; use application-owned immutable snapshots for atomic
business configuration and credential rotation.

`SendAsync(message)` uses the default. `SendNamedAsync(message,"Finance")` uses that exact
case-sensitive name; unknown names return ConfigurationUnavailable and never fall back.
`SendAsync(message,snapshot)` uses an application-authorized capture. Construct the complete
snapshot after tenant authorization, not from untrusted caller fields alone.

## DI, resolver authorization and rotation

The sender and both resolvers are singleton-safe. Scoped/transient resolver registrations
are rejected even with scope validation disabled. Scoped business services capture authorized
snapshots outside the singleton. The default resolver fails closed when a nonliteral credential
is required; register your singleton `IEmailCredentialResolver` before AddMWTechEmail.

The runnable Recipes sample authorizes exact snapshot instances, their reference and purpose
before reading an environment secret or loading a certificate. A production resolver may use
protected storage, but must authorize configuration ID/version/provider/sender/mailbox/host
and Namespace/Name/Version/Purpose together. An arbitrary reference name is insufficient.
No credential is selected from another configuration on failure. Leases must hold a stable
secret/certificate until completion. A rotating certificate store must retain the old live
certificate while its lease is active. Dispose each acquired lease once; shared certificates
need consumer-owned reference counting or independently owned copies.

Retiring the sender stops new sends and lets already-started operations finish under their
original timeout/cancellation. The shared delivery transport closes after the final cleanup.
Retirement returns ProviderUnavailable for new operations. Drain/await sends before disposing
the entire container, because container-owned resolver dependencies have their own lifetime.
Uncooperative streams/resolvers cannot be forcibly terminated safely.

## SMTP

Use `SmtpConfiguration` with host, port and `StartTls` on 587 or `ImplicitTls` on 465.
STARTTLS is mandatory, never opportunistic. TLS 1.2/1.3 and ordinary chain/hostname/validity
checks apply. Use a username and SmtpPassword credential; `useOAuth:true` consumes a supplied
OAuth token whose audience/expiry is the application's responsibility. Encrypted
unauthenticated relay requires `encryptedUnauthenticatedRelay:true` and no username/credential.
The library never obtains SMTP OAuth tokens. Installation `EmailSmtpRelayGrant` permits one
exact host/port and CIDRs for private relays or custom ports. Special-use exclusions still apply;
loopback fixtures are internal test composition, not a production option.

`allowPartialRecipients:false` aborts content on recipient rejection. Explicit partial mode
may accept content for a subset. Combine final outcome with indexed To/CC/BCC recipient
results: RCPT acceptance alone does not establish message acceptance. Inspect partial results
before any business retry; resubmitting the whole message can duplicate accepted recipients.
DATA/BDAT final acknowledgement establishes acceptance. Loss/cancellation after content begins
returns uncertainty; cleanup failures never erase confirmed acceptance. Conservative ASCII
local parts are supported; SMTPUTF8/EAI local parts are excluded. Unicode display names,
subjects, filenames and bodies use seven-bit MIME. BCC is in the envelope and omitted from
recipient-visible SMTP headers.

## SendGrid

Select Global (`api.sendgrid.com`) or Europe (`api.eu.sendgrid.com`) explicitly. Endpoints are
fixed HTTPS mail-send routes. Provide an API key with Mail Send permission and an authorized
verified sender. Account/region eligibility and provider restrictions need genuine testing.
One personalization, To/CC/BCC, unique Reply-To lists, text/HTML alternatives, attachments and
inline images are supported. To and supplied content/attachments must be nonempty. HTTP 202
is acceptance; optional X-Message-ID is correlation, not a delivery or idempotency identifier.
429 exposes Retry-After metadata without retry; generic 5xx/intermediary replies remain uncertain.

## Graph client secret or certificate

Use `GraphConfiguration` with public-cloud tenant GUID, client GUID, authorized mailbox and
GraphClientSecret reference; `useCertificate:true` requires an authorized `EmailCertificateLease`
with a valid live RSA private key. The sample shows application-owned PFX loading; the library
performs no filesystem/certificate-store lookup. Do not log tokens, PFX bytes or passphrases.
Authentication is signing, not mTLS. Each send builds a fresh MSAL application, forces foreground
acquisition and disables instance discovery and token 5xx retry. No shared token registry or
proactive cache-hit refresh is used; MSAL may write its operation-local cache. Per-send acquisition
can increase genuine Entra latency/throttling.

An email mailbox must match the configured normalized sender. For a GUID mailbox, the consumer
must authorize the GUID-to-sender mapping; the library cannot verify directory identity locally.
Fixed Graph `/v1.0/users/{mailbox}/sendMail` accepts bounded base64 MIME with BCC submission
information. 202 has no invented message identifier. Sent Items uses provider default. Real
recipient-visible BCC privacy and mailbox authorization are unqualified by local fixtures.

Exchange admins must configure an appropriate Application Mail.Send grant and permitted mailbox
scope. Follow [Application RBAC](https://learn.microsoft.com/exchange/permissions-exo/application-rbac):
create the Exchange pointer to the Entra enterprise service principal, define a resource scope,
assign the application role, and test allowed/denied mailboxes. Broad Entra application grants and
Exchange RBAC grants are additive. A scoped RBAC assignment does not narrow a separate broad
grant; `Test-ServicePrincipalAuthorization` excludes those separate Entra permissions. Review all
grants and genuine allowed/denied sends with separately authorized test accounts. No delegated
auth, sovereign cloud, drafts, uploads, Mail.ReadWrite workflow or mailbox administration exists.

## Payloads, safety and results

The Recipes sample constructs Arabic/Unicode alternatives, a borrowed stream attachment and a
CID image referenced by HTML. Strings/metadata are captured; byte storage and streams remain
caller-owned until completion. Do not mutate/reuse/dispose payloads concurrently. Stream copying
starts at current position and uses actual reads; failures can advance it. No arbitrary path,
header, envelope override, file manager or malware scanning is provided. Inline images need HTML
and unique validated content IDs. Consumers own safe HTML/template content and malware policy.

Installation defaults: 8 active/zero pending, 256 MiB shared reservations, 100 recipients/Reply-To,
10 attachments, 5 MiB each/10 MiB aggregate, 1 MiB combined body/1 KiB subject, 15 s connect/60 s
operation. SMTP MIME 20 MiB/wire input 256 KiB; SendGrid JSON 20 MiB; Graph entire encoded request
3.5 MiB; provider response 64 KiB/token 128 KiB/headers 16 KiB. Runtime limits only lower ceilings.
Actual MIME/base64/JSON expansion matters. Conservative encoder hints can reject an otherwise
fitting message with a very small cap. Reservations do not guarantee exact live heap or RSS;
maximum concurrency/memory overrides remain unqualified.

Accepted/PartiallyAccepted means do not resubmit. AcceptanceUnknown also means do not automatically
resubmit: the provider may already have accepted content. ProvenNotAccepted permits a consumer's
deliberate retry policy, not an instruction to retry every error. Disabled/Capacity/ValidationRejected
did no email attempt. LogicalAttemptCount is 0/1, independent of physical wire sends; SMTP envelope
cancellation can count 1 while proving no content acceptance. Authentication traffic is separate.
Retry-After is bounded seconds/date metadata, not a scheduler. No queue, fallback, automatic uncertain
resubmission, delivery receipt, reconciliation, exact-once or inbox-delivery guarantee exists.

## Network, troubleshooting and the consuming application

Production connections validate all resolved addresses once, connect approved literals and retain
original TLS hostnames. Mixed forbidden answers, redirects, proxies, cookies, ambient credentials
and decompression are blocked. Grants for private SMTP never authorize private HTTPS. Firewall,
DNS/routing/NAT, certificate-chain traffic and trusted host diagnostics remain infrastructure
responsibilities; privileged diagnostic exporters can observe HTTP request data.

For Disabled/ConfigurationUnavailable check complete binding and exact name. For Credential verify
authorized reference/purpose/lease type and certificate validity. For NetworkPolicy inspect DNS and
installation grants without broadening special-use exclusions. For TLS repair the endpoint's normal
certificate/trust chain. For Size inspect encoded size and operation limits. Capacity is immediate
refusal; schedule work in your application's durable mechanism. For unknown outcomes retain evidence
and reconcile rather than blindly resend. Inspect only structured categories/stages/operation IDs
in logs; do not export secret-bearing requests or dependency exception payloads.

the consuming application supplies tenant authorization, protected snapshots/secrets, business sender policy, persistence,
audit/history, notification rules and durable retries. Send notifications outside business transaction completion and record structured acceptance separately from business operation status. No application-specific source integration
or deployment was performed by this qualification campaign. Requalify provider permissions, production
networking and any overridden dependency graph before production acceptance.
