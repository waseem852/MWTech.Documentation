#requires -Version 7.0
param(
    [Parameter(Mandatory)][string]$ExtractionReceiptPath,
    [Parameter(Mandatory)][string]$ReferenceReceiptPath,
    [Parameter(Mandatory)][string]$PrivateRunDirectory,
    [Parameter(Mandatory)][string]$DocfxDll
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$publicApi = Join-Path $root 'api'
$run = [IO.Path]::GetFullPath($PrivateRunDirectory)
if ($run.StartsWith($root + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'Raw metadata and package inputs must remain outside public source.' }
if (Test-Path -LiteralPath $run) { throw 'Use a fresh private run directory; prior generation evidence is retained.' }
$receipts = @(Get-Content -LiteralPath $ExtractionReceiptPath -Raw -Encoding UTF8 | ConvertFrom-Json)
$references = @(Get-Content -LiteralPath $ReferenceReceiptPath -Raw -Encoding UTF8 | ConvertFrom-Json)
if ($receipts.Count -ne 17 -or @($receipts.id | Sort-Object -Unique).Count -ne 17) { throw 'This publication scope requires seventeen unique exact package identities.' }
function Hash-File([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
$primary = @()
foreach ($package in $receipts) {
    $dll = @($package.files | Where-Object entry -Like 'lib/net10.0/*.dll')
    $xml = @($package.files | Where-Object entry -Like 'lib/net10.0/*.xml')
    if ($dll.Count -ne 1 -or $xml.Count -gt 1 -or ($xml.Count -eq 0 -and $package.id -ne 'MWTech.DataProtection')) { throw 'Unexpected own primary DLL/XML extraction.' }
    if ([IO.Path]::GetFileName($dll[0].path) -ne ($package.id + '.dll')) { throw 'Assembly/package identity mismatch.' }
    foreach ($file in @($dll) + @($xml)) {
        if (!(Test-Path -LiteralPath $file.path -PathType Leaf) -or (Hash-File $file.path) -ne $file.sha256) { throw 'Extracted public API input bytes changed.' }
        if ([IO.Path]::GetFullPath($file.path).StartsWith($root + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'Downloaded binaries must remain outside public source.' }
    }
    $primary += $dll[0].path
}
foreach ($reference in $references) {
    if (!$reference.package -or $reference.name -like 'MWTech*' -or (Hash-File $reference.private_copy_path) -ne $reference.sha256) { throw 'Reference must be a verified public dependency compile asset, never a private regression assembly.' }
}
$primaryDirectories = @($primary | ForEach-Object { [IO.Path]::GetDirectoryName($_) } | Sort-Object -Unique)
$referenceDirectories = @($references | ForEach-Object { [IO.Path]::GetDirectoryName($_.private_copy_path) } | Sort-Object -Unique)
if ($primaryDirectories.Count -ne 1 -or $referenceDirectories.Count -ne 1) { throw 'Use isolated primary and dependency-reference directories.' }
New-Item -ItemType Directory -Path $run | Out-Null
$config = @{
    metadata = @(@{
        src = @(@{ src=$primaryDirectories[0]; files=@($primary | ForEach-Object { [IO.Path]::GetFileName($_) }) })
        references = @(@{ src=$referenceDirectories[0]; files=@($references.name) })
        dest = (Join-Path $run 'raw')
        includePrivateMembers = $false
        includeExplicitInterfaceImplementations = $false
        disableGitFeatures = $true
        shouldSkipMarkup = $true
        namespaceLayout = 'nested'
        memberLayout = 'samePage'
    })
}
$configPath = Join-Path $run 'metadata.json'
$config | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $configPath -Encoding UTF8
& dotnet $DocfxDll metadata $configPath --warningsAsErrors --log (Join-Path $run 'metadata-log.json') *> (Join-Path $run 'metadata-output.txt')
if ($LASTEXITCODE -ne 0) { throw 'Native DocFX metadata failed or warned; inspect the retained private log.' }
$generated = @(Get-ChildItem -LiteralPath (Join-Path $run 'raw') -Filter '*.yml' -File)
if (!$generated.Count -or !$generated.Where({ $_.Name -eq 'toc.yml' }).Count) { throw 'Native API output or table of contents missing.' }
$unsafePattern = '(?im)^  (source|remote):|(?<![a-z0-9])[a-z]:[\\/]|/(home|users)/|(?:workspace|private[-_]evidence)[/\\]|github\.com/[^/\s]+/[^/\s]+'
foreach ($file in $generated) {
    if ([IO.File]::ReadAllText($file.FullName) -match $unsafePattern) { throw 'Generated metadata contains forbidden source/navigation/private-path content.' }
}
New-Item -ItemType Directory -Force $publicApi | Out-Null
foreach ($file in $generated) { Copy-Item -LiteralPath $file.FullName -Destination (Join-Path $publicApi $file.Name) }
$tocPath = Join-Path $publicApi 'toc.yml'
$toc = [IO.File]::ReadAllText($tocPath)
$toc = [regex]::Replace($toc, '(?m)^items:\s*$', "items:`n- name: API overview`n  href: index.md", 1)
[IO.File]::WriteAllText($tocPath, $toc, [Text.UTF8Encoding]::new($false))
$receipt = @{ packages=17; primary_assemblies=$primary.Count; dependency_references=$references.Count; public_yaml_files=$generated.Count; native_metadata_exit=0; warnings=0; errors=0; private_source_navigation_fields=0; package_binaries_published=$false }
$receipt | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $run 'public-api-generation-receipt.json') -Encoding UTF8
Write-Host "PASS: native assembly-only API metadata, seventeen own primary inputs; $($generated.Count) privacy-checked public YAML files. No binaries or private evidence copied."