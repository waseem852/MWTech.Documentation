# Providers, configuration and safeguards

## SMTP

MailKit 5.0.0/MimeKit.Core 5.0.0, fresh connection per operation. Mandatory STARTTLS or implicit TLS;
TLS 1.2/1.3, normal certificate chain/name/validity checks, no proxy or certificate bypass.
Public destinations use465/587; exact installation hostname/port/CIDR grants authorize private relays/custom ports.
Loopback, link-local, metadata, scoped/special-use and transition destinations remain denied even by broad grants.
Resolve once, reject mixed forbidden answers, connect literal IP and verify remote endpoint; retain original hostname.

Password SASL, consumer-supplied OAuth token and explicitly configured encrypted unauthenticated relay.
Configuration owns envelope/From identity. Strict RCPT handling by default; explicit partial mode.
Recipient results are indexed To/CC/BCC envelope evidence, not inbox delivery. Final positive response establishes
message acceptance; loss after content starts is uncertain. No queue ID is fabricated. Authentication mechanism
negotiation is not email resubmission. Actual RCPT codes preserve transient rejection when MailKit synthesizes554.

Seven-bit MIME supports text/HTML alternatives, Unicode/Arabic names/body/filenames, attachments and CID images.
Inline images require HTML; case-fold collisions that MailKit would deduplicate are rejected before credential work.
Caller streams are copied first; MIME wraps independent non-owning views of library-owned prepared buffers.

## SendGrid

Fixed https://api.sendgrid.com/v3/mail/send or https://api.eu.sendgrid.com/v3/mail/send.
Request-local API key, one personalization, required To, CC/BCC, unique Reply-To list, alternatives and attachments.
Sender verification and Europe prerequisites remain provider/account responsibilities. Empty supplied subject,
content/attachments and unsupported combinations are rejected, never silently dropped or synthesized.
202 establishes acceptance; optional bounded X-Message-ID is genuine correlation, not idempotency/delivery proof.
429/Retry-After is metadata only; no retry. Generic5xx/intermediary failures remain uncertain.
Response bodies are not parsed and cleanup cannot replace confirmed acceptance.

## Microsoft Graph

Fixed Graph public cloud and captured mailbox path. MIME preserves alternatives and retains BCC submission data;
genuine recipient-visible privacy remains separately unqualified. Secret or authorized RSA certificate lease.
Fresh operation-local MSAL 4.93.0, one WithForceRefresh(true) acquisition, WithInstanceDiscovery(false) for the
predefined trusted authority, and supported retryOnceOn5xx:false. Exact tenant token POST, TLS and response bounds
are enforced independently. No arbitrary authority, shared registry/cache, delegated auth or draft/upload workflow.
Certificate lease remains live through foreground acquisition/delivery. No late token traffic after retirement in tests.

202 has no provider message ID. Provider-default Sent Items; suppression is not promised.
Entra/Exchange mailbox authorization is consumer/provider-admin responsibility. Application RBAC is additive:
scoped grants do not narrow an existing broad Entra grant. Genuine allowed/denied mailbox testing remains required.

## Defaults and limits

| Control | Default |
|---|---|
| Active / internal pending | 8 ceiling /0 |
| Shared preparation reservations | 256MiB |
| Recipients / Reply-To | 100 acrossTo/CC/BCC /100 |
| Attachments | 10, individual5MiB, aggregate10MiB |
| Subject / combined body | 1KiB /1MiB UTF-8 |
| Connection / total operation | 15s /60s |
| SMTP serialized / inbound wire | 20MiB /256KiB |
| SendGrid serialized JSON | 20MiB |
| Graph entire encoded request | 3.5MiB; actual MIME/base64 accounting |
| HTTP response / token / headers | 64KiB /128KiB /16KiB |
| TLS / HTTP | TLS 1.2 or1.3 /HTTP1.1exact |
| Automatic message/token5xx retries | 0 /0 |

Runtime snapshots can only lower installation safeguards. Eight is a ceiling, not guaranteed admission for maximum
messages. Reservations account copy/output growth and scalar escaping; they are not heap/RSS guarantees.
Higher installation concurrency/memory settings remain unqualified. Caller streams/resolvers must cooperate with
cancellation. No forced termination, durable queue or exactly-once promise. Host exporters can observe request data.

Sources: [SMTP5](https://github.com/jstedfast/MailKit/blob/5.0.0/MailKit/Net/Smtp/AsyncSmtpClient.cs),
[SendGrid](https://www.twilio.com/docs/sendgrid/api-reference/mail-send/mail-send),
[Graph](https://learn.microsoft.com/graph/api/user-sendmail?view=graph-rest-1.0),
[Application RBAC](https://learn.microsoft.com/exchange/permissions-exo/application-rbac).
