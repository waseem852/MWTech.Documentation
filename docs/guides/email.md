# Email engine and transitional adapter

For new applications use `MWTech.Email` 0.1.1 directly. `MWTech.Dotnet.EmailSender.General` 2.0.0 is a transitional adapter for the historical HTML/To/Cc/attachment shape; delivery belongs to the engine.

## Safe engine setup

The [offline example](data-import-export.md) registers `AddMWTechEmail` with a disabled default configuration and resolves `IEmailSender`. Its synthetic send returns `NotAttempted / Disabled / 0`. No SMTP, Graph or SendGrid endpoint is contacted.

For enabled sends, register a trusted singleton `IEmailCredentialResolver` before email registration. Bind each captured configuration/version/reference/purpose to authorized credentials. Keep old credential material available while already-started operations drain. Runtime names must match exactly; an unknown name does not fall back to the default sender. The sender address belongs to the configuration, not arbitrary caller input.

Choose SMTP, SendGrid or Graph according to the engine's exact public configuration contract. Authorize SMTP sender and TLS policy, the SendGrid account/region, or the Graph application/mailbox mapping before enabling. Keep normal TLS certificate validation. Real mailbox authorization, Graph recipient-visible BCC privacy and provider delivery require consumer qualification.

## Legacy adapter

This method uses an injected engine sender and a cancellation token. It does not create its own container or own the sender. Prefer `EmailMessage` for new callers.

[!code-csharp[](../../samples/Integrations/Delivery.cs)]

The adapter opens attachment streams for its mapping operation and disposes those streams after completion; the `IFormFile` objects remain borrowed. Direct engine attachments are borrowed until send completion and start at their current position. Do not concurrently mutate, reuse, dispose or rewind their buffers/streams while a send is in progress.

## Acceptance and lifetime

`Accepted` and `PartiallyAccepted` indicate provider acknowledgment, not inbox delivery. `AcceptanceUnknown` means the provider may have accepted the message. Do not automatically resubmit an accepted, partial or unknown logical send. Inspect the result's retry-safety and stage evidence, and reconcile using the consuming application's durable record.

Bound recipients, body sizes, attachments and concurrency before sending. The engine imposes additional admission and encoded-payload ceilings, which may reject input whose raw bytes look small. HTML/template and malware policy remain application responsibilities. Drain active sends before disposing the container. The engine is not a queue, receipt service, retry worker or exactly-once mechanism.

Only the disabled engine path was executed here. The adapter and provider-facing integration methods were compiled without sending email.