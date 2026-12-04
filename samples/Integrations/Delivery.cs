using Microsoft.AspNetCore.Http;
using MWTech.Dotnet.EmailSender.General;
using MWTech.Dotnet.EmailSender.General.Models;
using MWTech.Dotnet.PushNotification.OneSignal;
using MWTech.Dotnet.PushNotification.OneSignal.Requests;
using MWTech.Email;

namespace DocumentationSamples;

public static class Delivery
{
    // Compiled only. A successful adapter call means provider acceptance, not inbox delivery.
    public static Task SendLegacyAsync(IEmailSender sender, CancellationToken cancellationToken) =>
        EmailSender.SendEmailAsync(sender, new MailMessage
        {
            To = ["recipient@example.test"], Cc = [], Subject = "Synthetic",
            Contents = "<p>Synthetic example</p>", Attachments = new FormFileCollection()
        }, cancellationToken);

    // Do not invoke until the operator authorizes the OneSignal application and audience.
    public static Task SubmitPushAsync(HttpClient reusableClient, string appId, string apiKey,
        Guid persistedIdempotencyKey, CancellationToken cancellationToken) =>
        OneSignal.SubmitToAllAsync(reusableClient, new OneSignalRequest
        {
            AppId = appId, ApiKey = apiKey, Title = "Synthetic", Body = "Example notification",
            IdempotencyKey = persistedIdempotencyKey
        }, cancellationToken);
}