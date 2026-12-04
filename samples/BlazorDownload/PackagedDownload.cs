using Microsoft.JSInterop;
using MWTech.Dotnet.Blazor.Helpers.Extensions;

namespace DocumentationSamples;
public static class PackagedDownload
{
    // Call only after interactive rendering; keep the readable seekable stream alive until completion.
    public static async Task DownloadAsync(IJSRuntime js, Stream content, CancellationToken cancellationToken)
    {
        await js.SaveAsStreamAsync("items.xlsx", content, cancellationToken);
    }
}