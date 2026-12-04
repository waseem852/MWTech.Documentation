# Common.Helpers 2.0 release notes

Published package version: `2.0.0`. Version 2 deliberately removes public legacy encryption writers; the migration guide covers source and binary compatibility.

## Breaking change

Removed `CryptoService.Encrypt(string)`, `ICryptoService.Encrypt(string)` and string `Encrypt(ICryptoService)` extension, including generated extension writer members. Common no longer supports encrypted writes. There is no redirect to a new ciphertext format, hidden writer adapter, replacement crypto engine or mandatory DataProtection dependency. Writer consumers must deliberately choose their new-write destination, change calls and rebuild before upgrading. See [2.0 migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/docs/MIGRATION-2.0.html).

## Preserved

Historical reader type/namespaces/constructor/configuration, `Decrypt` service/interface/extension, exact raw UTF-8 key and Base64 IV/AES-CBC/PKCS7 interpretation, validation/error/null/whitespace behavior and all digest representations. Historical decryption remains unauthenticated and is not proof of integrity.

The packed [LICENSE.txt](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/license.html) applies scoped MIT terms to MWTech-owned source/code documentation; [THIRD-PARTY-NOTICES.txt](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/third-party-notices.html) preserves separate dependency/framework/artwork terms. No real-data rewrite, backfill, key rotation or production crypto recovery occurred.
