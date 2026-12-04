# Public API reference generation

DocFX 2.82.0 generates reference YAML directly from the exact public package assemblies and their packaged XML documentation. This repository contains reviewed reference YAML, not package DLLs, PDBs, private implementation source or raw generation evidence.

Run `Generate-Api.ps1` with private extraction/reference receipts, a fresh private run directory and the pinned DocFX DLL. The generator requires the seventeen-package scope, validates extracted hashes, uses only own primary net10 assemblies as inputs, resolves public dependency compile metadata separately, treats native warnings as errors and rejects private paths or source-navigation fields before copying YAML to `api/`. The native `references` option is a file-mapping object in this pinned version, verified against its published source.

`ApiMetadata.csproj` independently inventories declared public/protected PE metadata without executing assemblies or reading IL bodies. Its input is a private JSON array of PackageId, Version, Framework, AssemblyPath and Sha256. Compare the result with DocFX items; compiler extension markers, record clone machinery and enum backing fields require explicit disposition rather than a universal completeness claim.

The primary reference uses one framework per package to avoid duplicate UIDs. Dataverse's net8 input is generated and compared separately. DataProtection 0.2.0 has no XML documentation in its public package, so its signatures remain available without invented summaries. Other package and synthesized-member summary gaps are reported in the public API coverage record.
## Reproducing a reference update

1. Start from `catalogue/distributions.json`: it records the seventeen exact public package IDs, versions, HTTPS package URLs and expected SHA256 values. Download those exact distributions into an isolated directory outside this repository and verify every hash before extraction. No private product checkout is required.
2. Extract only each package's own `lib/net10.0/<PackageId>.dll` and adjacent XML file into a common private primary directory. Keep PDBs and implementation source out. Retain Dataverse's net8 DLL/XML in a separate alternate directory. DataProtection's public distribution has no XML file; record its absence without substituting private comments.
3. Create a temporary net10.0 PackageReference project outside public source with those exact package versions. Restore using the repository's public NuGet.Config, retain a packages.lock.json and hashes, then select transitive **package compile DLL assets** from project.assets.json. Copy those reference DLLs into a separate private directory; exclude own primary DLLs and project/regression outputs. References are used only to resolve declarations, never to generate third-party API pages.
4. Record an extraction receipt JSON array with `id`, `version`, and `files`. Each file records the exact package `entry`, private `path`, `size` and `sha256`. Record a separate dependency receipt array with `name`, restored `package` identity, `private_copy_path` and `sha256`. These local receipt paths are arguments, never committed workstation identifiers.
5. Run the pinned generator, for example with PowerShell7:

   ```powershell
   ./tools/ApiMetadata/Generate-Api.ps1 `
     -ExtractionReceiptPath $extractionReceipt `
     -ReferenceReceiptPath $dependencyReceipt `
     -PrivateRunDirectory $freshPrivateRun `
     -DocfxDll $pinnedDocfxDll
   ```

6. Independently run the PE inventory with a private array containing `PackageId`, `Version`, `Framework`, `AssemblyPath` and `Sha256`. Compare public/protected type IDs and member/overload groups against ManagedReference **items**, excluding TOC and external-reference UIDs. Class explicit-interface projections are disabled; dispatch remains documented through public interfaces. Check the alternate Dataverse UID/declaration surface separately, without publishing duplicate-framework UIDs.
7. Update the public coverage record and API overview from actual results. Preserve missing XML summaries and compiler-artifact dispositions. Run `dotnet docfx docfx.json`, review warnings, API navigation/search and generated HTML, and apply the publication privacy allowlist before a documentation update is pushed.

Commit only the reviewed API reference YAML/overview, generator sources, tooling pins and public-safe coverage. Package binaries, transitive DLLs, raw metadata/configuration/logs, lockfiles containing local paths and detailed proof remain private. Regeneration is a reviewed documentation update; existing published package bytes are never rebuilt or edited for it.