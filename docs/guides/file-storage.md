# File storage

`MWTech.Dotnet.FileStorage` 0.1.0 supplies `IFileStorage` and `LocalFileStorage`. The optional `MWTech.Dotnet.FileStorage.AzureBlob` 0.1.0 package implements the same streaming contract using a caller-owned `BlobContainerClient`.

## Local storage

Provision an existing operator-owned private root before creating `LocalFileStorage`. The root and its ancestors must not be reparse points; ACLs must prevent untrusted processes changing the tree during use. A random temporary directory is appropriate only for synthetic local examples, not a production security policy.

Keys are provider-relative. Authorize the tenant and object before selecting a key; a prefix or normalized key does not grant access. `PutAsync` borrows input at its current position, and `overwrite: false` fails if the key already exists. Dispose returned readers before deleting a file on Windows. No multi-object transaction or conditional-update guarantee belongs to the generic interface.

The [offline example](data-import-export.md) creates a unique temporary root, writes one synthetic file, reads it, closes the reader, deletes the file and removes its now-empty directory.

## Optional Azure Blob provider

Create a reusable `BlobContainerClient` with an explicit host-approved credential and retry policy. Inject it into `AddAzureBlobFileStorage`; registration does not authenticate, create a container or make a network request. The [compiled host setup](web-ef.md) shows the registration.

Provision containers through a separately authorized administrative operation. `ProvisionContainerAsync` creates a private container if absent; it does not change an existing container's ACLs. Do not assume an existing container is private without checking it. The provider never generates SAS credentials.

Use `PutBlobAsync` when you need a native ETag condition, validated content type or copied metadata. `overwrite: false` uses create-only publication; an expected ETag requires `overwrite: true`. The content type is metadata, not malware or content-safety validation. `GetBlobInfoAsync` returns copied metadata, an ETag and a credential-free locator; that locator does not grant access.

A canceled or failed dispatched write may have committed. Inspect `AzureBlobStorageException.WriteOutcomeMayBeUnknown` and reconcile before repeating it. Native SDK retries remain the host's responsibility. The provider uses bounded transfer buffers, which do not establish a total process-memory bound. Live Blob authorization, ACLs, retry behavior and storage lifecycle were not exercised by the documentation samples.