#requires -Version 7.0
param([Parameter(Mandatory)][string]$InputsPath, [Parameter(Mandatory)][string]$PrivateEvidenceRoot)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$packageInputs = Get-Content -LiteralPath $InputsPath -Raw | ConvertFrom-Json
if (@($packageInputs.packages).Count -ne 17 -or @($packageInputs.packages.id | Select-Object -Unique).Count -ne 17) { throw 'Expected seventeen distinct published package inputs.' }
$base = [string]$packageInputs.pages_base_url
if ($base -notmatch '^https://[^/]+/[^/]+/$') { throw 'An absolute HTTPS Pages base URL is required.' }
$allowlist = [Collections.Generic.List[object]]::new()
$catalogue = [Collections.Generic.List[object]]::new()
$mapping = [Collections.Generic.List[object]]::new()
$current = $null
function Hash-Bytes([byte[]]$bytes) { [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)) }
function Entry-Bytes($entry) {
  if (!$entry -or $entry.Length -gt 16777216) { throw 'Missing or excessive export entry.' }
  $source = $entry.Open(); $buffer = [IO.MemoryStream]::new()
  try { $source.CopyTo($buffer); $buffer.ToArray() } finally { $source.Dispose(); $buffer.Dispose() }
}
function Text-Bytes([string]$text) { [Text.UTF8Encoding]::new($false).GetBytes($text.Replace("`r`n","`n")) }
function Write-Public([string]$path, [byte[]]$bytes, [string]$entry, [string]$entryHash, [string]$transformation) {
  $path = $path.Replace('\','/')
  if ($path -notmatch '^(catalogue/|docs/packages/|assets/packages/|legal/packages/)' -or $path -match '(^|/)\.\.(/|$)') { throw 'Output is outside the explicit package-export ownership.' }
  $target = [IO.Path]::GetFullPath((Join-Path $root $path))
  if (!$target.StartsWith($root + [IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Output path escapes repository.' }
  if (@($allowlist | Where-Object public_path -EQ $path).Count) { throw 'Duplicate output path.' }
  New-Item -ItemType Directory -Path (Split-Path $target) -Force | Out-Null
  [IO.File]::WriteAllBytes($target,$bytes)
  $allowlist.Add([ordered]@{ public_path=$path; output_sha256=(Hash-Bytes $bytes); output_size=$bytes.Length; package_id=$(if($current){$current.id}else{$null}); version=$(if($current){$current.version}else{$null}); path_in_package=$entry; input_entry_sha256=$entryHash; input_archive_sha256=$(if($current){$current.input_sha256}else{$null}); transformation=$transformation })
}
function Resolve-Entry([string]$source, [string]$target) {
  $uri = [Uri]::new([Uri]('https://package.invalid/' + $source),$target)
  if ($uri.Host -ne 'package.invalid') { throw 'Expected a package-relative target.' }
  [Uri]::UnescapeDataString($uri.AbsolutePath).TrimStart('/')
}
function Doc-Path([string]$entry) { 'docs/packages/' + $current.id + '/' + $current.version + '/' + $entry }
function Page-Url([string]$entry) { $base + (Doc-Path $entry).Replace('.md','.html') }
function Apply-Curation([string]$text,[string]$entry) {
  $fences = [Collections.Generic.List[string]]::new()
  $text = [regex]::Replace($text,'(?ms)^```[^\n]*\n.*?^```[^\n]*',[Text.RegularExpressions.MatchEvaluator]{ param($m) $fences.Add($m.Value); "@@CODE_FENCE_$($fences.Count-1)@@" })
  foreach ($rule in @($packageInputs.curation_rules | Where-Object { $_.package_id -eq $current.id -and $_.entry -eq $entry })) {
    $text = [regex]::Replace($text,[string]$rule.pattern,[string]$rule.replacement)
  }
  foreach ($url in @($packageInputs.private_repository_urls)) { $text = $text.Replace([string]$url,(Page-Url 'index.md')) }
  $text = [regex]::Replace($text,'(?<image>!?)\[(?<label>[^\]]+)\]\((?<target>[^\)]+)\)',[Text.RegularExpressions.MatchEvaluator]{
    param($m)
    $target = $m.Groups['target'].Value
    if ($target -match '^(https?://|mailto:|#)') { return $m.Value }
    $resolved = Resolve-Entry $entry $target
    if (!$entryUrls.ContainsKey($resolved)) { throw "A copied document target is not allowlisted: $resolved" }
    $m.Groups['image'].Value + '[' + $m.Groups['label'].Value + '](' + $entryUrls[$resolved] + ')'
  })
  for ($i=0; $i -lt $fences.Count; $i++) { $text = $text.Replace("@@CODE_FENCE_$i@@",$fences[$i]) }
  foreach ($rule in @($packageInputs.literal_curation_rules | Where-Object { $_.package_id -eq $current.id -and $_.entry -eq $entry })) {
    $text = $text.Replace([string]$rule.original,[string]$rule.replacement)
  }
  if ($packageInputs.public_markdown_block_pattern -and $text -match [string]$packageInputs.public_markdown_block_pattern) { throw "Unreviewed private/stale source reference remains in $($current.id)/$entry" }
  $text
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
foreach ($p in $packageInputs.packages | Sort-Object id) {
  $current = $p
  if ($p.id -notmatch '^MWTech(?:\.[A-Za-z]+)+$' -or $p.version -notmatch '^\d+\.\d+\.\d+$' -or (Get-FileHash -LiteralPath $p.input_path -Algorithm SHA256).Hash -ne $p.input_sha256) { throw 'Unapproved package input identity or bytes.' }
  if ([IO.Path]::GetFullPath($p.input_path).StartsWith($root + [IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Package inputs must stay outside public source.' }
  $zip = [IO.Compression.ZipFile]::OpenRead($p.input_path)
  try {
    $nuspecs = @($zip.Entries | Where-Object FullName -Like '*.nuspec')
    if ($nuspecs.Count -ne 1) { throw 'Expected one package manifest.' }
    $nsBytes = Entry-Bytes $nuspecs[0]
    [xml]$xml = [Text.Encoding]::UTF8.GetString($nsBytes).TrimStart([char]0xFEFF)
    $m = $xml.package.metadata
    if ([string]$m.id -ne $p.id -or [string]$m.version -ne $p.version -or !$zip.GetEntry('.signature.p7s')) { throw 'Published signed package metadata differs.' }
    $readmeEntry = [string]$m.readme
    $readmeBytes = Entry-Bytes $zip.GetEntry($readmeEntry)
    $readme = [Text.Encoding]::UTF8.GetString($readmeBytes).TrimStart([char]0xFEFF)
    $links = @([regex]::Matches($readme,'!?\[(?<label>[^\]]+)\]\((?<target>[^\)]+)\)') | Where-Object { $_.Groups['target'].Value -notmatch '^(https?://|mailto:|#)' })
    $selected = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $null = $selected.Add($readmeEntry)
    foreach ($link in $links) {
      $entry = Resolve-Entry $readmeEntry $link.Groups['target'].Value
      if (!$zip.GetEntry($entry)) { throw "Published documentation target missing: $entry" }
      if ($entry.EndsWith('.md',[StringComparison]::OrdinalIgnoreCase)) { $null=$selected.Add($entry) }
    }
    foreach ($extra in @($packageInputs.extra_markdown | Where-Object package_id -EQ $p.id)) {
      if (!$readme.Contains([string]$extra.entry) -or !$zip.GetEntry([string]$extra.entry)) { throw 'Extra guide is not supported by package README and bytes.' }
      $null = $selected.Add([string]$extra.entry)
    }
    $legal = @($zip.Entries | Where-Object FullName -Match '(^|/)(LICENSE|LICENCE|THIRD[-_]PARTY[-_]NOTICES|NOTICE)(\.[^/]*)?$')
    $licenceNode = $m.SelectSingleNode('*[local-name()="license"]')
    $licenceType = $licenceNode.GetAttribute('type'); $licenceValue = $licenceNode.InnerText
    $licenceId = if ($licenceType -eq 'expression') { $licenceValue } else { 'MIT' }
    $entryUrls = @{}
    foreach ($entry in $selected) { $entryUrls[$entry] = Page-Url $entry }
    $licenceFiles = @(); $noticeFiles = @()
    foreach ($entry in $legal) {
      $bytes = Entry-Bytes $entry
      $public = 'legal/packages/' + $p.id + '/' + $p.version + '/' + $entry.Name
      Write-Public $public $bytes $entry.FullName (Hash-Bytes $bytes) 'Exact original published legal bytes; separate upstream/copyright/artwork terms preserved.'
      $link = $base + $public
      if ($entry.Name -match '^LICEN[CS]E') { $licenceFiles += $link; $entryUrls[$entry.FullName] = Page-Url 'license.md' }
      else { $noticeFiles += $link; $entryUrls[$entry.FullName] = Page-Url 'third-party-notices.md' }
    }
    if (!$licenceFiles.Count) { throw 'Original owning-code license must be present.' }
    foreach ($entry in $selected | Sort-Object) {
      $bytes = Entry-Bytes $zip.GetEntry($entry)
      $text = Apply-Curation ([Text.Encoding]::UTF8.GetString($bytes).TrimStart([char]0xFEFF)) $entry
      Write-Public (Doc-Path $entry) (Text-Bytes $text) $entry (Hash-Bytes $bytes) 'Reviewed published Markdown; stale/private prose curated and relative targets rewritten to versioned absolute Pages URLs. Code APIs preserved.'
    }
    $iconEntry = $zip.GetEntry([string]$m.icon); $icon = Entry-Bytes $iconEntry
    $iconPath = 'assets/packages/' + $p.id + '/' + $p.version + '/icon.png'
    Write-Public $iconPath $icon $iconEntry.FullName (Hash-Bytes $icon) 'Exact approved published NuGet icon bytes; no artwork redesign or source-code relicensing.'
    $images = @([regex]::Matches($readme,'!\[[^\]]*\]\((https?://[^\)]+)\)') | ForEach-Object { $_.Groups[1].Value })
    $art = if ($images.Count) { $images[0] } else { $base + $iconPath }
    $assemblies = foreach ($entry in $zip.Entries | Where-Object FullName -Match '^lib/[^/]+/MWTech[^/]*\.dll$' | Sort-Object FullName) {
      $docEntry = $zip.GetEntry([IO.Path]::ChangeExtension($entry.FullName,'.xml'))
      [ordered]@{name=[IO.Path]::GetFileNameWithoutExtension($entry.Name);target_framework=$entry.FullName.Split('/')[1];path_in_package=$entry.FullName;sha256=(Hash-Bytes (Entry-Bytes $entry));xml_path_in_package=$(if($docEntry){$docEntry.FullName}else{$null});xml_sha256=$(if($docEntry){Hash-Bytes (Entry-Bytes $docEntry)}else{$null});xml_documentation_available=($null -ne $docEntry)}
    }
    $tfms = @($assemblies.target_framework | Sort-Object -Unique)
    $dependencies = @($m.dependencies.group | ForEach-Object { $framework=[string]$_.targetFramework; foreach($dep in @($_.dependency)){if($dep.id){[ordered]@{id=[string]$dep.id;version_range=[string]$dep.version;target_framework=$framework}}} })
    $frameworkRefs = @($m.frameworkReferences.group | ForEach-Object { $framework=[string]$_.targetFramework; foreach($ref in @($_.frameworkReference)){if($ref.name){[ordered]@{name=[string]$ref.name;target_framework=$framework}}} })
    $install = 'dotnet add package ' + $p.id + ' --version ' + $p.version
    $guides = @($selected | Where-Object { $_ -ne $readmeEntry } | Sort-Object)
    $guideLinks = @("- [Package usage]($(Page-Url $readmeEntry))", "- [API reference]($($base)api/index.html)") + @($guides | ForEach-Object { '- [' + [IO.Path]::GetFileNameWithoutExtension($_) + '](' + (Page-Url $_) + ')' })
    $licenseBody = "# License for $($p.id) $($p.version)`n`nOwning code license: **$licenceId**.`n`n" + (($licenceFiles | ForEach-Object { '- [Original published license](' + $_ + ')' }) -join "`n") + "`n`nCopied package documentation retains its original package licensing. Site-owned code licensing does not relicense these texts, dependencies, artwork or trademarks.`n"
    $noticeBody = "# Third-party notices for $($p.id) $($p.version)`n`n" + $(if($noticeFiles.Count){($noticeFiles | ForEach-Object { '- [Original published notice](' + $_ + ')' }) -join "`n"}else{'No standalone notice file was supplied in this package. Dependencies retain their original published terms.'}) + "`n`nPreserve applicable upstream copyrights and license notices when redistributing dependencies or runtimes. Artwork has separate rights.`n"
    Write-Public (Doc-Path 'license.md') (Text-Bytes $licenseBody) $licenceNode.InnerText $null 'Generated license navigation; original published license bytes remain separately linked.'
    Write-Public (Doc-Path 'third-party-notices.md') (Text-Bytes $noticeBody) $null $null 'Generated notice navigation; does not replace or relicense original notices.'
    $dependencyTable = if($dependencies.Count){"| Dependency | Version range | Target framework |`n|---|---|---|`n"+(@($dependencies|ForEach-Object{'| '+$_.id+' | '+$_.version_range+' | '+$_.target_framework+' |'}) -join "`n")}else{'No external NuGet runtime dependencies are declared.'}
    $summary = [string]$m.description
    foreach($url in @($packageInputs.private_repository_urls)){$summary=$summary.Replace([string]$url,(Page-Url 'index.md'))}
    $index = "# $($p.id)`n`n![Package icon]($($base+$iconPath))`n`nVersion **$($p.version)**. Targets: **$($tfms -join ', ')**.`n`n$summary`n`n## Install`n`n``````powershell`n$install`n```````n`n## Guides`n`n$($guideLinks -join "`n")`n- [License]($(Page-Url 'license.md'))`n- [Third-party notices]($(Page-Url 'third-party-notices.md'))`n`n## Dependencies`n`n$dependencyTable`n"
    Write-Public (Doc-Path 'index.md') (Text-Bytes $index) $nuspecs[0].FullName (Hash-Bytes $nsBytes) 'Generated versioned package overview from exact public NuGet metadata.'
    $toc = "- name: Overview`n  href: index.md`n- name: Usage`n  href: $readmeEntry`n" + (@($guides|ForEach-Object{"- name: $([IO.Path]::GetFileNameWithoutExtension($_))`n  href: $_`n"}) -join '') + "- name: License`n  href: license.md`n- name: Third-party notices`n  href: third-party-notices.md`n"
    Write-Public (Doc-Path 'toc.yml') (Text-Bytes $toc) $nuspecs[0].FullName (Hash-Bytes $nsBytes) 'Generated navigation limited to allowlisted versioned package pages.'
    $catalogue.Add([ordered]@{id=$p.id;version=$p.version;title=$(if($m.title){[string]$m.title}else{$p.id});summary=$summary;target_frameworks=$tfms;docs_path=(Doc-Path 'index.md');documentation_url=(Page-Url 'index.md');readme_path=(Doc-Path $readmeEntry);icon_path=$iconPath;icon_sha256=(Hash-Bytes $icon);artwork_url=$art;nuget_url=('https://www.nuget.org/packages/'+$p.id+'/'+$p.version);install_commands=@($install);dependencies=$dependencies;framework_references=$frameworkRefs;license=[ordered]@{type=$licenceType;value=$licenceValue;identifier=$licenceId;original_license_urls=$licenceFiles;original_notice_urls=$noticeFiles;artwork_excluded=$true};api_metadata=[ordered]@{reference_url=($base+'api/index.html');assemblies=@($assemblies);xml_documentation_available=(@($assemblies|Where-Object xml_documentation_available).Count -gt 0)};provenance=[ordered]@{source='Published signed NuGet package';input_sha256=$p.input_sha256;input_size=$p.input_size;readme_path_in_package=$readmeEntry;readme_sha256=(Hash-Bytes $readmeBytes)}})
    $g01 = @($packageInputs.gallery_packages | Where-Object id -EQ $p.id)
    if($g01.Count -eq 1 -and @($g01[0].broken_relative_readme_links).Count){
      $ordinal=0
      foreach($link in $links){
        $label=$link.Groups['label'].Value; $target=$link.Groups['target'].Value
        if (@($g01[0].broken_relative_readme_links|Where-Object label -EQ $label).Count -eq 0){throw 'Source label not present in reviewed gallery issue.'}
        $entry=Resolve-Entry $readmeEntry $target; $bytes=Entry-Bytes $zip.GetEntry($entry); $url=$entryUrls[$entry]
        $publicPath=$url.Substring($base.Length).Replace('.html','.md')
        $mapping.Add([ordered]@{package_id=$p.id;version=$p.version;occurrence_index=$ordinal;original_readme_label=$label;original_readme_target=$target;declared_readme_path=$readmeEntry;path_in_package=$entry;input_entry_sha256=(Hash-Bytes $bytes);input_archive_sha256=$p.input_sha256;public_path=$publicPath;public_url=$url;target_kind=$(if($entry.EndsWith('.md')){'package-markdown'}else{'original-legal-wrapper'});original_gallery_href='';gallery_status='Existing published gallery anchor remains empty; this versioned documentation page supplies the intended target.'})
        $ordinal++
      }
      if($ordinal -ne @($g01[0].broken_relative_readme_links).Count){throw 'Gallery/source relative anchor occurrence counts differ.'}
    }
  } finally { $zip.Dispose() }
}
$current=$null
if($catalogue.Count -ne 17 -or $mapping.Count -ne 20){throw 'Expected17 published packages and20 exact gallery issue occurrences.'}
Write-Public 'catalogue/packages.json' (Text-Bytes ([ordered]@{schema_version=1;packages=@($catalogue)}|ConvertTo-Json -Depth 30)) $null $null 'Generated catalogue from seventeen reviewed published package manifests.'
Write-Public 'catalogue/r02-g01-documentation-map.json' (Text-Bytes ([ordered]@{schema_version=1;occurrence_count=20;unique_target_count=18;affected_package_count=9;mappings=@($mapping)}|ConvertTo-Json -Depth 15)) $null $null 'Exact source-label/href occurrence mapping; no private paths or evidence contents.'
$landing="# Package catalogue`n`nSeventeen published packages with versioned usage, migration, API and licensing references.`n`n| Package | Version | Target frameworks |`n|---|---|---|`n"+(@($catalogue|ForEach-Object{'| ['+$_.id+']('+ $_.documentation_url+') | '+$_.version+' | '+($_.target_frameworks -join ', ')+' |'}) -join "`n")+"`n"
Write-Public 'docs/packages/index.md' (Text-Bytes $landing) $null $null 'Generated public package landing page; unpublished/held packages are excluded.'
$topToc="- name: Package catalogue`n  href: index.md`n"+(@($catalogue|ForEach-Object{"- name: $($_.id) $($_.version)`n  href: $($_.id)/$($_.version)/index.md`n  items:`n  - name: Versioned guides`n    href: $($_.id)/$($_.version)/toc.yml`n"}) -join '')
Write-Public 'docs/packages/toc.yml' (Text-Bytes $topToc) $null $null 'Generated navigation for the seventeen versioned sections only.'
New-Item -ItemType Directory -Path $PrivateEvidenceRoot -Force | Out-Null
$privatePath=Join-Path $PrivateEvidenceRoot 'public-export-allowlist.json'
if(Test-Path -LiteralPath $privatePath){throw 'Use a new private export evidence directory; prior reviews must be retained.'}
$publicProof=@($allowlist|ForEach-Object{[ordered]@{public_path=$_.public_path;output_sha256=$_.output_sha256;package_id=$_.package_id;version=$_.version;path_in_package=$_.path_in_package;input_entry_sha256=$_.input_entry_sha256;input_archive_sha256=$_.input_archive_sha256;transformation=$_.transformation}})
Write-Public 'catalogue/package-export-provenance.json' (Text-Bytes ([ordered]@{schema_version=1;files=$publicProof}|ConvertTo-Json -Depth 30)) $null $null 'Generated package export provenance; self excluded to avoid recursive hashes.'
$toolBytes=[IO.File]::ReadAllBytes($PSCommandPath)
$allowlist.Add([ordered]@{public_path='tools/ExportPackages.ps1';output_sha256=(Hash-Bytes $toolBytes);output_size=$toolBytes.Length;package_id=$null;version=$null;path_in_package=$null;input_entry_sha256=$null;input_archive_sha256=$null;transformation='Reviewed original site-owned exporter; private paths and curation inputs remain external.'})
[ordered]@{schema_version=1;created_utc=[DateTime]::UtcNow.ToString('O');public_root=$root;private_input_manifest=[IO.Path]::GetFullPath($InputsPath);package_count=17;gallery_occurrences=20;files=@($allowlist);source_repositories_mutated=$false;scope='Owned package catalogue/docs/assets/legal export and exporter only; root combines other reviewed site/API/validation files separately.'}|ConvertTo-Json -Depth 30|Set-Content -LiteralPath $privatePath -Encoding UTF8
Write-Output 'Exported17 published package sections and20 exact gallery mappings; original source packages unchanged. Public content still requires independent review before push.'