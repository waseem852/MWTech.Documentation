using System.Data;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Xrm.Sdk;
using MWTech.Dotnet.Common.Helpers.Extensions;
using MWTech.Dotnet.DataImportExport;
using MWTech.Dotnet.Dataverse.Helpers.Helpers;
using MWTech.Dotnet.FileStorage;
using MWTech.Dotnet.Idempotency;
using MWTech.Email;

// Synthetic input only; mapping never writes business data.
using var csv = new StringReader("Name,Quantity\nWidget,2\nBroken,not-a-number\n");
var valid = 0;
var invalid = 0;
await foreach (var row in CsvData.ImportAsync(csv, new[] { "Name", "Quantity" },
    (fields, culture) => new Item(fields["Name"], int.Parse(fields["Quantity"], culture)),
    CultureInfo.InvariantCulture, item => item.Quantity > 0, 100, 256, 4096))
{
    if (row.IsValid) valid++; else invalid++;
}
Check(valid == 1 && invalid == 1, "CSV mapped and redacted conversion error");

using var exportedCsv = new StringWriter(CultureInfo.InvariantCulture);
await CsvData.ExportAsync(exportedCsv, new[] { "Name", "Quantity" }, ExportRows(),
    item => new[] { item.Name, item.Quantity.ToString(CultureInfo.InvariantCulture) }, 100, 256, 4096);
Check(exportedCsv.ToString().Contains("'=literal text", StringComparison.Ordinal), "CSV formula trigger is escaped");

using var table = new DataTable();
table.Columns.Add("Name", typeof(string));
table.Columns.Add("Quantity", typeof(int));
table.Rows.Add("=literal text", 2);
var limits = new XlsxLimits
{
    MaxRows = 100, MaxColumns = 8, MaxCells = 800,
    MaxCompressedBytes = 1024 * 1024, MaxUncompressedBytes = 4 * 1024 * 1024,
    MaxPartBytes = 2 * 1024 * 1024, MaxCellCharacters = 256
};
using var workbook = await XlsxData.CreateFromDataTableAsync(table, "Items", limits);
Check(workbook.Position == 0 && workbook.Length > 0, "XLSX caller-owned rewound stream");
var workbookRows = 0;
await foreach (var row in XlsxData.ImportAsync(workbook,
    new[] { new XlsxImportColumn("Name", typeof(string)), new XlsxImportColumn("Quantity", typeof(int)) },
    values => new Item((string)values["Name"]!, (int)values["Quantity"]!),
    CultureInfo.InvariantCulture, new XlsxImportOptions { WorksheetName = "Items", Limits = limits }))
{
    workbookRows++;
    Check(row.IsValid && row.Value!.Name == "=literal text", "XLSX literal text round trip");
}

Check(workbookRows == 1, "XLSX exact row count");

// Create and remove only this invocation's isolated temporary directory.
var root = Path.Combine(Path.GetTempPath(), "mwtech-docs-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(root);
try
{
    IFileStorage storage = new LocalFileStorage(root);
    using var content = new MemoryStream(Encoding.UTF8.GetBytes("synthetic"));
    await storage.PutAsync("example.txt", content, overwrite: false);
    using (var returned = await storage.OpenReadAsync("example.txt"))
    using (var reader = new StreamReader(returned))
        Check(await reader.ReadToEndAsync() == "synthetic", "local storage round trip");
    Check(await storage.DeleteAsync("example.txt"), "explicit local delete");
}
finally { Directory.Delete(root); }

var registry = new InMemoryIdempotencyStore(TimeSpan.FromMinutes(5), 100, 1024);
const string scope = "synthetic-app/tenant-a/create-item";
const string key = "request-1";
var digest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes("{\"quantity\":2}")));
var claim = registry.Begin(scope, key, digest);
Check(claim.Status == ClaimStatus.Started, "claim owner");
Check(registry.Begin(scope, key, digest).Status == ClaimStatus.InProgress, "duplicate active claim");
registry.Complete(scope, key, claim.OwnershipToken!.Value, Encoding.UTF8.GetBytes("created"));
Check(registry.Begin(scope, key, digest).Status == ClaimStatus.Completed, "completed replay");
var differentDigest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes("different")));
Check(registry.Begin(scope, key, differentDigest).Status == ClaimStatus.PayloadConflict, "payload conflict");
var unknown = registry.Begin(scope, "request-unknown", digest);
registry.MarkIndeterminate(scope, "request-unknown", unknown.OwnershipToken!.Value);
Check(registry.Begin(scope, "request-unknown", digest).Status == ClaimStatus.Indeterminate, "unknown outcome is not replayable");
Check("Example".ContainsIgnoreCase("example"), "common extension");

var entity = new Entity("account") { Id = Guid.NewGuid(), ["name"] = "Synthetic account" };
var account = EntityMapper.ToPoco<Account>(entity);
Check(account.Name == "Synthetic account", "Dataverse local mapping only");

var services = new ServiceCollection();
services.AddMWTechEmail(options => options.Default = new EmailConfigurationOptions
{
    ConfigurationId = "docs", Version = 1, Enabled = false,
    Provider = EmailProvider.SendGrid, SenderAddress = "sender@example.test",
    SendGrid = new SendGridBindingOptions
    {
        ApiKey = new EmailCredentialBindingOptions { Namespace = "application", Name = "sendgrid", Version = "1" }
    }
});
using var provider = services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
var sender = provider.GetRequiredService<IEmailSender>();
var result = await sender.SendAsync(new EmailMessage([new EmailAddress("recipient@example.test")], "Synthetic", "Local example"));
Check(result.LogicalAttemptCount == 0, "disabled email makes no attempt");
Console.WriteLine($"Email: {result.Outcome} / {result.ErrorCategory} / {result.LogicalAttemptCount}");
Console.WriteLine("All offline checks passed.");

static void Check(bool condition, string name)
{
    if (!condition) throw new InvalidOperationException("Check failed: " + name);
    Console.WriteLine("PASS " + name);
}
static async IAsyncEnumerable<Item> ExportRows()
{
    await Task.CompletedTask;
    yield return new Item("=literal text", 2);
}
record Item(string Name, int Quantity);
public class Account
{
    public Guid Id { get; set; }
    [AttributeLogicalName("name")] public string? Name { get; set; }
}