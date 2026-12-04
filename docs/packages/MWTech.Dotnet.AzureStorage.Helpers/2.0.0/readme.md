# MWTech.Dotnet.AzureStorage.Helpers

![MWTech Blob Storage](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.AzureStorage.Helpers/icon-512.png)

.NET 10 Azure Blob conveniences. Reuse an app-owned native BlobContainerClient. Native SDK APIs own advanced leases, snapshots, service versions, transfer settings and user-delegation SAS. Uploads return a resource locator with no query credentials; request a sharing SAS explicitly. Endpoint userinfo and fragments reject before dispatch.

```csharp
using System.Text;
using Azure.Storage.Blobs;
using MWTech.Dotnet.AzureStorage.Helpers;

// These environment names belong to this example, not the package configuration API.
var connection = Environment.GetEnvironmentVariable("MWD_STORAGE_CONNECTION")
    ?? throw new InvalidOperationException("Configure a trusted storage connection through the host secret store.");
var containerName = Environment.GetEnvironmentVariable("MWD_STORAGE_CONTAINER")
    ?? throw new InvalidOperationException("Configure an existing private container.");
var containerClient = new BlobContainerClient(connection, containerName);
CancellationToken cancellationToken = CancellationToken.None;
// Reuse the client. Container provisioning is a separate, explicitly authorized operator action.
await using var input = new MemoryStream(Encoding.UTF8.GetBytes("Name\r\nمرحبا\r\n"));
var url = await BlobStorageUtils.UploadStreamAsync(input, "report.csv", containerClient,
    folder: "reports", cancellationToken: cancellationToken);
await using var output = new MemoryStream();
await BlobStorageUtils.DownloadToAsync("reports/report.csv", containerClient, output, cancellationToken);
```

Only explicit EnsureContainerAsync provisions. Private is default; public access requires explicit PublicAccessType and account permission. Existing ACLs never change; already-existing returns null. Endpoints require HTTPS except loopback HTTP emulators, for both legacy config and injected native clients.

No-overwrite uses If-None-Match:* at service write. overwrite:true replaces without delete; pass expectedETag for optimistic concurrency. Conflicts propagate as native RequestFailedException (409/412). returnExistingIfExists returns an existing URL after create conflict and does not prove matching contents. Delete accepts an ETag. No cross-blob transaction or exactly-once claim.

Upload transfers use one worker and 4 MiB blocks. Returned download Content remains live and caller-disposed; upload/destination streams are borrowed. Buffered byte/Base64 methods cap at 64 MiB; materialized lists cap at 10,000. Use streams beyond those limits. Downloads can leave partial destination bytes on failure; the host owns atomic file replacement. Native SDK retries are configured on the client; the helper adds none. A lost write response followed by conflict requires reconciliation, not an assumption that nothing committed.

Blob names are virtual slash-separated paths. Dot/empty segments, controls, absolute paths and backslashes reject. Folder arguments retain legacy backslash normalization and slash-only roots. Unicode names/content are supported; native metadata/header validation applies. Read SAS is HTTPS-only, blob-scoped and valid 1-60 minutes. Shared-key signing differs from account policy; Entra clients use native user-delegation SAS. Never log SAS URLs.

Logger parameters remain source bridges but are never invoked, so callbacks cannot mask provider success. Host/native diagnostics require separate redaction. See [migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.AzureStorage.Helpers/2.0.0/docs/migration-v2.html). Synthetic protocol qualification does not certify Azure/Azurite, ACLs, HNS, RBAC, leases or throughput. Published version 2.0.0 uses the owning-code MIT license. 