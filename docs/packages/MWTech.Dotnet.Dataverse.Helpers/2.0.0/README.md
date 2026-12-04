# MWTech.Dotnet.Dataverse.Helpers

![MWTech Dataverse](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.Dataverse.Helpers/icon-512.png)

Version **2.0.0**. Targets **net10.0; net8.0**. Owning code is licensed under MIT.  Microsoft SDK/dependency/artwork terms remain separate in THIRD-PARTY-NOTICES.txt. .NET8 is retained measured compatibility; Microsoft servicing ended on2026-11-10. .NET10 is primary.

This package supplies small mapping, query and paging conveniences over Microsoft.PowerPlatform.Dataverse.Client1.2.27. Prefer the native SDK for early-bound models, authentication, batching, transactions, throttling and concurrency. There is no automatic write replay, metadata cache, transaction coordinator or exactly-once guarantee.

## Mapping

```csharp
using Microsoft.Xrm.Sdk;
using MWTech.Dotnet.Dataverse.Helpers.Helpers;
var entity = EntityMapper.ToEntity(new AccountWrite {
    Name = "حساب", Employees = 7, Status = new OptionSetValue(1),
    Revenue = new Money(100m), Owner = new EntityReference("systemuser", Guid.NewGuid())
}, "account");
entity["telephone1"] = null; // Explicit patch clears this field.

public sealed class AccountWrite {
    public Guid Id { get; set; }
    public string? Name { get; set; }
    [AttributeLogicalName("numberofemployees")] public int Employees { get; set; }
    [AttributeLogicalName("statuscode")] public OptionSetValue? Status { get; set; }
    public Money? Revenue { get; set; }
    [AttributeLogicalName("ownerid")] public EntityReference? Owner { get; set; }
}
```

POCO writes preserve int, decimal, Guid and string types; they never guess choice, money or lookup semantics. Use OptionSetValue, Money and EntityReference explicitly. Lookups require their target logical name. Id populates Entity.Id and never an artificial `id` attribute. Null POCO properties are omitted; a native Entity attribute with null explicitly clears a field. Native early-bound/late-bound Entity writes retain their existing object and SDK semantics. Generated read models use the SDK ToEntity conversion and require its EntityLogicalName annotation; state/relationships follow that native contract. SDK update replacement/patch/concurrency policy belongs to the supplied request, not this mapper.

Reads unwrap AliasedValue, preserve compatible types, and support nullable scalars, Money→decimal, OptionSetValue→int/enum, EntityReference→Guid, and explicit byte[]/Base64 conversion. Absent attributes retain model defaults. Present null assigns nullable/reference properties; incompatible present values and null-to-nonnullable fail with the attribute name. Pair/tuple read labels are supported; pair/tuple write inference is removed. Use AttributeLogicalName to map aliases. Reflection property metadata is cached per model type; there is no benchmark or trimming/AOT claim.

## Service and resource ownership

DataverseService borrows IOrganizationService and never disposes it. Use native ServiceClient/IOrganizationServiceAsync2 for asynchronous operations. Async methods propagate CancellationToken and reject synchronous-only services; no reflection, Task.Run or fake async fallback is provided. CrmServiceFactory.CreateClient returns a caller-owned concrete ServiceClient; failed readiness disposes the client and returns a generic error. CreateService retains its interface return; its caller still owns disposal.

Register the concrete ServiceClient with the host DI container, then resolve it into DataverseService. Scope the client to the organization's authentication identity; retain SDK thread-safety defaults and do not mutate caller identity or shared requests while concurrent operations are running. Caller controls credential selection/secret store and SDK logging; helper errors exclude credentials. Connection construction/authentication is not locally provider-qualified.

The SDK owns service-protection throttling/Retry-After handling. No wrapper operation retries. A timeout/cancellation or unknown write response does not prove nonexecution. Reconcile externally before another create/update/delete/upsert/batch submission. Request IDs correlate requests and are not a deduplication guarantee.

## Queries, paging and graphs

```csharp
using Microsoft.Xrm.Sdk.Query;
using MWTech.Dotnet.Dataverse.Helpers.Helpers;
var query = QueryHelper.New("account").WithColumns("name").OrderBy("accountid");
query.PageInfo = new PagingInfo { Count = 500 }; // Elastic tables require at most 500.
// foreach (var row in PagingHelper.RetrieveAll(service, query)) { ... }
// await foreach (var row in PagingHelper.RetrieveAllAsync(service, (QueryBase)query, 10000, token)) { ... }
var fetch = new FetchXmlBuilder("account").Aggregate("revenue", "sum", "total")
    .GroupBy("name").ToFetchExpression();
```

Choose exact columns. WithColumnsFrom includes readable SDK scalar/binary, enum and option/lookup pair types and excludes child lists; it never guesses linked primary keys. Declare an Id AttributeLogicalName or request an explicit extra key column. Paging requires an explicit deterministic order (include an actual unique key), rejects TopCount/top, resets per-enumeration state, preserves returned cookies and leaves caller query unchanged. It supports QueryExpression and FetchExpression, yields rows incrementally, stops at maxRecords and fails visibly if simple paging would exceed50,000 rows. Standard default/max page size5000; elastic callers must set500 or less. Paging is dynamic, not a consistent transaction snapshot.

Linked Select("firstname", "lastname") selects two columns. Use SelectAliased("firstname", "given_name") for an alias. Aggregate/group methods enable root aggregate=true and generate aliases when omitted. ComplexEntityMapper only uses [ChildEntity("alias", "exact_primary_key")] lists, requires parent/child IDs and deduplicates by those keys; it rejects ambiguous child projections instead of guessing the first GUID ending `id`.

BatchHelper preserves ExecuteMultiple settings ContinueOnError=false/ReturnResponses=true and individual RequestIndex/faults; it does not imply all-or-nothing, chunking or replay. It accepts1–1000 nonnull requests; organization limits can be lower. Use native ExecuteTransactionRequest when the server supports the required transaction boundary. Failure/uncertain response recovery remains application-owned.

## HTTP, diagnostics and cache

DataverseWebApiClient borrows HttpClient; host owns authentication, redirect policy, timeouts and disposal. It validates HTTPS base URLs and confines relative queries to the configured API path. Entity-set names are validated. RetrieveAsync streams JSON with case-insensitive properties/cancellation; Create/Update/Delete/ExecuteGet return caller-owned responses which must be checked and disposed. PATCH content/request is disposed after send. No HTTP write retry is provided. Deserialized object size and serialized request buffering remain caller payload-budget responsibilities; this is not a large file API.

LoggingHelper emits constant operation-stage messages without parameter values; diagnostic callback failure cannot block a request or hide its returned result. Host SDK/HTTP logging still requires a redaction policy. JSON helpers serialize attributes only and are not an Entity round-trip, authorization boundary or safe secret logger.

CacheHelper is a caller-scoped instance, fixed1024-entry maximum, validated TTL, synchronized replacement/eviction. Use a separate instance per organization/user/locale; explicitly invalidate after metadata change. MetadataHelper does not automatically cache. No distributed consistency, durable state or shared-tenant isolation is implied.

## Qualification and migration

See [migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Dataverse.Helpers/2.0.0/docs/migration.html) and [operational boundaries](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Dataverse.Helpers/2.0.0/docs/release-gates.html). Live organization authentication, throttling, metadata, transactions, throughput and recovery remain application qualification responsibilities.
