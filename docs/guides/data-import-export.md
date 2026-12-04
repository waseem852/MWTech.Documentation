# Bounded CSV and XLSX

Use `MWTech.Dotnet.DataImportExport` 0.1.0 for data mapping. It does not insert business records or persist uploaded data. Authenticate and authorize uploads, impose an ingress byte limit, and map into a staging result before deciding whether any business transaction can proceed.

## CSV

`CsvData.ImportAsync` borrows a `TextReader`. Supply the exact ordinal header list, an explicit culture and a side-effect-free mapper. The limit arguments are `maxRows`, `maxFieldCharacters` and `maxCharacters`; they are not a column-count limit. Conversion and validation failures yield redacted row errors. Malformed CSV, I/O errors and resource-limit failures abort enumeration. The caller must dispose the reader.

`CsvData.ExportAsync` borrows a `TextWriter` and accepts async records plus ordered string selectors. It quotes CSV fields and prefixes spreadsheet formula triggers with an apostrophe. Do not remove that protection downstream. A failed export may have partial output; generate into a temporary destination and publish it only when the operation succeeds.

## XLSX

`XlsxData` uses data-only cells. It does not evaluate formulas or import cached formula results. Supply typed `XlsxImportColumn` entries, an explicit culture, worksheet selection and a resource policy. Default formula rejection covers the whole workbook, including unselected sheets. `RejectRows` is an explicit alternative that rejects affected rows without running their mapper.

Limits cover compressed/decompressed bytes, archive parts, XML structure, worksheets, rows, columns and cells. Select bounds for your workload and cap concurrency; per-operation limits do not establish a fixed process memory budget. Date conversion respects the workbook epoch; the phantom date 1900-02-29 rejects. Missing optional cells, blank values and invalid values are distinct states.

`CreateFromDataTableAsync` returns a caller-owned stream at position zero. Empty typed records can produce a header-only template through `CreateAsync`. Text values, including leading `=`, are emitted as literal strings. Generation uses synchronous SDK work with cooperative cancellation; do not assume it runs on a background thread. `ExportAsync` can leave partial final output if its final copy fails.

The complete offline example checks one valid CSV row, a conversion failure and an XLSX literal-text round trip, then demonstrates related storage and duplicate prevention:

[!code-csharp[](../../samples/Offline/Program.cs)]

No Syncfusion license is needed for this data-only route. The current Blazor helper package no longer supplies the historical Syncfusion workbook generator; use this package or a separately licensed workbook product when formatting features are required.