# MWTech developer documentation

Versioned guides, public API reference and independently authored examples for seventeen independently consumable MWTech NuGet packages.

Website: https://waseem852.github.io/MWTech.Documentation/

## Build and preview

Install the .NET SDK pinned in `global.json` (10.0.404), Python 3, and PowerShell 7 for package export maintenance. DocFX 2.82.0 is pinned in `dotnet-tools.json`.

```powershell
dotnet tool restore
dotnet docfx build docfx.json --warningsAsErrors --disableGitFeatures
python -c "from pathlib import Path; Path('_site/manifest.json').unlink(missing_ok=True)"
dotnet docfx serve _site
```

DocFX's internal build manifest is removed because it records local source paths; it is not needed by the website. The generated site uses relative assets and is deployed under `/MWTech.Documentation/`. `_site`, caches and compiled examples are excluded from source control. The GitHub Pages workflow builds, validates and deploys the reviewed static site with GitHub-native actions; it never publishes NuGet packages.

## Verify examples

```powershell
dotnet restore samples/Offline/Offline.csproj --locked-mode --configfile NuGet.Config
dotnet run --project samples/Offline/Offline.csproj --configuration Release
dotnet build samples/Integrations/Integrations.csproj --configuration Release
dotnet build samples/BlazorDownload/BlazorDownload.csproj --configuration Release
```

Offline uses synthetic data and local resources. Integration and Razor examples are compile-only: no live provider calls, schema changes or paid resources. See [sample scope](samples/README.md).

## Maintain a published version

1. Confirm the exact public NuGet identity/version, dependencies and redistribution rights.
2. Fetch the signed package into an isolated input directory with `tools/fetch-distributions.py`. The pinned distribution manifest fails closed on changed bytes.
3. Review authored content and each permitted package document. Record package entry, version, hash and transformation in the publication inventory. Do not copy implementation repositories or internal records.
4. Regenerate assembly/XML metadata using the documented [API pipeline](api/index.md), with only the package's public contracts included.
5. Compile affected examples, build with warnings treated as errors, validate source and generated links, and inspect the rendered artifact before pushing.
6. Verify the Pages workflow and anonymously check the deployed versioned destinations.

Existing NuGet gallery relative README anchors remain unchanged. The [document destination map](catalogue/r02-g01-documentation-map.json) records accessible versioned alternatives. Future release READMEs should use absolute versioned documentation URLs; existing packages must not be repacked.

Documentation issues: https://github.com/waseem852/MWTech.Documentation/issues
