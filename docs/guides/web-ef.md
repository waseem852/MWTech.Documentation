# Web authentication, errors and EF

This example combines `MWTech.Dotnet.WebApp.Helpers` 1.1.0, `MWTech.Dotnet.EntityFramework.Helpers` 2.0.0 and optional storage/idempotency providers. These registrations are examples of host wiring, not a complete application.

[!code-csharp[](../../samples/Integrations/HostSetup.cs)]

## Authentication and authorization

The host supplies the API key through its established secret mechanism. `AddApiKey` registers a native named authentication scheme; the host chooses its default scheme or policy and adds authorization. A valid key establishes scheme authentication, not an individual user or tenant identity. Add your own tenant/record authorization before selecting storage keys, database rows or idempotency scope.

The historical API-key endpoint filter and `NoApiKey` metadata are compatibility features. `NoApiKey` does not bypass native authorization. Configure deliberately public endpoints through the application's normal authorization policy; do not interpret an API-key marker as a tenant boundary.

## Error responses

Use native `AddProblemDetails`, `UseExceptionHandler` and `UseStatusCodePages` for new endpoints. Keep error bodies generic and place correlation identifiers in your approved diagnostic policy. Existing helper exception middleware preserves its legacy error shape; adopting ProblemDetails can change clients' response parsing, so treat it as a contract migration. Do not expose exception messages, request bodies or secret-bearing configuration.

## EF lifetime and migrations

The example passes scoped context lifetime and disables factory registration explicitly. `DbContext` instances are not safe to share across concurrent requests. Use factories deliberately for workloads that need independent contexts, and dispose each context it creates. The application's database provider and connection configuration are supplied through `databaseOptions`.

Apply reviewed migrations through the application's deployment process. Registration does not deploy a schema. Do not copy a startup migration shortcut into a multi-instance production deployment without ownership and concurrency controls. Idempotency schema, transactions and uncertain commits are covered in the [idempotency guide](idempotency.md).

This sample compiles but does not execute authentication, database calls or hosted endpoints. Consult Microsoft's [ASP.NET Core error handling](https://learn.microsoft.com/aspnet/core/fundamentals/error-handling?view=aspnetcore-10.0) and [EF transactions](https://learn.microsoft.com/ef/core/saving/transactions) for platform behavior.