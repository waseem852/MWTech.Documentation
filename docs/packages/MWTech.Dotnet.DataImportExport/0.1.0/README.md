# MWTech.Dotnet.DataImportExport

.NET 10 typed CSV and data-only XLSX import/export. CsvHelper owns CSV parsing and quoting; the official Open XML SDK owns workbook packaging, rows, cells and styles. There is no database integration, formula evaluator, Syncfusion dependency or mandatory MWTech package. Owning code is MIT licensed; upstream terms and artwork rights remain separate. Published version: 0.1.0.

![MWTech DataImportExport](https://raw.githubusercontent.com/waseem852/MWTech.Branding/c8ba1ddf915320e8f810fc12e1bb774130e1e38c/assets/nuget/MWTech.Dotnet.DataImportExport/icon-512.png)

## CSV contracts

Imports require an exact ordered, ordinal header schema and explicit culture plus a side-effect-free mapping function. A failed conversion or boolean validator yields a redacted row result. Header mismatch, malformed CSV, inconsistent column counts, resource limits and I/O failures abort. Caller readers/writers remain open. UTF-8/other stream encoding belongs to the caller's TextReader/TextWriter; Arabic and Unicode strings are preserved.

Defaults bound records to 100,000, individual fields to CsvHelper's configured 4,096-character limit, and total input to 10 Mi characters. Schemas allow at most 128 unique safe headers. Hosts may select smaller/larger budgets deliberately; processing memory is bounded by configured field/header sizes and the one current row, unless the caller collects results or retains dictionaries.

<!-- primary-example:start -->
```csharp
using System.Globalization;
using MWTech.Dotnet.DataImportExport;

using var input = new StringReader("Name,Amount\r\nمرحبا,12.50\r\ninvalid,abc\r\n");
await foreach (var row in CsvData.ImportAsync(input, new[] { "Name", "Amount" },
    (values, culture) => new Invoice(values["Name"], decimal.Parse(values["Amount"], culture)),
    CultureInfo.InvariantCulture, value => value.Amount >= 0))
{
    Console.WriteLine(row.IsValid ? row.Value!.Name : $"Row {row.RowNumber}: {row.Error}");
}
using var output = new StringWriter();
await CsvData.ExportAsync(output, new[] { "Name", "Amount" }, Records(),
    item => new[] { item.Name, item.Amount.ToString(CultureInfo.InvariantCulture) });
Console.WriteLine(output.ToString());

static async IAsyncEnumerable<Invoice> Records()
{
    yield return new Invoice("مرحبا", 12.50m);
    await Task.CompletedTask;
}
sealed record Invoice(string Name, decimal Amount);
```
<!-- primary-example:end -->

Exports quote CSV through CsvHelper and prefix spreadsheet formula triggers (`=`, `+`, `-`, `@`, including leading whitespace) and leading controls with an apostrophe. This changes those text values intentionally, including negative numeric strings; consumers must account for this safety policy rather than silently strip the prefix. Headers with formula/control triggers reject. No claim covers every spreadsheet program's interpretation after users edit or re-save CSV.

Exports enforce field/row limits and a conservative character budget including worst-case CSV quoting. A failure can leave partial output: write to a temporary destination and publish only after successful completion. Cancellation reaches borrowed asynchronous reader/writer APIs; a custom underlying implementation that ignores its token can still block. Unexpected mapper exceptions propagate; application logging/redaction and authorized business persistence are host responsibilities. No import performs partial database writes or automatically retries them.

## XLSX business import, template and export

`XlsxImportColumn` declares each header's target type. Required refers to header presence. Nullable value types and strings accept absent/blank cells as null; empty literal text remains text and numeric conversion can therefore fail. Row diagnostics distinguish `Absent`, `Blank`, native types, `Formula`, spreadsheet `Error` and conversion `Invalid`. A failed row has no partially mapped record; diagnostic messages contain no workbook values. Optional headers still appear in the mapper dictionary with null values. Null reference-record mapping and a false row validator produce row errors; nullable scalar T may validly map to null.

Supported schema/export values are strings, Boolean, numeric primitives, decimal, DateTime and nullable value types. Native numeric XML uses invariant representation; text-to-number/date conversion uses the explicitly supplied culture. Fractional values do not round into integers. Boolean text accepts `True`/`False`; native Boolean cells use0/1. A DateTime schema interprets native numeric cells as Excel serial dates using the workbook's1900/1904 epoch, rejects the phantom1900-02-29 and accepts native ISO date cells. Native dates preserve wall-clock values, not DateTime.Kind/timezone offsets. Export rejects precision lost by the SDK's native date encoder; normalize it explicitly when needed. Excel applications can round numbers beyond15 significant digits when opened/resaved: export long account codes/identifiers as literal strings. XML round-trip tests do not certify every spreadsheet application's resave behavior.

Worksheet indexes are one-based; an exact name takes precedence. Headers are literal text, exact ordinal and untrimmed by default. `TrimHeaders`, ordinal-ignore-case comparison and `AllowExtraColumns` are explicit opt-ins. Duplicate headers and missing required headers reject. Row indexes are physical worksheet indexes; missing physical rows are not expanded into synthetic records. Enumeration and import consume borrowed input from its current position and leave it open: rewind a seekable stream before reusing it.

This complete example generates an empty template and two typed worksheets, writes through a caller-owned FileStream, reads the result, enumerates sheets and validates every row before any business persistence. It uses synthetic data and cleans its temporary file.

<!-- xlsx-example:start -->
```csharp
using System.Globalization;
using MWTech.Dotnet.DataImportExport;

var limits = new XlsxLimits
{
    MaxCompressedBytes = 1024 * 1024,
    MaxUncompressedBytes = 4 * 1024 * 1024,
    MaxPartBytes = 2 * 1024 * 1024,
    MaxRows = 1001,
    MaxColumns = 8,
    MaxWorksheets = 2,
    MaxCells = 16000
};
XlsxExportColumn<Invoice>[] exportColumns =
[
    new("Name", row => row.Name),
    new("Amount", row => row.Amount, "#,##0.00"),
    new("DueDate", row => row.DueDate, "yyyy-mm-dd"),
    new("Approved", row => row.Approved),
    new("Note", row => row.Note)
];
Invoice[] records =
[
    new("أحمد", 12.50m, new DateTime(2026, 12, 4), true, "=literal text"),
    new("سارة", 30m, new DateTime(2026, 12, 5), false, null)
];
using MemoryStream template = await XlsxData.CreateAsync<Invoice>(
    [new("Invoices", Array.Empty<Invoice>(), exportColumns)], limits);
Console.WriteLine($"Template: {template.Length} bytes; send this stream to the import user.");

string path = Path.Combine(Path.GetTempPath(), $"MWTech-Xlsx-{Guid.NewGuid():N}.xlsx");
try
{
    await using (var output = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None))
    {
        await XlsxData.ExportAsync(output,
            [new XlsxWorksheet<Invoice>("Invoices", records, exportColumns),
             new XlsxWorksheet<Invoice>("Archive", records.Take(1), exportColumns)], limits);
    }
    await using var input = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read);
    Console.WriteLine(string.Join(", ", await XlsxData.GetWorksheetNamesAsync(input, limits)));
    input.Position = 0;
    XlsxImportColumn[] schema =
    [
        new("Name", typeof(string)), new("Amount", typeof(decimal)),
        new("DueDate", typeof(DateTime)), new("Approved", typeof(bool)),
        new("Note", typeof(string), Required: false)
    ];
    var valid = new List<Invoice>();
    bool hasErrors = false;
    await foreach (var row in XlsxData.ImportAsync(input, schema, fields => new Invoice(
        (string)fields["Name"]!, (decimal)fields["Amount"]!, (DateTime)fields["DueDate"]!,
        (bool)fields["Approved"]!, (string?)fields["Note"]), CultureInfo.InvariantCulture,
        new XlsxImportOptions { WorksheetName = "Invoices", HeaderRow = 1, Limits = limits },
        value => !string.IsNullOrWhiteSpace(value.Name) && value.Amount >= 0))
    {
        if (row.IsValid) valid.Add(row.Value!);
        else
        {
            hasErrors = true;
            foreach (var error in row.Errors)
                Console.WriteLine($"Row {row.RowNumber}, {error.Column}, {error.Kind}: {error.Message}");
        }
    }
    Console.WriteLine(hasErrors ? "Reject the batch; do not persist partial results." : $"Validated {valid.Count} invoices.");
}
finally { File.Delete(path); }

sealed record Invoice(string Name, decimal Amount, DateTime DueDate, bool Approved, string? Note);
```
<!-- xlsx-example:end -->

For a legacy DataTable workflow, generate a caller-owned stream and let the browser or FileStorage layer handle its destination. Existing column order is retained; DBNull becomes a blank cell. There is no Blazor dependency in this package.

<!-- datatable-example:start -->
```csharp
using System.Data;
using MWTech.Dotnet.DataImportExport;

var table = new DataTable("Orders");
table.Columns.Add("Customer", typeof(string));
table.Columns.Add("Amount", typeof(decimal));
table.Columns.Add("When", typeof(DateTime));
table.Rows.Add("مرحبا", 12.50m, new DateTime(2026, 12, 4));
using MemoryStream workbook = await XlsxData.CreateFromDataTableAsync(table, "Orders",
    new XlsxLimits { MaxCompressedBytes = 1024 * 1024, MaxRows = 101, MaxColumns = 8 });
Console.WriteLine($"Caller-owned XLSX stream: {workbook.Length} bytes; position {workbook.Position}.");
```
<!-- datatable-example:end -->

## XLSX security and resource ownership

Only non-macro, transitional data-only XLSX is supported. XLS, XLSM, formats other than XLSX, encrypted Office files, binary/media/embedded parts, external links/relationships (including external hyperlinks), connections, DTDs and malformed/duplicate/traversal ZIP parts reject. Macros are not executed; there is no formula engine. Default `RejectWorkbook` rejects any formula in any worksheet, including an unselected worksheet. Explicit `RejectRows` returns errors for rows containing formulas, never imports cached results and does not execute the mapper for those rows. Exports intentionally do not support formulas: every string is an inline literal cell. Literal `_xHHHH_` character-marker text is escaped once and encoded workbook characters are decoded once; unsupported XML controls reject.

Every archive entry is inspected before SDK opening. Limits check compressed bytes, declared and **actual** decompressed bytes per part and across the archive, entry count/ratio, XML depth/elements, every worksheet, actual physical row/column indexes and cell counts, shared strings and styles. Worksheet dimensions are advisory and are not trusted as bounds. Nested malformed rows/cells/shared strings reject; whitespace and rich runs count against cell/string budgets. Decoded strings are rechecked. XML attributes are capped at the larger of1024 or the cell-character limit.

| Default XLSX limit | Value |
|---|---|
| Compressed input/generated output |16 MiB |
| Actual decompressed bytes, all parts |64 MiB |
| Actual decompressed bytes, one part |32 MiB |
| ZIP entries / worksheets |256 /16 |
| Physical rows including headers / columns, per sheet |100001 /128 |
| Actual cells across all worksheets |1000000 |
| Text characters, encoded and decoded cell/shared string |4096 |
| Shared strings / cell-format definitions |100000 /1024 |
| XML elements / depth |4000000 /64 |
| Per-entry decompression ratio |200 |

Input and generated compressed workbooks are held in private memory. Shared strings and workbook metadata are materialized; row parsing/writing use SDK SAX APIs. SDK/ZIP buffers, XML parser allocations, caller records/results and runtime overhead prevent a hard process-memory or constant-memory claim. Choose smaller limits for uploads, limit concurrent imports and use an isolated memory/CPU-limited worker when the host requires enforceable process bounds. Raising limits is an operational decision; whole-workbook application features and arbitrary Excel fidelity are outside this API.

Generation is synchronous SDK CPU work with cooperative row/write cancellation; `CreateAsync` does not silently schedule a background thread. Asynchronous input reads and final output copies receive cancellation. Custom streams or record enumerators can ignore tokens. Returned MemoryStreams are rewound and must be disposed by the caller; borrowed streams are never disposed. Export prepares a complete bounded workbook before copying, but failure during final copy can leave partial destination bytes. Use a temporary destination and publish only after success. No API repairs uploads, changes application data or performs automatic retries.

Version import schemas/templates explicitly, preserve original uploads and validate the whole batch before an application-owned transaction. CSV behavior is unchanged during adoption or rollback. Rollback may retain the prior exact CSV-only package; a consumer depending on the XLSX API must migrate calls deliberately. CsvHelper remains unmodified under its offered Apache-2.0 alternative, with its exact upstream dual-license text packed as `CsvHelper-LICENSE.txt`. The official Open XML SDK and dependencies retain their upstream MIT notices and copyrights. Artwork is not relicensed under the source MIT grant.
