# MWTech.Dotnet.EmailSender.General

![MWTech.Dotnet.EmailSender.General](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.EmailSender.General/icon-512.png)

.NET10 transitional adapter2.0.0 to the separately released MWTech.Email0.1.1. The adapter contains no SMTP transport. Prefer MWTech.Email directly for new applications.

Legacy MailMessage To/Cc, Subject/HTML Contents and IFormFile attachments map to MWTech.Email. Optional Cc/attachments may be omitted. Returned HTML IResult extension remains available and independently caller-owned; it does not sanitize caller HTML.

## Complete disabled consumer example

Reference this package from a net10.0 console application with Microsoft.AspNetCore.App FrameworkReference. This Program.cs exercises the real engine without sending.

```csharp
using Microsoft.Extensions.DependencyInjection;
using MWTech.Email;
using MWTech.Dotnet.EmailSender.General.Models;
using Adapter = MWTech.Dotnet.EmailSender.General.EmailSender;

var services = new ServiceCollection();
services.AddMWTechEmail(options => options.Default = new EmailConfigurationOptions
{
    ConfigurationId = "example", Version = 1, Enabled = false,
    Provider = EmailProvider.Smtp, SenderAddress = "sender@example.invalid",
    Smtp = new SmtpBindingOptions { Hostname = "smtp.invalid", Port = 587, TlsMode = SmtpTlsMode.StartTls }
});
using var provider = services.BuildServiceProvider();
var result = await Adapter.SendEmailAsync(provider.GetRequiredService<IEmailSender>(),
    new MailMessage { To = ["recipient@example.invalid"], Subject = "عنوان", Contents = "<p>مرحبا</p>" });
Console.WriteLine(result.Outcome); // NotAttempted / Disabled; no network dispatch.
```

For actual delivery configure MWTech.Email through the application's authorized configuration/credential resolvers. Its native TLS, credential authorization, endpoint policy, MIME resource ceilings, deadlines and structured outcomes apply. Sender/config/container lifetime is application-owned; register once, drain sends before disposal. Read MWTech.Email's shipped API/consumer/provider documentation and Apache-2.0 notices. A package reference is not provider certification.

Adapter-created attachment streams stay open through the awaited send and are disposed afterward, while IFormFile objects are borrowed. At most ten streams open; actual bytes/admission/limits belong to MWTech.Email. Cleanup is best effort: an arbitrary stream disposal failure cannot replace an accepted/uncertain result or stop subsequent cleanup. Use correctly implemented streams; no cleanup success is asserted after a disposal fault. Source payloads must remain stable until completion; do not reuse/rewind a consumed stream silently.

The injected-sender overload returns EmailDeliveryResult unchanged (including partial/unknown/cancelled). No automatic retry. Accepted, PartiallyAccepted and AcceptanceUnknown must never cause whole-message resubmission. The two legacy configuration methods retain signatures, require From/SMTP/user/password/valid port, reject BypassCert=true, and build an operation-scoped engine/container with mandatory STARTTLS. OperationTimeout defaults to60s (up to5min configuration accepted, effective engine installation limit60s). Private/custom relays, old permissive address syntax and resource sizes require explicit native-policy migration. No certificate bypass or implicit public-relay fallback is provided. Legacy void/Task methods throw redacted errors for every outcome except full Accepted; prefer structured results to avoid mistaking failure for proof of nonexecution.

Legacy General remains dependent on ASP.NET IFormFile by design for compatibility. Workers that need no ASP.NET reference should consume MWTech.Email.EmailMessage/BorrowStream directly, avoiding this adapter and its framework dependency. See [migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EmailSender.General/2.0.0/docs/migration.html). Version 2.0.0 owning code is licensed under MIT; the referenced engine retains its Apache-2.0 terms.  
