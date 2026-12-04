# API reference

This reference is generated from the exact public package DLLs and their packaged XML documentation. It covers declared public and protected types, constructors, methods, properties, fields and overloads. Each package remains independently consumable.

The primary reference uses net10.0 assemblies. Dataverse also contains a net8.0 assembly; its native API identifiers and C# declarations were compared separately and match the documented surface. This does not extend runtime vendor support or establish live-provider behavior.

| Package | Version | Packaged targets | Types | Type/member entries | Entries with XML summary | Reference |
|---|---|---|---:|---:|---:|---|
| MWTech.DataProtection | 0.2.0 | net10.0 | 12 | 81 | 0 | [Browse API](xref:MWTech.DataProtection.DataProtectionCertificateHealth) |
| MWTech.Dotnet.Azure.Helpers | 2.0.0 | net10.0 | 5 | 25 | 23 | [Browse API](xref:MWTech.Dotnet.Azure.Helpers.AzureAuthException) |
| MWTech.Dotnet.AzureStorage.Helpers | 2.0.0 | net10.0 | 3 | 26 | 25 | [Browse API](xref:MWTech.Dotnet.AzureStorage.Helpers.BlobStorageUtils) |
| MWTech.Dotnet.Blazor.Helpers | 2.0.0 | net10.0 | 3 | 12 | 9 | [Browse API](xref:MWTech.Dotnet.Blazor.Helpers.ExampleJsInterop) |
| MWTech.Dotnet.Common.Helpers | 2.0.0 | net10.0 | 13 | 74 | 73 | [Browse API](xref:MWTech.Dotnet.Common.Helpers.Configs.SecurityConfiguration) |
| MWTech.Dotnet.DataImportExport | 0.1.0 | net10.0 | 12 | 135 | 76 | [Browse API](xref:MWTech.Dotnet.DataImportExport.CsvData) |
| MWTech.Dotnet.Dataverse.Helpers | 2.0.0 | net10.0, net8.0 | 20 | 168 | 167 | [Browse API](xref:MWTech.Dataverse.Helpers.Core.CrmServiceFactory) |
| MWTech.Dotnet.EmailSender.General | 2.0.0 | net10.0 | 4 | 24 | 6 | [Browse API](xref:MWTech.Dotnet.EmailSender.General.Configs.EmailConfiguration) |
| MWTech.Dotnet.EntityFramework.Helpers | 2.0.0 | net10.0 | 7 | 77 | 70 | [Browse API](xref:MWTech.Dotnet.EntityFramework.Helpers.Extensions.EntityFrameworkExtensions) |
| MWTech.Dotnet.FileStorage | 0.1.0 | net10.0 | 3 | 22 | 13 | [Browse API](xref:MWTech.Dotnet.FileStorage.IFileStorage) |
| MWTech.Dotnet.FileStorage.AzureBlob | 0.1.0 | net10.0 | 5 | 45 | 31 | [Browse API](xref:MWTech.Dotnet.FileStorage.AzureBlob.AzureBlobFileStorage) |
| MWTech.Dotnet.Idempotency | 0.1.0 | net10.0 | 3 | 23 | 13 | [Browse API](xref:MWTech.Dotnet.Idempotency.ClaimResult) |
| MWTech.Dotnet.Idempotency.EntityFrameworkCore | 0.1.0 | net10.0 | 3 | 21 | 20 | [Browse API](xref:MWTech.Dotnet.Idempotency.EntityFrameworkCore.EfCoreIdempotencyStore) |
| MWTech.Dotnet.PushNotification.OneSignal | 2.0.0 | net10.0 | 4 | 39 | 5 | [Browse API](xref:MWTech.Dotnet.PushNotification.OneSignal.OneSignal) |
| MWTech.Dotnet.WebApp.Helpers | 1.1.0 | net10.0 | 16 | 49 | 45 | [Browse API](xref:MWTech.Dotnet.WebApp.Helpers.Attributes.AllowAnonymousApiKeyAttribute) |
| MWTech.Email | 0.1.1 | net10.0 | 40 | 266 | 17 | [Browse API](xref:MWTech.Email.EmailAddress) |
| MWTech.SecurityMonitoring | 0.2.0 | net10.0 | 43 | 429 | 263 | [Browse API](xref:MWTech.SecurityMonitoring.DeliveryFailure) |

## Scope and documentation gaps

There are 196 rendered public/protected types and 52 namespace navigation entries. The rendered type count includes the compiler-generated public Razor `_Imports` class for metadata completeness; it is not a supported browser helper or behavioral component contract. Start with ExampleJsInterop and JsRuntimeExtensions for consumer browser integration. Native DocFX filtering omits compiler extension markers, record clone machinery and enum backing fields; these are tracked separately from consumer-facing declarations.

MWTech.DataProtection 0.2.0 does not contain an XML documentation file. Its types and signatures are available here, but summaries have not been invented or imported from private source. Other missing summaries reflect the exact published XML, including synthesized members. See the [coverage record](../docs/assurance/MWD-D01/04-api-reference-coverage.json).

DataverseService implements the SDK IOrganizationService interface. QueryBase RetrieveMultiple dispatch belongs to that interface and requires interface access; it is not presented as a directly callable public class member. Private implementation members are excluded from class pages.

No package binaries, implementation source, PDBs or private source-navigation paths are published with this reference. Provider behavior, transactions and operational limits belong to the package guides and the caller's integration.