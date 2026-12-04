# OneSignal push setup

`MWTech.Dotnet.PushNotification.OneSignal` 2.0.0 performs one cancellable provider submission. It does not certify device delivery and does not add an automatic retry policy.

Use a reusable caller-owned `HttpClient` configured without redirects, automatic retries or sensitive HTTP logging. Load the app ID and API key through the host's approved configuration/secret mechanism. Persist a UUID idempotency key for the original logical request and reuse it only for the identical request within the provider's supported deduplication window. The exact public `OneSignalRequest.IdempotencyKey` type is `Guid?`.

The [compiled delivery sample](email.md) includes `SubmitPushAsync`. The method intentionally requires operator-supplied values and is never invoked by the documentation qualification. `SubmitToAllAsync` targets the configured audience; verify that audience before enabling any send. Do not infer a user or tenant authorization boundary from an external ID, request payload or provider application ID.

Inspect provider creation evidence and partial/rejected/unknown outcomes. A missing response or cancellation after dispatch does not prove no notification was created. Preserve the original logical identity and reconcile before retrying. Avoid exposing raw provider/error details, device identifiers, request metadata or API keys in logs.

Live OneSignal application setup, audience selection, deduplication-window behavior and device delivery were not tested here. Verify current provider requirements through [OneSignal documentation](https://documentation.onesignal.com/) when integrating.