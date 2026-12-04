# MWTech.Email

.NET 10 provider-independent email delivery library, version 0.1.1, MWTech, Apache-2.0.

Implemented providers: SMTP (MailKit/MimeKit.Core), SendGrid Global/Europe REST, and Microsoft Graph MIME with
operation-local MSAL secret/certificate authentication. Core configuration, validation, resource admission,
credential contracts and explicit acceptance results are implemented and controlled-local qualified.

v0.1.1 adds official package artwork and consistent README branding. No functional, public API,
dependency or security policy changes. The qualified and published v0.1.0 remains valid.
Genuine providers, consumer integration and deployment limitations remain unchanged.
Automatic packing is disabled. See [release notes](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Email/0.1.1/docs/RELEASE_NOTES.html) and
the targeted release-delta record.

MWTech Enterprise Technology — Engineering Excellence. The official product icon is embedded in this package.

## Installation and complete safe example

Install published version 0.1.1 from public NuGet:

```powershell
dotnet new console --framework net10.0 --name EmailExample
cd EmailExample
dotnet add package MWTech.Email --version 0.1.1
dotnet add package Microsoft.Extensions.DependencyInjection --version 10.0.15
```

Replace Program.cs with this complete example. Enabled=false sends nothing:

```csharp
using Microsoft.Extensions.DependencyInjection;
using MWTech.Email;

var services = new ServiceCollection();
services.AddMWTechEmail(options => options.Default = new EmailConfigurationOptions
{
    ConfigurationId = "example", Version = 1, Enabled = false,
    Provider = EmailProvider.SendGrid, SenderAddress = "sender@example.test",
    SendGrid = new SendGridBindingOptions
    {
        ApiKey = new EmailCredentialBindingOptions
        { Namespace = "application", Name = "sendgrid", Version = "1" }
    }
});
using var provider = services.BuildServiceProvider(
    new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
var sender = provider.GetRequiredService<IEmailSender>();
var message = new EmailMessage([new EmailAddress("recipient@example.test", "مستلم")],
    "مثال", "نص عربي", "<p dir=\"rtl\">نص عربي</p>");
var result = await sender.SendAsync(message);
Console.WriteLine($"{result.Outcome} / {result.ErrorCategory} / {result.LogicalAttemptCount}");
```

Expected: `NotAttempted / Disabled / 0`. No ASP.NET Core or other MWTech library is needed.
Enable delivery only after authorizing sender/mailbox, credentials and network policy.

## Essential contracts

Register AddMWTechEmail once, with IConfigurationSection or Action<EmailOptions>.
Default, exact named (`SendNamedAsync`) and authorized dynamic snapshot sends share one pipeline.
Unknown names never fall back; configuration owns the sender. GUID Graph mailbox-to-sender mapping
must be authorized by the consumer. Static environment keys use double underscores; environment
changes do not automatically reload. Never concurrently mutate bound options; prefer atomic snapshots.

Sender and resolvers are singleton-safe. Register a singleton IEmailCredentialResolver before
AddMWTechEmail. Authorize captured configuration/version/reference/purpose together; return a stable
EmailSecretLease or live RSA EmailCertificateLease. The library holds and disposes the lease once
through delivery; retain old credentials for overlapping rotations. Managed strings cannot be
guaranteed erased. No arbitrary certificate path/store lookup exists in the library.

Attachment bytes/streams are **borrowed until send completion**. Do not mutate, reuse or dispose
them concurrently. Streams start at current position, are not rewound/disposed and can advance on
failure. Actual reads are bounded. Unicode/Arabic alternatives, filenames and validated CID images
are supported; inline images need HTML. EAI local parts, arbitrary headers and envelope overrides
are excluded. Consumers own HTML/template and malware policy.

Retirement refuses new sends and defers transport disposal until already-started operations finish
under their original cancellation/deadline. Await/drain sends before disposing the whole container;
resolver dependencies have separate lifetimes. Broken caller components cannot be forcibly terminated.

SMTP requires STARTTLS/implicit TLS 1.2/1.3 with normal certificate validation. Strict recipient
rejection is default; partial acceptance is explicit. BCC stays in the envelope and is omitted
from SMTP headers. SendGrid uses fixed Global/Europe routes and request-local API keys. Graph uses
fixed public cloud/mailbox routes, fresh MSAL, forced foreground acquisition and disabled discovery/
token 5xx retry. Exchange RBAC and broad Entra grants are additive; real mailbox authorization and
recipient-visible Graph BCC privacy remain unqualified by local fixtures.

Accepted/PartiallyAccepted means provider acknowledgement, **not inbox delivery**. Do not resubmit
the whole accepted/partial message. AcceptanceUnknown also prohibits automatic resubmission: the
provider may already have accepted it. Inspect RetrySafety, category, stage and indexed SMTP
recipient evidence. RCPT acceptance is not final content acceptance. Retry-After is metadata only.
LogicalAttemptCount is 0/1, not a physical wire guarantee. Cleanup cannot erase acceptance.
No queue, fallback, automatic retry, receipt, reconciliation or exactly-once guarantee exists.

Defaults: 8 active/zero pending; 256 MiB conservative reservations; 100 recipients/Reply-To;
10 attachments, 5 MiB each/10 MiB aggregate; 1 MiB body/1 KiB subject; 15 s connect/60 s operation.
SMTP MIME 20 MiB/wire 256 KiB; SendGrid JSON 20 MiB; Graph entire encoded request 3.5 MiB;
response 64 KiB/token 128 KiB/headers 16 KiB. Runtime limits only lower ceilings. Encoding and
encoder hints can reject apparently small raw input. Reservations are not exact heap/RSS bounds.

Actual approved-address connections and original TLS hostnames reject mixed forbidden DNS,
redirects, proxies, cookies and ambient credentials. Infrastructure owns routing/NAT/firewall/trust
and privileged diagnostics that can observe request data. Consumers own authorization, protected
configuration/secrets, persistence, audit and durable retries. the consuming application invokes these contracts outside
business transaction completion. Compiled .NET assemblies remain reverse-engineerable.

[Consumer guide](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Email/0.1.1/docs/CONSUMER_GUIDE.html) includes static/environment/dynamic/named configuration,
SMTP/SendGrid/Graph, secret/certificate leases, Exchange authorization, attachments and troubleshooting.
[Public API](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Email/0.1.1/docs/PUBLIC_API.html), [limits](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Email/0.1.1/docs/PROVIDERS_AND_LIMITS.html) and
[release notes](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Email/0.1.1/docs/RELEASE_NOTES.html) are packed with XML entry-point docs and license/notices.
Private source, SourceLink and symbol distribution are disabled.
