# Upgrade to WebApp.Helpers 1.1.0

The compatible target is the latest published **MWTech.Dotnet.WebApp.Helpers 1.0.0.4**, targeting net10.0. Version 1.1.0 retains its named public signatures, constructor/default call shapes and assembly identity. The optional native API-key scheme and bounded trace helper are additive. Compatibility describes the supported API upgrade; it does not preserve invalid credential acceptance, incorrectly shared scoped configuration or unsafe response rewriting.

The older first release 1.0.0/net8.0 is not the compatibility target. Restore the complete 1.1.0 dependency closure and host runtime manifest; do not replace only the product DLL. AssemblyVersion remains 1.0.0.4 while the NuGet version is 1.1.0. Final package/API checks are separate from source fixture checks.

## Existing integrations

| Area | Preserved API | Upgrade action |
| --- | --- | --- |
| API-key endpoint filter | ApiKeyFilter constructor, default ApiKey header and SecurityConfiguration lookup | Provision a valid nonempty UTF-8 key of at most 1024 bytes. Blank/whitespace, controls, commas, invalid UTF-8 and multiple submitted header values fail closed. Header names must be HTTP tokens of at most 128 characters. |
| Fixed-key precedence | Fixed key, DI delegate and configuration choices | An explicitly empty fixed key fails closed; it no longer falls through to configured credentials. Use null to select the delegate/configuration path deliberately. |
| Anonymous metadata | NoApiKey and AllowAnonymousFilter remain available | NoApiKey bypasses only ApiKeyFilter. Standard AllowAnonymous does not bypass the independent filter, and a pass-through filter cannot undo a prior rejection. |
| Configuration | RegisterConfigSection signature, singleton default and return type | Singleton returns the registered instance. Scoped/transient return a preview; resolve T through the correct DI scope to use the service. Scoped instances bind once per scope; transient binds on every resolve. Existing objects retain values; new resolutions see updated configuration. Invalid lifetime or missing section fails configuration. |
| Public files | RegisterFileServer signature and directory-browsing default false | Omitted root uses the host WebRootFileProvider. CWD-dependent deployments must pass an existing absolute public directory. Null/empty or single-slash prefixes map to the URL root; invalid/ambiguous prefixes fail configuration. |
| Provider cleanup | Existing post-Build file registration | Explicit-root apps must call StopAsync in finally even when startup fails, then dispose the app. Dispose-only unstarted apps do not raise ApplicationStopped and cannot claim helper-provider cleanup. The default provider is host-owned. |
| Errors | Exception registrations, middleware constructor and legacy StatusCode/Message fields | Without native ProblemDetails registration, generic JSON/messages remain. Unstarted partial responses are cleared; started responses rethrow the original failure. Custom middleware does not fabricate500 after cancellation. Helper logs omit exception text. |
| Claims and OpenAPI | Strict Single claim lookup and reusable Bearer component transformer | Missing/duplicate matching claims still throw. A declared OpenAPI scheme does not authorize an endpoint or add protected-operation requirements. |

Keep private files outside public roots. Endpoint filters do not protect static file middleware. ACLs, symlinks/reparse targets and filesystem redirection remain host-owned. Directory browsing requires deliberate AddDirectoryBrowser registration before Build.

## Optional native authentication

Existing ApiKeyFilter callers need not migrate to a native scheme. For policy-based endpoints, register AddAuthentication(defaultScheme).AddApiKey with a trusted configuration source, add authorization services, and use UseRouting, UseAuthentication and UseAuthorization before endpoint execution. RequireAuthorization protects endpoints; standard AllowAnonymous controls native anonymous access. Custom NoApiKey metadata cannot bypass native authorization.

The shared key establishes a scheme identity only. It does not create individual user, tenant, id or role claims. Native key options fail startup/creation when invalid. Applications retain responsibility for HTTPS, key custody/rotation, proxy configuration, rate limiting and authorization policy.

## ProblemDetails and trace correlation

If the host registers AddProblemDetails, the helpers use its native writer for supported Accept types. An existing AddProblemDetails registration therefore selects the native ProblemDetails shape after upgrading; verify clients expecting the legacy StatusCode/Message shape. Unsupported Accept types use safe legacy JSON. Without registration, legacy JSON remains the default.

For exact bounded client/log correlation, configure CustomizeProblemDetails to assign the traceId extension from HttpContext.GetRequestTraceId, as shown in the readme. The native default writer otherwise assigns its own Activity.Id-based value. Arbitrary correlation headers are not trusted; native W3C propagation remains ASP.NET-owned.

Helper diagnostics contain generic failure text and a bounded native trace identifier. Native/Kestrel unhandled and started-response exception diagnostics may still contain exception details. Host middleware, writers, callbacks and sinks need their own redaction/access/retention policy. No host-wide secret-absence guarantee is provided.

## Verification and rollback

Compile retained constructor, default, named and positional calls against the exact 1.1.0 package. Qualify authentication, response-started handling, cancellation, OpenAPI generation and complete runtime dependency closure in the consuming host.

Before deployment, verify real consumer credentials, DI scopes, public roots, error media types and complete restored graph. No customer host, IIS/Linux/reverse-proxy, load or timing certification is implied. Keep the former complete deployment available for operational rollback, but do not restore insecure empty-key behavior as a mitigation. No database or persisted-format migration is performed by this package.
