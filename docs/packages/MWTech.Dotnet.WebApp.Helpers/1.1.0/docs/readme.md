# MWTech.Dotnet.WebApp.Helpers

ASP.NET Core 10 helpers for API-key endpoints, error responses, configuration and public file hosting. Install the NuGet package into a net10.0 host. No application secrets belong in source or package metadata.

![Approved MWTech WebApp Helpers artwork](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.WebApp.Helpers/icon-512.png)

The approved 512px artwork uses an immutable public MWTech.Branding commit URL, qualified for anonymous access, PNG content and matching approved dimensions/bytes. The product source repository remains private. Only the 128px package icon is packed; artwork rights remain separate from the scoped source-code MIT grant.

## Installation and dependencies

Published version **1.1.0** adds native authentication and trace APIs while retaining the documented compatible call shapes. Install the exact version from public NuGet.

```powershell
dotnet add package MWTech.Dotnet.WebApp.Helpers --version 1.1.0
```

Review [migration-v1.1.md](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.WebApp.Helpers/1.1.0/docs/migration-v1.1.html) for secure key configuration, DI lifetime, public-root and error-response behavior changes. [release-notes-v1.1.md](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.WebApp.Helpers/1.1.0/docs/release-notes-v1.1.html) records the release scope. Restore the complete package dependency graph; a DLL-only replacement is unsupported.

Dependencies are ASP.NET Core's shared framework, Microsoft.AspNetCore.OpenApi10.0.7, Microsoft.OpenApi2.7.5 and Newtonsoft.Json13.0.4. Native authentication uses the shared framework. No new identity or logging engine is required.

## API keys

The existing endpoint filter keeps its constructor and defaults. It reads `SecurityConfiguration:ApiKey` unless given a fixed key or DI delegate.

```csharp
using MWTech.Dotnet.WebApp.Helpers.Extensions;
using MWTech.Dotnet.WebApp.Helpers.Filters;

app.MapGet("/integration", () => Results.Ok())
    .AddEndpointFilter(new ApiKeyFilter());
app.MapGet("/health", () => Results.Ok())
    .AddEndpointFilter(new ApiKeyFilter())
    .NoApiKey();
```

`NoApiKey()` deliberately skips only this filter. Standard `AllowAnonymous()` does not skip it. `AllowAnonymousFilter` is a pass-through; it cannot undo rejection by another filter.

For framework identity/policies, use the optional native scheme:

```csharp
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using MWTech.Dotnet.WebApp.Helpers.Authentication;
using MWTech.Dotnet.WebApp.Helpers.Extensions;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddAuthentication(ApiKeyAuthenticationOptions.DefaultScheme)
    .AddApiKey(options => options.ApiKey = builder.Configuration["SecurityConfiguration:ApiKey"]);
builder.Services.AddAuthorization();
await using var app = builder.Build();
app.UseRouting();
app.UseAuthentication();
app.UseAuthorization();
app.MapGet("/integration", () => Results.Ok()).RequireAuthorization();
app.MapGet("/health", () => Results.Ok()).AllowAnonymous();
await app.RunAsync();
```

Native authorization follows standard `AllowAnonymous()`; custom `NoApiKey()` does not bypass it. A shared key establishes an authenticated scheme with no invented user ID, roles or tenant. Applications own authorization policies, key custody/rotation, HTTPS, rate limits and proxy configuration. Register each scheme once; an optional named scheme requires matching native authentication/policy configuration.

Both paths fail closed for null/empty/whitespace authoritative or submitted keys, invalid UTF-8, control characters, commas, more than one header value and keys over **1024 UTF-8 bytes**. Comparison uses fixed-size zeroed buffers and platform constant-time comparison; this is not a measured timing side-channel certification. Header names must be HTTP tokens of at most 128 characters. No trimming or normalization of meaningful key bytes occurs. An explicit empty fixed key fails closed instead of falling back to config. Null fixed key still permits delegate/config lookup. The native options validate at startup and on options creation/reload. Errors/logs never include submitted or configured keys.

## Error responses and correlation

Register the established `ILoggerManagerService`, then choose one exception path early in the pipeline:

```csharp
app.ConfigureExceptionHandler(logger);        // native exception middleware
// Or: app.ConfigureCustomExceptionMiddleware(); // compatibility custom middleware
```

Both retain generic legacy JSON by default: `StatusCode` and `Message`, with HTTP500. Native registration preserves `"Internal Server Error."`; custom preserves `"Internal Server Error"`. Unstarted responses are cleared before writing. Custom middleware rethrows the original exception if the response started or request cancellation is signaled. Started responses cannot be replaced safely. Aborted/cancelled requests do not receive a fabricated generic500 from the custom helper.

Native ProblemDetails is additive when the host registers it. Use the native customization callback to share a bounded trace ID with sanitized helper diagnostics:

```csharp
builder.Services.AddProblemDetails(options =>
    options.CustomizeProblemDetails = context =>
        context.ProblemDetails.Extensions["traceId"] = context.HttpContext.GetRequestTraceId());
```

`GetRequestTraceId()` uses the native Activity trace ID, then a bounded native request identifier; invalid or oversized request identifiers are replaced. It does not trust arbitrary correlation headers. Native W3C `traceparent` processing stays with ASP.NET. No custom correlation header or separate tracing framework is introduced. Without the callback, the native writer retains its own Activity.Id-based `traceId`. Unsupported Accept types fall back to legacy JSON. Host custom writers/callbacks must maintain their own redaction guarantees.

Helper logs contain only a generic category and bounded trace ID. Native exception diagnostics are suppressed for **handled** exceptions. ASP.NET/Kestrel still log **unhandled and started-response exceptions**, and other host middleware/telemetry may log requests or exception details. Configure sink filtering, access and retention; this package cannot promise host-wide secret absence. Never put secrets in exception messages.

## Configuration lifetimes

`builder.RegisterConfigSection<T>(sectionName: null, lifetime: ServiceLifetime.Singleton)` keeps its signature. Missing sections and invalid lifetime values are rejected. Singleton returns/registers the same bound instance. Scoped registrations bind one fresh instance per scope; transient registrations bind on each resolve. For scoped/transient, the returned instance is a preview, not the resolved service. Existing instances do not refresh. New resolutions see current configuration; mutations to one scoped/transient object do not affect another.

For validated configuration and deliberate reload behavior, use native options:

```csharp
builder.Services.AddOptions<MyOptions>()
    .Bind(builder.Configuration.GetSection("MyOptions"))
    .Validate(options => !string.IsNullOrWhiteSpace(options.RequiredValue), "RequiredValue is required.")
    .ValidateOnStart();
```

Use `IOptions<T>`, `IOptionsSnapshot<T>` or `IOptionsMonitor<T>` according to the host's lifetime/reload needs. The compatibility helper only checks section existence, not domain validity.

## Public files

```csharp
// Before Build, only when directory browsing is deliberately required:
builder.Services.AddDirectoryBrowser();
var app = builder.Build();
app.RegisterFileServer(); // host WebRootFileProvider, normally configured wwwroot
app.RegisterFileServer(
    rootPath: Path.Combine(app.Environment.ContentRootPath, "public-assets"),
    requestPath: "assets",
    enableDirectoryBrowsing: false);
```

Omitted root now follows the host web-root provider, including a configured web root. CWD-dependent deployments must pass an explicit absolute directory. Explicit roots must exist and be absolute. Null, empty or "/" URL prefixes serve at the root; a single leading/trailing slash is normalized. Duplicate slashes, dot segments, backslashes, control characters, query/fragment or percent-encoded prefixes are rejected.

Only expose a deliberately public directory. Endpoint API-key filters do not protect static file middleware. Keep private documents outside public roots and serve them through authorized endpoints. Filesystem ACLs and reparse/symlink targets remain the host owner's responsibility; path-prefix checks do not establish protection against filesystem redirection.

The helper disposes explicit-root PhysicalFileProviders on ApplicationStopped and on synchronous registration failure; the host owns its default web-root provider. A host disposed without ever starting/stopping does not raise ApplicationStopped. For explicit-root hosts, call `await app.StopAsync()` in a finally block even if startup fails, then dispose the app. This narrow lifecycle limitation is retained to preserve the existing post-Build API; no claim of automatic cleanup on Dispose-only hosts is made.

## OpenAPI and other compatibility APIs

`BearerSecuritySchemeTransformer` declares a reusable HTTP bearer component only when that scheme is registered. It does not enforce authorization or add operation requirements. Register authorization on endpoints and review generated operations; neither a scheme declaration nor an OpenAPI UI protects an endpoint. No API-key operation inference or policy generator is added.

A host consuming OpenApi transitively and invoking AddOpenApi may need the source-generator namespace property when it receives CS9137:

```xml
<InterceptorsNamespaces>$(InterceptorsNamespaces);Microsoft.AspNetCore.OpenApi.Generated</InterceptorsNamespaces>
```

The legacy claims helpers retain Single semantics: missing or duplicate matching claims throw. This release does not turn missing security identity into a successful empty value.

## Qualification

Applications own deployment, integration, credential configuration and load qualification. The package supports native authentication, trace correlation and the documented resource/cancellation boundaries.

## License and documentation

MWTech-owned source code and associated code documentation in this package are licensed under the scoped [MIT grant](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.WebApp.Helpers/1.1.0/license.html), authorized on 4 December 2026. That grant excludes third-party dependencies, framework components, artwork, logos, trademarks and other MWTech packages. Their separate terms remain in force; see [THIRD-PARTY-NOTICES.txt](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.WebApp.Helpers/1.1.0/third-party-notices.html).

The package includes docs/readme.md, docs/migration-v1.1.md and docs/release-notes-v1.1.md, with LICENSE.txt and THIRD-PARTY-NOTICES.txt at its root. The same relative document links work in source and in the extracted package. These companion documents supply upgrade information without requiring access to the private product source repository. Repository links do not imply anonymous source access.
