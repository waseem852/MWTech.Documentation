# MWTech.Dotnet.Blazor.Helpers

![MWTech Blazor Helpers](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.Blazor.Helpers/icon-512.png)

Small helpers for interactive .NET 10 Blazor applications: browser prompts and bounded byte/stream downloads. Spreadsheet generation belongs to an optional application dependency such as `MWTech.Dotnet.DataImportExport`; this package contains no spreadsheet engine.

## Install and hosting

Use a PackageReference to `MWTech.Dotnet.Blazor.Helpers` version `2.0.0`. Downloads import their shipped modules automatically. The historical `SyncfusionHelper` API and `js/SyncfusionUtilities.js` global-script route were removed in this major release; see the migration guide before upgrading callers that used them.

Call JS only after interactive rendering (`OnAfterRenderAsync`, or an interactive event handler). Static SSR/prerender has no JS runtime. Use normal Razor class library static asset hosting (`MapStaticAssets` in a Blazor Web App). For a subpath host, set the matching `<base href="/your-path/" />`. Do not register interop owners as singletons: an Interactive Server runtime belongs to one circuit. Prefer one component-owned instance as below, or a scoped instance owned by DI (do not also dispose borrowed DI services).

```razor
@implements IAsyncDisposable
@inject Microsoft.JSInterop.IJSRuntime JS
@using MWTech.Dotnet.Blazor.Helpers
@using MWTech.Dotnet.Blazor.Helpers.Extensions
@using System.Text

<button @onclick="Ask">Ask</button>
<button @onclick="Download">Download</button>
<p>@answer</p>

@code {
    private ExampleJsInterop? prompt;
    private string? answer;

    protected override void OnAfterRender(bool firstRender)
    {
        if (firstRender) prompt = new ExampleJsInterop(JS);
    }

    private async Task Ask()
    {
        if (prompt is not null) answer = await prompt.Prompt("Your name?");
    }

    private async Task Download()
    {
        using MemoryStream stream = new(Encoding.UTF8.GetBytes("مرحبا"));
        await JS.SaveAsStreamAsync("report.txt", stream);
    }

    public async ValueTask DisposeAsync()
    {
        if (prompt is not null) await prompt.DisposeAsync();
    }
}
```

The prompt returns null on user cancellation. Prompt initialization failures propagate and may be retried by a later call. Calls and disposal are serialized; use after disposal rejects. Only expected `JSDisconnectedException` is ignored during teardown; application error handling still owns runtime failures.

## Downloads and resources

`await JS.SaveAs("report.bin", bytes)` retains its CLR signature and undefined/null JS result. It uses native optimized byte-array interop without a Base64 copy. `SaveAsStreamAsync` accepts a readable, seekable stream, consumes its remaining bytes, and leaves it open. Keep inputs unchanged until the call finishes. Both paths reject more than 250,000,000 bytes; this is a protective ceiling, not a tested capacity guarantee. The browser still buffers all file data; use an authorized server download URL for large files and static SSR. Names must be nonempty and contain neither path separators nor control characters.

Cancellation is honored before module import and before transfer starts. Once transfer starts, the helper awaits it instead of abandoning a stream the caller might dispose. Native JS interop timeouts and disconnected circuits still fail; a fault does not prove the browser stopped reading or prove that no file was downloaded. Do not retry automatically. Host download authorization, input size/concurrency policy, scanning and content type policy remain application responsibilities. Temporary anchors and object URLs are released even when the browser click fails.

Use native `InputFile`/`IBrowserFile.OpenReadStream(maxAllowedSize, cancellationToken)` for uploads. Enforce bounds before copying, never trust the browser filename/size/content type, dispose streams, and perform server-side validation/authorization and malware policy before persistent use. This package adds no upload storage engine.

## Spreadsheet downloads

```csharp
using Microsoft.JSInterop;
using MWTech.Dotnet.Blazor.Helpers.Extensions;

public static class WorkbookDownloads
{
    public static async Task DownloadWorkbookAsync(IJSRuntime js, Stream generatedWorkbook,
        CancellationToken cancellationToken = default)
    {
        // Keep the validated, readable, seekable XLSX stream open until transfer finishes.
        await js.SaveAsStreamAsync("report.xlsx", generatedWorkbook, cancellationToken);
    }
}
```

Generate XLSX using `MWTech.Dotnet.DataImportExport` in the application, then pass its output stream to this helper. Workbook generation, validation, formula/archive policy and worksheet formatting are separate from browser delivery. Neither Syncfusion nor DataImportExport is a runtime dependency of Blazor.Helpers. The downloader transfers bytes; it does not inspect or render a workbook. See [the complete migration example](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Blazor.Helpers/2.0.0/docs/migration.html) for the optional two-package integration. No worksheet-engine WASM support, large-data performance, trimming, AOT or production capacity is inferred from browser download success.

## Compatibility and licensing

See [migration guidance](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Blazor.Helpers/2.0.0/docs/migration.html). Version2 removes the vendor-specific workbook API and legacy global-script route. Native prompt/download CLR entry points and their accepted lifecycle/resource safety remain. The .NET10 target remains. Browser-only consumers acquire no spreadsheet dependency.

MWTech-owned active source is licensed under the owning-code MIT license; see the packed license and original third-party notices. Artwork rights remain separate. Supplied approved artwork bytes are preserved.

