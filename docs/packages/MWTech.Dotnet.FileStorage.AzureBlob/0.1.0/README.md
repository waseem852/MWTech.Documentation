# MWTech.Dotnet.FileStorage.AzureBlob

![MWTech.Dotnet.FileStorage.AzureBlob](https://raw.githubusercontent.com/waseem852/MWTech.Branding/c8ba1ddf915320e8f810fc12e1bb774130e1e38c/assets/nuget/MWTech.Dotnet.FileStorage.AzureBlob/icon-512.png)

An optional .NET10 Azure Blob implementation of `IFileStorage`. Filesystem-only consumers keep using the Azure-free FileStorage core. The host supplies an authorized reusable `BlobContainerClient`; this package does not select credentials, cache secrets, create public containers or generate signed access.

## Upload and read business content

This complete method receives the native client and input stream from the host. The host must configure authentication explicitly, for example a managed-identity `TokenCredential` from Azure.Identity. The provider does not require Azure.Identity or AzureStorage.Helpers.

```csharp
using System.Text;
using Azure.Storage.Blobs;
using MWTech.Dotnet.FileStorage.AzureBlob;

public static class BusinessFileExample
{
    public static async Task RunAsync(BlobContainerClient authorizedContainer,
        Stream businessContent, CancellationToken cancellationToken)
    {
        var storage = new AzureBlobFileStorage(authorizedContainer, "business");
        await storage.PutBlobAsync("imports/customer-data.csv", businessContent,
            contentType: "text/csv; charset=utf-8",
            metadata: new Dictionary<string, string> { ["classification"] = "internal" },
            cancellationToken: cancellationToken);

        await using Stream stored = await storage.OpenReadAsync("imports/customer-data.csv", cancellationToken);
        using var reader = new StreamReader(stored, Encoding.UTF8, leaveOpen: true);
        string content = await reader.ReadToEndAsync(cancellationToken);
        // Validate/authorize content before using it in the application; do not log sensitive rows.
        _ = content;
    }
}
```

`PutAsync`/`PutBlobAsync` borrow input at its current position and leave it open. `OpenReadAsync` returns a live read-only, non-seekable stream; the caller must dispose it. Copy to a destination with `CopyToAsync(destination, cancellationToken)` when needed. The provider owns only the returned download stream, never the injected SDK client or its HTTP transport.

## Provisioning and registration

Provision separately and explicitly with `await storage.ProvisionContainerAsync(token)`. It requests `PublicAccessType.None`, returns true when created, and false when already present. Existing ACLs are not changed or certified private; operators must establish privacy/RBAC before use. Uploads, reads, registration and construction never provision.

`services.AddAzureBlobFileStorage(authorizedContainer, "business")` registers one singleton implementation and `IFileStorage` alias, rejects an existing provider registration, and performs no network operation. For multiple providers use native named/keyed DI rather than a hidden selection framework. Clients and credentials remain host-owned/reusable.

## Conditions, metadata and listing

- Default create uses native `If-None-Match:*`; an existing destination fails. Explicit overwrite replaces directly, with no delete-first gap. Supply `expectedETag` with `overwrite:true` for `If-Match` compare-and-replace; wildcard/empty tokens are rejected.
- `GetInfoAsync` and `GetBlobInfoAsync` return null for absent content. `ExistsAsync` uses native existence semantics. `OpenReadAsync` maps404 to `FileNotFoundException`; `DeleteAsync` returns false if absent. `DeleteBlobAsync` accepts an optional ETag and does not delete snapshots implicitly.
- `GetBlobInfoAsync` exposes native ETag/content type and copied read-only metadata. Upload metadata uses unique case-insensitive ASCII identifier names and printable ASCII values, up to32 entries/8KiB of supplied names and values. Azure may impose additional header/protocol limits. Put Unicode business content in the object, not unsupported HTTP metadata values.
- `await foreach (var item in storage.ListAsync("imports", token))` traverses native pages under `business/imports/`. Returned keys exclude `business/`. A500-item page size is a service hint; the SDK materializes a page, not a whole listing, and this is not a hard process-memory bound.
- Keys are well-formed Unicode, ordinal/case-sensitive, portable relative slash-separated paths. Malformed UTF-16 keys/root/list prefixes reject before SDK encoding; valid characters are preserved without normalization. Dot segments, empty segments, backslashes, controls, Windows reserved segments, alternate-stream punctuation, trailing dots/spaces and `.mwd-` temporary names are rejected. Maximum combined blob name1024 UTF-16 characters, each segment255. The constructor prefix is a virtual directory, not a tenant authorization boundary. Authenticate and authorize every operation separately.

## Retry, error and privacy ownership

Native client retries are controlled by the host's `BlobClientOptions`. This package adds no retry loop. A timeout, cancellation, transport failure or condition conflict after a retry may mean the first write already committed; reconcile content/ETag before repeating it. `AzureBlobStorageException` is an `IOException` with HTTP status (zero for transport/I/O) and a conservative `WriteOutcomeMayBeUnknown` flag. It omits service text, URI and inner exceptions. Cancellation remains `OperationCanceledException`. Returned read-stream I/O and disposal failures are similarly redacted.

`BlobWriteResult`/`BlobFileInfo` locators omit query, userinfo and fragment; they grant no access. Injected SAS authentication remains in SDK requests, never those locators. SDK diagnostics, proxies, host logging and caller-created clients can still expose credentials; configure logging/redaction outside this library. Never log SAS values or treat prefixes as account-level access control. Signed access is deliberately left to an explicit native SDK operation owned by the application.

Uploads use one transfer worker and4MiB initial/maximum transfer chunks, including non-seekable inputs. This bounds transfer settings, not total runtime allocations or total object size. Azure single-blob conditional publication differs from local same-directory file publication: there is no shared locking, multi-object transaction, filesystem permission guarantee or exactly-once external effect. No existing blobs, ACLs or stored locators are migrated automatically. Rollback is caller-controlled; preserve business objects and credentials, and use the previous core/local provider where appropriate.

## Qualification and release

The provider uses the Azure.Storage.Blobs 12.27.0 SDK. Applications qualify existing-account RBAC, HNS, leases, throttling/retry, live identity and deployed load separately. Source MIT does not relicense Microsoft/native dependencies or artwork.
