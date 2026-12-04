# Getting started

Choose the package that owns the capability you need. These libraries are independently consumable; the catalogue is not a required bundle. Start with the [versioned package catalogue](packages/index.md), then use the [scenario guides](guides/index.md) and [API reference](../api/index.md) for the exact version.

## Install an exact version

For a .NET 10 console application using bounded CSV/XLSX mapping:

```powershell
dotnet new console --framework net10.0 --name ImportExample
cd ImportExample
dotnet add package MWTech.Dotnet.DataImportExport --version 0.1.0
```

Keep package versions explicit. Check each package's target frameworks and dependency requirements before adding it to an existing application. WebApp Helpers is documented at 1.1.0; the stable helper packages are documented at 2.0.0; the new storage, import/export and idempotency packages are at 0.1.0. Reference libraries have their own version history.

## Run a safe example

The public documentation repository contains small examples with exact package references and lock files:

```powershell
dotnet run --project samples/Offline/Offline.csproj
dotnet build samples/Integrations/Integrations.csproj
dotnet build samples/BlazorDownload/BlazorDownload.csproj
```

Run these commands from the documentation repository root. `Offline` uses synthetic CSV/XLSX, a unique temporary local directory, in-memory duplicate prevention, local Dataverse entity mapping and disabled email. It does not contact a provider. `Integrations` and `BlazorDownload` are compile-only libraries; they do not launch a service or provision infrastructure.

The [qualification summary](assurance/MWD-D01/05-snippet-qualification.json) distinguishes compilation from execution. A successful build does not establish deployment readiness, live provider acceptance or delivery.

## Before integrating

Decide who owns authentication, tenant/record authorization, secrets, database migrations, stream disposal and uncertain-outcome reconciliation. Use [security guidance](security.md) alongside the scenario guide. Do not copy placeholder addresses into live sends or put secrets into checked-in configuration.