# WebApp.Helpers 1.1.0 release notes

Published version: **MWTech.Dotnet.WebApp.Helpers 1.1.0**, compatible API upgrade from latest public 1.0.0.4. The target remains net10.0; AssemblyVersion remains 1.0.0.4. Install the complete package graph. See [migration-v1.1.md](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.WebApp.Helpers/1.1.0/docs/migration-v1.1.html) for behavioral/security corrections and caller actions.

This release carries the implementation: fail-closed bounded API-key filtering; optional native API-key authentication with validated options; correct scoped/transient configuration binding; native web-root/default-prefix file hosting; safe unstarted error clearing and started/cancelled response handling; redacted helper diagnostics; additive native ProblemDetails integration and bounded native trace correlation. Existing published signatures/defaults remain; no individual identity or tenant claims are invented.

Versioned migration and release documentation describes retained legacy call shapes and behavioral corrections. Applications must qualify the exact package dependency closure and deployed host.

Dependencies remain the ASP.NET Core10 shared framework, Microsoft.AspNetCore.OpenApi 10.0.7, Microsoft.OpenApi 2.7.5 and Newtonsoft.Json 13.0.4. Native authentication is supplied by the shared framework; no second identity, logging or tracing framework is added.

Retained limits: NoApiKey and standard AllowAnonymous govern different protection paths; shared credentials do not identify a person/tenant; strict claims Single semantics remain; the Bearer transformer declares components only and does not infer operation requirements. Explicit-root hosts must StopAsync even after failed startup before disposal. Filesystem redirection/ACLs, host-wide diagnostics, custom ProblemDetails redaction and operational acceptance remain caller-owned. No load/timing, production deployment or external integration certification is claimed.
