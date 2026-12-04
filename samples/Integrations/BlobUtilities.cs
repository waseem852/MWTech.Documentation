using Azure.Storage.Blobs;
using MWTech.Dotnet.AzureStorage.Helpers;

namespace DocumentationSamples;

public static class BlobUtilities
{
    // Compiled only. The host authorizes the existing container, key and both streams.
    public static async Task UploadAndDownloadAsync(BlobContainerClient client, Stream input,
        Stream output, CancellationToken cancellationToken)
    {
        await BlobStorageUtils.UploadStreamAsync(input, "report.csv", client,
            folder: "reports", overwrite: false, cancellationToken: cancellationToken);
        await BlobStorageUtils.DownloadToAsync("reports/report.csv", client, output, cancellationToken);
    }
}