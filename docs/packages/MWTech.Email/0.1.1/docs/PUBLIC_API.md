# Public API and consumer contract

Current .NET10 source implements all three providers. This is an engineering contract, not a published package or
independent security acceptance. MailKit, MimeKit and MSAL types remain internal.

## Entry points

```csharp
public interface IEmailSender
{
    Task<EmailDeliveryResult> SendAsync(EmailMessage message, CancellationToken cancellationToken = default);
    Task<EmailDeliveryResult> SendAsync(EmailMessage message, EmailConfigurationSnapshot configuration, CancellationToken cancellationToken = default);
    Task<EmailDeliveryResult> SendNamedAsync(EmailMessage message, string configurationName, CancellationToken cancellationToken = default);
}
```

Registration extensions accept IConfigurationSection or Action<EmailOptions>, optional EmailInstallationLimits
and EmailOutboundPolicy. Named sending deliberately uses a distinct method name to avoid a null second-argument
ambiguity between string and snapshot. Null messages/snapshots and empty names are programming errors.
Unknown configuration names never fall back. Expected failures and cancellation return structured evidence.

## Message and address

EmailAddress(address, displayName) stores immutable metadata. EmailMessage(to, subject, textBody, htmlBody, cc, bcc,
replyTo, attachments, from) captures read-only copies with one bounded overflow entry. Too many inputs cause
rejection, never truncated sending. Bare conservative ASCII local parts and STD3 IDN domains; no EAI local parts,
quoted/group/commented input or header controls. Unicode/Arabic/RTL content, display names and filenames are supported.

Configuration owns one exact sender/address/display name and SMTP envelope/Graph mailbox binding.
A Graph email mailbox must match the normalized sender; for a GUID mailbox the consumer must
authorize its mapping to that sender. The library does not verify directory identity locally.
A conflicting message From is rejected; Reply-To does not authorize sender substitution.
No custom headers, arbitrary envelope overrides, provider origins or filesystem paths.

SendGrid requires To and nonempty supplied subject/body/attachments, unique Reply-To lists. SMTP rejects local-part
case-fold collisions that MailKit would silently deduplicate. Inline images require HTML for every provider.
Unsupported combinations are rejected before credential/data work when knowable.

## Attachment ownership

```csharp
EmailAttachment.BorrowBytes(string fileName, string contentType, ReadOnlyMemory<byte> content, string? contentId = null);
EmailAttachment.BorrowStream(string fileName, string contentType, Stream content, string? contentId = null);
```

Metadata is immutable; payloads are borrowed until send completion. ReadOnlyMemory does not imply owned immutable
storage. Callers must not mutate bytes or concurrently read/write/dispose streams during this interval.
Streams are consumed from current position, not rewound or disposed. Size rejection/cancellation may advance them.
Reused/concurrent sends require independent inputs. Admission occurs before bounded copying, based on actual reads
rather than Length. MIME uses non-owning views of library-owned copied buffers; all owned resources are cleaned up.
CID image types/names are validated and unique. No temp files, malware scanner or file-management subsystem.

## Configuration

SendGridConfiguration(id,version,sender,apiKeyReference,region,enabled,limits);
SmtpConfiguration(id,version,sender,hostname,port,tlsMode,username,credential,useOAuth,
encryptedUnauthenticatedRelay,allowPartialRecipients,enabled,limits);
GraphConfiguration(id,version,sender,tenantId,clientId,mailbox,credential,useCertificate,enabled,limits).

Getter-only snapshots bind identity/version/provider/sender/credential reference. Enabled defaults false.
Runtime limits can only lower installation limits. Installation policy is separate and cannot be overridden by a tenant.
Static EmailOptions.Default and Named use provider binding options and optional typed limit bindings.
IOptionsMonitor captures complete current values; do not mutate bound options concurrently. IConfiguration providers
must support reload; environment-variable changes are not automatically monitored. Application snapshots/versioning
are preferred for business-atomic dynamic changes. Admitted operations retain captured context.

## Credential contracts

```csharp
ValueTask<EmailConfigurationSnapshot?> IEmailConfigurationResolver.ResolveAsync(string? name, CancellationToken token);
ValueTask<EmailCredentialLease> IEmailCredentialResolver.ResolveAsync(EmailCredentialRequest request, CancellationToken token);
```

Requests include complete configuration, namespace/name/version and purpose. Consumer resolvers must authorize
that context; an arbitrary reference name or configuration ID alone is not proof of authorization.
Dynamic snapshots contain references only. Trusted static binding may use LiteralValue plus explicit reference/version,
for example from application environment/configuration. Never put real secrets into committed appsettings.
Static literals are captured privately and do not silently rebind. Default reference resolver fails closed.

EmailSecretLease exposes a managed string; EmailCertificateLease exposes authorized X509Certificate2.
Resolver owns disposal semantics; library holds lease through the whole operation. Graph supports RSA certificate
authentication through MSAL, not mTLS. No arbitrary certificate path/store lookup. Managed strings are not guaranteed erased.
Safe ToString excludes credential/message/address values; resolver and dependency operational errors are sanitized.

## DI/lifetimes

Built-in facade is singleton. Configuration and credential resolvers must be singleton registrations, enforced at
registration and construction even with container scope validation disabled. Scoped business authorization/persistence
creates explicit snapshots outside the singleton. No root service locator or ASP.NET Core requirement.
Consumers may explicitly replace IEmailSender; no public provider SPI or production capture provider.
Framework/host diagnostic listeners are privileged application components and can observe transport objects.
Sender retirement refuses new operations with NotAttempted/ProviderUnavailable and defers shared
transport disposal until already-started operations finish under their original deadline/cancellation.
Drain sends before disposing the whole container; resolver dependencies have their own lifetimes.

## Results

Outcome, ErrorCategory, DispatchStage, RetrySafety, LogicalAttemptCount, RetryAfter and ProviderCorrelationId
are separate. Outcomes cover validation/not-attempted/pre-acceptance failure/rejected/accepted/partial/unknown/cancelled.
Logical count is zero before a provider submission invocation and one afterward; SMTP cancellation before DATA can
therefore have one invocation while still proving no message-content acceptance. Authentication traffic is not email attempts.
Accepted/partial has do-not-resubmit evidence; unknown is never automatically retried. Cleanup cannot replace acceptance.

SMTP Recipients is a defensively copied list of EmailRecipientResult(kind,index,outcome,smtpStatusCode).
EnvelopeAccepted is RCPT evidence, not inbox delivery. Combine it with final message outcome; indices refer to input
To/CC/BCC lists. SendGrid/Graph do not fabricate equivalent per-recipient outcomes or Graph sendMail IDs.
No provider acceptance establishes inbox delivery or exactly-once semantics.

## Safeguards and MSAL

Installation defaults/ceilings are documented in PROVIDERS_AND_LIMITS.md. Extra immutable fields include
MaxSmtpMessageBytes, MaxSmtpInboundBytes, MaxTokenResponseBytes and MaxGraphRequestBytes.
Graph uses operation-local MSAL with a fixed public-cloud authority, one forced foreground request and disabled
instance discovery/5xx retry through supported APIs. Exact tenant HTTPS POST is independently enforced.
No shared application/token registry, custom OAuth/cache, delegated auth or upload/draft workflow.
Borrowed streams/resolvers must honor cancellation; arbitrary broken components cannot be forcibly terminated.

## Consumer examples / the consuming application

```csharp
builder.Services.AddSingleton<IEmailCredentialResolver, AuthorizedApplicationResolver>();
builder.Services.AddMWTechEmail(builder.Configuration.GetSection("Email"));
// Application owns tenant authorization, protected lookup and atomic version capture.
var snapshot = new SendGridConfiguration(id, version, authorizedSender, reference, region, enabled);
var result = await emailSender.SendAsync(message, snapshot, cancellationToken);
```

The same pattern uses SmtpConfiguration or GraphConfiguration independently per tenant. Generic Host/console/worker
consumers need no ASP.NET Core. Runnable Console sample forces all configurations disabled and sends nothing.
the consuming application owns storage, authorization, audit, history, identity email policy, durable processing and business retries.
Keep failures outside business transaction completion. No application-specific/EF Core/other MWTech dependency or cross-tenant fallback.
