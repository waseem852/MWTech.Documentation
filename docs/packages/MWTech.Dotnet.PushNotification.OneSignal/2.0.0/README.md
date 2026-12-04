# MWTech.Dotnet.PushNotification.OneSignal

![MWTech.Dotnet.PushNotification.OneSignal](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.PushNotification.OneSignal/icon-512.png)

.NET10 adapter2.0.0 to the current OneSignal push creation API. Uses POST https://api.onesignal.com/notifications?c=push, Key authorization, include_aliases.external_id plus target_channel=push for specific users, and included_segments=All for the historical all-users convenience.

## Complete consumer example

Reference this package from a net10.0 console app. This Program.cs uses application-authorized environment configuration; execute only with separately authorized nonproduction provider qualification.

```csharp
using MWTech.Dotnet.PushNotification.OneSignal;
using MWTech.Dotnet.PushNotification.OneSignal.Requests;

using var client = new HttpClient(new SocketsHttpHandler
{
    AllowAutoRedirect = false, UseCookies = false,
    PooledConnectionLifetime = TimeSpan.FromMinutes(5)
}) { Timeout = Timeout.InfiniteTimeSpan };
var request = new OneSignalRequest
{
    AppId = Environment.GetEnvironmentVariable("ONESIGNAL_APP_ID")!,
    ApiKey = Environment.GetEnvironmentVariable("ONESIGNAL_API_KEY")!,
    Title = "عنوان", Body = "مرحبا", ExternalIds = [args[0]],
    IdempotencyKey = Guid.NewGuid()
};
using var cancellation = new CancellationTokenSource(TimeSpan.FromSeconds(60));
var result = await OneSignal.SubmitToSpecificAsync(client, request, cancellation.Token);
Console.WriteLine(result); // Redacted metadata only.
```

Persist the idempotency key and identical payload/target before dispatch if application recovery may retry. Same key applies only to one logical operation; OneSignal documents a30-day message deduplication window, not indefinite exactly-once delivery. If no key is supplied, one is generated for the call and returned, but a process failure before retaining it prevents safe reconciliation. The adapter never retries; honor RetryAfter and apply separately qualified application reconciliation/idempotency policy.

Accepted means nonempty creation ID with no reported errors, not device delivery. PartiallyAccepted means ID plus recipient errors; NotCreated means empty ID; missing/malformed/oversized acknowledgement, transport cancellation after possible dispatch and 5xx are AcceptanceUnknown. Non5xx HTTP failure is HttpRejected, preserving status/RetryAfter without raw error text. Pre-dispatch cancellation is distinct. Structured Errors is sensitive and caller-owned; never log it. Legacy Task SendToAll/SendToSpecific signatures remain but throw redacted metadata for partial/not-created/unknown/rejected outcomes. Do not automatically resubmit on exceptions.

OperationTimeout defaults60s and is configurable up to5min; response64KiB, body16KiB UTF-8, title1KiB, serialized request256KiB local ceilings. Data supports JSON scalars, string-key/object dictionaries, indexed lists and JsonElement; custom objects/lazy sequences require explicit conversion/materialization. Data is recursively snapshotted once into concrete JSON shapes before serialization. Depth16/items4096/content64KiB ceilings reject cycles/oversize/nonfinite values before network serialization. These are local resource safeguards, not provider maximum certifications. Specific audience1–20000 bounded IDs; callers own audience permissions and duplicate/business identity policies. Images require HTTPS; browser/device image retrieval is provider-owned and unqualified locally.

Injected HttpClient/handlers are caller-owned. Disable redirects, cookies, retry policies and sensitive HTTP diagnostic/body logging; do not dispose during active operations. Default adapter client is shared with5min pooled lifetime. No user-controlled provider endpoint, fallback, queue or notification framework is added. Framework/proxy/custom-handler diagnostics remain application responsibilities.

Official references consulted2026-12-04: [create push](https://documentation.onesignal.com/reference/push-notification), [idempotency](https://documentation.onesignal.com/reference/idempotent-notification-requests). Qualification uses fake HTTP/synthetic responses, not OneSignal delivery certification. See [migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.PushNotification.OneSignal/2.0.0/docs/migration.html). Version 2.0.0 owning code is licensed under MIT; 
