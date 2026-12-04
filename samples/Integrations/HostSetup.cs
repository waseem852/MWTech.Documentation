using Azure.Storage.Blobs;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using MWTech.Dotnet.Azure.Helpers.Extensions;
using MWTech.Dotnet.EntityFramework.Helpers.Extensions;
using MWTech.Dotnet.FileStorage;
using MWTech.Dotnet.FileStorage.AzureBlob;
using MWTech.Dotnet.Idempotency.EntityFrameworkCore;
using MWTech.Dotnet.WebApp.Helpers.Extensions;

namespace DocumentationSamples;

// Compiled only. The consuming host chooses real authentication, credentials and schema rollout.
public static class HostSetup
{
    public static void Configure(WebApplicationBuilder builder, BlobContainerClient authorizedContainer,
        Action<DbContextOptionsBuilder> databaseOptions, string configuredApiKey)
    {
        builder.Services.AddProblemDetails();
        builder.Services.AddAuthentication("ApiKey").AddApiKey(options =>
        {
            options.HeaderName = "X-Api-Key";
            options.ApiKey = configuredApiKey;
        });
        builder.Services.AddAuthorization();
        builder.RegisterConfigSection<FeatureSettings>();
        builder.ConfigureEntityFramework<AppDbContext>(databaseOptions,
            dbContextLifeTime: ServiceLifetime.Scoped, factoryRequired: false);
        builder.Services.AddEfCoreIdempotency<AppDbContext>(TimeSpan.FromDays(1), 16 * 1024);
        builder.Services.AddAzureBlobFileStorage(authorizedContainer, "exports");
        builder.Services.AddAzureAuth(builder.Configuration, "AzureAuth");
    }

    public static void Map(WebApplication app)
    {
        app.UseExceptionHandler();
        app.UseStatusCodePages();
        app.UseAuthentication();
        app.UseAuthorization();
        app.MapGet("/export", async (IFileStorage storage, CancellationToken cancellationToken) =>
        {
            // Authorize tenant/object access before selecting a key; fixed synthetic key here.
            var stream = await storage.OpenReadAsync("synthetic.csv", cancellationToken);
            return Results.File(stream, "text/csv", "export.csv");
        }).RequireAuthorization();
    }
}
public class FeatureSettings { public int MaximumRows { get; set; } = 1000; }
public sealed class AppDbContext(DbContextOptions<AppDbContext> options) : DbContext(options)
{
    protected override void OnModelCreating(ModelBuilder modelBuilder) => modelBuilder.ConfigureIdempotency();
}