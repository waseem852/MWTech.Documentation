# MWTech.Dotnet.Azure.Helpers

![MWTech Azure](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.Azure.Helpers/icon-512.png)

.NET 10 adapter for explicit Azure Identity credentials. Use the official credential directly with Azure SDK clients whenever possible. No developer-tool or environment fallback is selected.

```csharp
using Azure.Core;
using Azure.Identity;
using MWTech.Dotnet.Azure.Helpers;

TokenCredential credential = new ManagedIdentityCredential(ManagedIdentityId.SystemAssigned);
CancellationToken cancellationToken = CancellationToken.None;
// Reuse credential for the application lifetime.
var token = await AzureUtilities.GetAzureAuthenticationHeader(
    credential, "https://storage.azure.com/.default", cancellationToken);
// Pass token only to the intended service; never log or persist it.
```

For a service principal, use native ClientSecretCredential or bind legacy AzureAuthConfiguration with AddAzureAuth. Registration validates explicit nonempty tenant/client GUIDs, one /.default resource scope and a supported Azure authority. Load secrets through the host secret store. Registration creates one credential without network calls. Config mutation does not rotate credentials; replace them deliberately. User-assigned managed identity uses native ManagedIdentityId.FromUserAssignedClientId.

ExpiresOn is absolute expiry; legacy seconds are a snapshot. Native Azure Identity owns cache/refresh/retry; this helper adds no outer retries. The caller owns credential lifetime, native diagnostics redaction and cancellation. Native identity authentication failures become sanitized AzureAuthException without provider body or inner exception.

See [version 2 migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Azure.Helpers/2.0.0/docs/migration-v2.html). AD FS, certificate bypass and custom outer retries are retired. Synthetic tests do not establish Azure/managed-identity acceptance. Published version 2.0.0 uses the owning-code MIT license. 