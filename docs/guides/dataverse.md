# Dataverse client and mapping

Use `MWTech.Dotnet.Dataverse.Helpers` 2.0.0 for SDK entity mapping and explicit client operations. Local mapping can be demonstrated without contacting Dataverse; service authentication and writes require a separate environment-specific qualification.

The [offline example](data-import-export.md) constructs a synthetic `Microsoft.Xrm.Sdk.Entity`, marks a POCO property with `[AttributeLogicalName("name")]` and calls `EntityMapper.ToPoco<Account>`. This checks the field mapping against the public package without creating records. Use explicit logical-name annotations instead of assuming C# property names match the environment schema.

## Client setup

The consuming application supplies an authenticated, reusable Dataverse SDK service. Verify the target environment URL, application identity, permissions and table/column metadata before using `DataverseService`. Load secrets through the application's approved mechanism; never embed a connection string or bearer token in public configuration or logs. The helper is not an authorization boundary.

Select only the columns needed. Supply the actual logical table names and entity-set names for your environment; they are not interchangeable. Map option-set values and lookup identities explicitly and verify enum values against environment metadata. Missing attributes should not silently become permission to overwrite data.

For Web API calls, use verified environment entity-set names and OData semantics. Authenticate using the approved SDK/platform flow. Do not concatenate untrusted filters or use an arbitrary caller-supplied URL as a service destination.

## Writes and retries

A canceled, failed or timed-out dispatched write can have an unknown result. Preserve its logical identity and reconcile before repeating it. Provider acknowledgment does not establish downstream workflow completion. Use native alternate keys or an application-owned duplicate policy where appropriate; this guide does not promise exactly-once writes.

The documentation samples exercise mapping only. Live client authentication, CRUD, paging, permissions, throttling and environment-specific mapping remain consumer checks. See Microsoft's [Dataverse SDK client documentation](https://learn.microsoft.com/power-apps/developer/data-platform/xrm-tooling/use-crmserviceclient-constructors-connect).