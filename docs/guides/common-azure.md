# Common and Azure helpers

`MWTech.Dotnet.Common.Helpers` 2.0.0 supplies focused extension methods. The [offline sample](data-import-export.md) checks `ContainsIgnoreCase` against the public distribution. Claim lookup helpers operate on the supplied principal; they do not authenticate it. Current-culture formatting helpers are for display; use explicit invariant culture for protocol payloads, financial parsing and request canonicalization.

The common package retains historical ciphertext reading but no new legacy encryption writer. Do not use MD5 or unkeyed hashes as credentials, message authentication or encryption. A digest used for idempotency identifies canonical content; it does not prove who supplied it. See the [migration guide](../migration/index.md) before changing persisted ciphertext consumers.

## Explicit Azure credentials

`MWTech.Dotnet.Azure.Helpers` 2.0.0 supports explicit credential reuse. `AddAzureAuth` registers validated service-principal configuration and a reusable credential without making a registration-time network request. The [host setup](web-ef.md) shows the exact registration method.

Load the client secret from an approved secret mechanism. Supply the explicit tenant/client identity, approved authority and one resource scope ending in `/.default`. New callers should reuse the native credential instead of recreating credentials for each token call. Never log or persist `AzureAuthenticationResult` or its access token.

The legacy helper no longer supports TLS bypass, AD FS or custom outer retry settings. Use the native credential's caching and cancellation contract, and verify authority/resource permissions for the consuming deployment. Token acquisition, Azure permissions and live SDK calls were not executed in this qualification.

## Blob utilities

`MWTech.Dotnet.AzureStorage.Helpers` 2.0.0 also exposes streaming conveniences with a reusable caller-owned `BlobContainerClient`:

[!code-csharp[](../../samples/Integrations/BlobUtilities.cs)]

The caller owns input/output streams and keeps them valid until each awaited operation completes. Upload starts at the input's current position. Authorize the existing container and object key before calling; the helper does not implicitly provision a container or change ACLs. `overwrite: false` requests atomic create-only publication. Native SDK retries belong to the injected client, and a canceled or failed dispatched write may have committed: reconcile before repeating it.

This example was compiled against the exact public package; no upload or download was executed. For new `IFileStorage` consumers the [optional Azure Blob provider](file-storage.md) supplies the generic storage contract. Keep credentials, container provisioning and ACL policy in the application for either route.