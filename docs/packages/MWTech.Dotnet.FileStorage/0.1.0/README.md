# MWTech.Dotnet.FileStorage

Version `0.1.0`, .NET 10. A small independent stream/key contract and local filesystem implementation. Owning code is MIT licensed; artwork rights remain separate.  The core has no Azure or MWTech foundation dependency.

![MWTech.Dotnet.FileStorage](https://raw.githubusercontent.com/waseem852/MWTech.Branding/c8ba1ddf915320e8f810fc12e1bb774130e1e38c/assets/nuget/MWTech.Dotnet.FileStorage/icon-512.png)

`LocalFileStorage` uses an existing absolute root. Operators must provision private directories and ACLs; root, ancestors and object paths cannot contain symlinks/reparse points. Use forward-slash relative keys. Traversal, Windows device names, alternate streams and the reserved `.mwd-` temporary namespace reject.

The input stream stays caller-owned. The returned read stream stays open until the caller disposes it. Uploads stream into a private same-directory temporary file, then use native `File.Move` publication. Default create rejects collisions; explicit overwrite replaces only after a successful transfer. Cancellation or input failure before publication preserves the old file. Metadata is native byte length and last-modified time; arbitrary content-type/ACL metadata, ETags and conditional replacement are not supported.

<!-- primary-example:start -->
```csharp
using System.Text;
using MWTech.Dotnet.FileStorage;

// Synthetic demo only. Production roots require operator-provisioned private ACLs.
string root = Path.Combine(Directory.GetCurrentDirectory(), "storage-demo-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(root);
IFileStorage storage = new LocalFileStorage(root);
using var content = new MemoryStream(Encoding.UTF8.GetBytes("مرحبا قطر"));
await storage.PutAsync("greeting.txt", content);
await using (Stream download = await storage.OpenReadAsync("greeting.txt"))
{
    using var reader = new StreamReader(download, leaveOpen: true);
    Console.WriteLine(await reader.ReadToEndAsync());
}
Console.WriteLine((await storage.GetInfoAsync("greeting.txt"))!.Length);
await storage.DeleteAsync("greeting.txt");
Directory.Delete(root);
```
<!-- primary-example:end -->

There is no cross-provider transaction, crash durability, compare-and-swap or global lock guarantee. Delete reports an observed existence check; concurrent independent deletions can both observe an existing file. File opening/metadata/deletion are native synchronous operations with pre-dispatch cancellation checks; transferred bytes use asynchronous I/O. File sharing and rename behavior vary by OS/filesystem; only Windows local synthetic fixtures are qualified.

ACLs must prevent untrusted processes from replacing directories or links during use. Path checks do not protect against hostile concurrent filesystem manipulation, hardlinks already placed by trusted operators, or altered mount semantics. Operators must ensure existing root contents are trusted. A failed temporary-file cleanup can leave a private `.mwd-` file requiring operator cleanup. This package does not establish ACLs or an upload authorization/content-validation policy.

Adoption creates no database/schema migration and automatically rewrites no existing object. Preserve prior key/object maps and ownership; do not copy or delete customer data during package rollout. Azure consumers may explicitly install the separate `MWTech.Dotnet.FileStorage.AzureBlob` provider. It implements this streaming contract while exposing native Blob metadata/list/ETag capabilities; its concurrency and resource semantics differ from the local filesystem. Installing this core does not install Azure SDK dependencies.
