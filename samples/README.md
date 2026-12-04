# Public samples

Run commands from the documentation repository root with .NET SDK 10.0.404. Projects use exact public NuGet versions and committed dependency lock files. The source examples are independently authored for this documentation repository.

```powershell
dotnet run --project samples/Offline/Offline.csproj
dotnet build samples/Integrations/Integrations.csproj
dotnet build samples/BlazorDownload/BlazorDownload.csproj
```

`Offline` executes synthetic CSV/XLSX mapping, one unique temporary local file, process-local idempotency, Common extensions, local Dataverse mapping and disabled email. It closes the local reader before deleting its one file and removing the empty temporary directory. No provider credentials or network sends are used. Expected final output: `All offline checks passed.`

`Integrations` compiles host registration, native API-key authentication, EF/provider wiring, the email adapter, OneSignal submission signatures, existing-key protection and event publication. It has no executable entry point. Do not call provider-facing methods until your application has authorized credentials, destinations, audience, storage and schema.

`BlazorDownload` compiles a Razor component plus native and packaged download methods. It is not a running Blazor app. Copy the component/script into an application with an interactive render mode and its established asset/base-path conventions. Browser transfers were not executed in the sample qualification.

No live Azure, CRM, SMTP, Graph, SendGrid, push, SMS, paid infrastructure or production database operations are performed. See [scenario guides](../docs/guides/index.md) and the [qualification summary](../docs/assurance/MWD-D01/05-snippet-qualification.json).