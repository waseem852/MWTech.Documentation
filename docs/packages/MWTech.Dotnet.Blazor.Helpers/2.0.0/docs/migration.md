# Blazor Helpers migration to 2.0.0

The package identity and .NET10 target remain. The public predecessor is1.0.0.4; Version2.0.0 deliberately removes `SyncfusionHelper.CreateExcelFromDataTable(DataTable,string)` and the legacy `_content/MWTech.Dotnet.Blazor.Helpers/js/SyncfusionUtilities.js` global-script route. No spreadsheet engine is a runtime dependency of the new Blazor package.

## Browser callers

`Prompt(string)`, `Prompt(string,CancellationToken)`, `DisposeAsync`, `SaveAs(IJSRuntime,string,byte[])`, its cancellation overload and `SaveAsStreamAsync` retain their accepted contracts. The prompt can return null. Construct component-owned prompt instances after interactive rendering, and dispose once at the component or DI scope that owns them. Never register circuit-bound interop owners as singletons or invoke browser JS during static SSR/prerender.

Existing native `SaveAs` calls import `download.js` automatically; remove references to the legacy global script. Use a basename without separators/control characters. Byte/remaining-stream downloads reject more than250,000,000bytes; the browser buffers the complete payload. Use an authorized URL for large files/static SSR. Keep readable, seekable input streams valid until an awaited call finishes; the stream remains caller-owned and open. Cancellation stops before transfer. Timeout/disconnection does not prove no download, and must not cause blind retries.

## Workbook callers

Move workbook creation to the application with an explicit `MWTech.Dotnet.DataImportExport`0.1.0 dependency. That package owns XLSX mapping, worksheet/input limits, literal text/formula/archive policy and output formatting. Blazor.Helpers only transfers the resulting bytes. Replace vendor-specific formatting expectations with the documented XLSX export policy; table style parity is not promised.

Add explicit PackageReferences to Blazor.Helpers2.0.0 and DataImportExport0.1.0 in the application. The following complete interactive component generates typed business rows and downloads a caller-owned workbook:

```razor
@page "/orders-download"
@rendermode InteractiveServer
@using static Microsoft.AspNetCore.Components.Web.RenderMode
@using System.Data
@using MWTech.Dotnet.DataImportExport
@using MWTech.Dotnet.Blazor.Helpers.Extensions
@inject Microsoft.JSInterop.IJSRuntime JS

<button @onclick="Download">Download orders</button>

@code {
    private async Task Download()
    {
        using DataTable table = new();
        table.Columns.Add("Name", typeof(string));
        table.Columns.Add("Count", typeof(int));
        table.Columns.Add("Price", typeof(decimal));
        table.Columns.Add("When", typeof(DateTime));
        table.Columns.Add("Enabled", typeof(bool));
        table.Rows.Add("طلب عربي", 3, 12.50m, new DateTime(2026, 12, 4), true);
        table.Rows.Add("=1+1", 4, 0m, new DateTime(2026, 12, 5), false);

        using MemoryStream workbook = await XlsxData.CreateFromDataTableAsync(
            table, worksheetName: "Orders", limits: new XlsxLimits
            {
                MaxCompressedBytes = 1_048_576, MaxRows = 100, MaxColumns = 8,
                MaxCells = 1024, MaxCellCharacters = 256, MaxWorksheets = 2
            });
        await JS.SaveAsStreamAsync("orders.xlsx", workbook);
    }
}
```

The XLSX API retains DataTable column order and generates literal text, typed cells and readable headers under explicit limits. `=1+1` remains text. `DBNull` becomes blank. Its output stream starts at position0 and remains owned by the application. The example intentionally does not promise the former vendor-specific table style or unbounded workbook generation. Existing generated workbook streams can also use the independent browser step below:

```csharp
using Microsoft.JSInterop;
using MWTech.Dotnet.Blazor.Helpers.Extensions;

public static class WorkbookDownloads
{
    public static async Task DownloadWorkbookAsync(IJSRuntime js, Stream generatedWorkbook,
        CancellationToken cancellationToken = default)
    {
        await js.SaveAsStreamAsync("report.xlsx", generatedWorkbook, cancellationToken);
    }
}
```

The application owns generation, authorization, size/concurrency/retention policy and eventual stream disposal. The downloader does not interpret workbook data or execute formulas.

## Forward path and rollback

1. Locate all references to `SyncfusionHelper`, its method, vendor namespaces and the legacy global asset.
2. Add the optional spreadsheet package only to consumers that generate workbooks; update generation to its actual typed/DataTable API.
3. Replace global download calls with the preserved native extension methods, and await transfer before disposing streams.
4. Qualify generated workbook structure/content separately from the browser download, then test exact2.0.0 PackageReference consumers on the intended host/base path.
5. Deploy the migrated application and its asset set together. Mixed old/new hosts must keep each host's matching dependencies and legacy assets; an old binary calling the removed type is deliberately incompatible with the new assembly.

No persisted-data/schema migration occurs. A rollback restores the complete prior application/package/asset set; it does not modify already generated XLSX data. Older releases have historical stream/asset defects, so rollback requires application recovery and dependency/license review.
