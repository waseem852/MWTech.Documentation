# MWTech.Email v0.1.1 — Branding & Packaging Update

- Added the official MWTech.Email NuGet package icon.
- Added consistent MWTech README branding.
- No functional changes.
- No public API changes.
- No dependency changes.
- No security policy changes.

The GitHub README includes the approved universal banner and product icon. The packaged README
uses text branding and the package embeds the 128 × 128 product icon, matching the existing
MWTech convention. Full-resolution masters and the README banner are excluded from the package.
v0.1.0 qualification/publication provenance and all genuine-provider, Exchange RBAC/BCC privacy,
the consuming application integration and IIS/Azure deployment limitations remain unchanged. No new application integration requirement.

# MWTech.Email 0.1.0

Initial V1 for .NET 10, MWTech, Apache-2.0. One independent library with SMTP/MIME,
SendGrid Global/Europe and Microsoft Graph public-cloud application authentication.
No ASP.NET Core, the consuming application, database or other MWTech package is required.

Captured configuration, authorized credential leases, bounded preparation, zero internal
queue and explicit acceptance/retry evidence form the shared pipeline. SMTP defaults to
strict recipient acceptance. Graph uses a fresh operation-local MSAL application and
one forced foreground token acquisition with discovery and token 5xx retry disabled.

Final internal review corrections preserve structured failures for null/wrong credential
leases and defer transport disposal until already-started sends finish. Retirement rejects
new operations. HTTP fixture qualification now exercises the library assembly rather
than linked production source. Tests cover richer SMTP capabilities, mixed-provider
admission and full-budget release. Package onboarding and XML entry-point documentation
are included; private source, SourceLink and symbol distribution are disabled.

Controlled-local qualification does not establish genuine provider interoperability,
Exchange grants, recipient-visible Graph BCC privacy or production deployment readiness.
Applications must qualify actual provider grants, infrastructure and deployment separately. Dependency overrides and future servicing graphs require requalification.
