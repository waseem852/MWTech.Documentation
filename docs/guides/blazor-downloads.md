# Blazor downloads

For an interactive Blazor component, use native stream interop or the packaged `MWTech.Dotnet.Blazor.Helpers` 2.0.0 convenience method. Both routes buffer the complete download in the browser. Bound generated output and avoid concurrent exports; use an authorized URL endpoint for large files or static server rendering.

## Native stream interop

This component uses `MWTech.Dotnet.DataImportExport` 0.1.0 for a small synthetic workbook and `DotNetStreamReference` for transmission. Add the JavaScript file to the application's assets and load it before the component is used. For example, copy it to the app's `wwwroot/download.js` and add a script reference using the application's existing base-path conventions. Configure an interactive render mode in the consuming app.

[!code-razor[](../../samples/BlazorDownload/Download.razor)]

[!code-javascript[](../../samples/BlazorDownload/wwwroot/download.js)]

The awaited JavaScript promise keeps the stream alive through consumption. The object URL is revoked in `finally`. The accessible status text reports a download request; it does not prove the user saved the file. Catch and report workbook-generation failures using the application's error policy.

## Packaged helper

The package imports its own browser module; it does not need the historical global `saveAsFile` function. `SaveAsStreamAsync` requires a readable seekable stream, uses its current position and leaves it open. The helper's maximum is 250 MB, but applications should choose a much smaller browser-memory budget. Cancellation before dispatch is observed; an initiated transfer is awaited to protect input lifetime.

[!code-csharp[](../../samples/BlazorDownload/PackagedDownload.cs)]

The Razor component and helper call were compiled against exact public packages. Browser transfer, deployment base paths and disconnected circuit behavior require qualification in the consuming app. See Microsoft's [Blazor file download guidance](https://learn.microsoft.com/aspnet/core/blazor/file-downloads?view=aspnetcore-10.0).