using MWTech.DataProtection;
using MWTech.SecurityMonitoring;

namespace DocumentationSamples;

public static class ProtectionAndMonitoring
{
    // Existing operator-provisioned inventory only. This method never creates or rotates keys.
    public static string Protect(DataProtectionConfiguration existingConfiguration, string value,
        byte[] trustedRecordContext)
    {
        using var service = DataProtectionService.Open(existingConfiguration);
        var context = new ProtectionContext("application.customer-contact/v1", trustedRecordContext);
        var stored = service.ProtectString(value, context);
        if (service.UnprotectString(stored, context) != value)
            throw new InvalidOperationException("Protection round trip failed.");
        return stored;
    }

    // Compiled only; invoke after the host has started and independently persisted required audit.
    public static async Task PublishAsync(ISecurityEventPublisher publisher, CancellationToken cancellationToken)
    {
        var result = await publisher.PublishAsync(new SecurityEvent
        {
            EventCode = "APP.EXPORT", EventType = "Operation", Category = "Application",
            CorrelationId = Guid.NewGuid().ToString("N"), Outcome = SecurityOutcome.Success
        }, cancellationToken);
        _ = result.Destinations; // Inspect each destination; admission does not prove ingestion.
    }
}