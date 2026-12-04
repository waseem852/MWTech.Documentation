# MWTech.Dotnet.Common.Helpers

Common helpers for .NET 10. Reference the NuGet package `MWTech.Dotnet.Common.Helpers` and import `MWTech.Dotnet.Common.Helpers.Extensions`. The package has no additional runtime package dependency.

![Approved MWTech Common Helpers artwork](https://raw.githubusercontent.com/waseem852/MWTech.Branding/dbeaeb97366f062c53e6972a1b6186c044ff79c0/assets/nuget/MWTech.Dotnet.Common.Helpers/icon-512.png)

The approved 512px artwork uses an immutable public source verified by the coordinator. Only the 128px package icon is packed. Artwork, logos and trademarks retain their separate terms and are outside the scoped MIT source-code grant.

## Version 2.0.0

Version **2.0.0** removes every public legacy Encrypt method. Existing reader and digest APIs remain. See [2.0 migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/docs/MIGRATION-2.0.html) and [release notes](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/docs/RELEASE-NOTES-2.0.html). No mandatory MWTech.DataProtection dependency is introduced.

```csharp
using MWTech.Dotnet.Common.Helpers;
using MWTech.Dotnet.Common.Helpers.Extensions;

var reference = 42.GenerateRefNumber("INV"); // INV00000042
var excerpt = "Hello world".SafeSubstring(6, int.MaxValue); // world
var duration = 90061L.ToTimeString(); // 25:01:01
var records = new[] { new { Name = "Synthetic", Amount = 12.5m } };
byte[] imageBytes = [0xFF, 0xD8, 0xFF];
using var table = records.ToDataTable(new[] { "Name", "Amount" });
if (Utilities.TryGetImageExtension(imageBytes, out var extension))
{
    // A known signature only: the upload owner must still decode/validate content.
}
```

## Contracts

- `IsNullOrWhitespace`, comparisons and null receivers retain their existing behavior. Case comparisons are ordinal. Contains on a null receiver returns false; a null search on a nonnull receiver throws.
- `SafeSubstring`, `Truncate`, and `FirstN` count UTF-16 code units. Excessive positive length clips; negative arguments throw. Truncate appends its suffix outside the limit and preserves a null receiver. These methods can split a surrogate pair or combining sequence. For user-visible text use `System.Globalization.StringInfo.SubstringByTextElements` directly.
- Integer/decimal parsing and numeric display use the current culture. File sizes use powers of 1024 and the historical B/KB/MB/GB/TB labels. Negative/nonfinite doubles retain normal numeric formatting; these are display helpers, not admission validators. Percentage of a zero total stays `0%`.
- `GenerateRefNumber` accepts 0-99 padding digits and 0-32 appended GUID hex characters. Prefix/separator/suffix composition is unchanged. It is neither an authorization token nor a uniqueness guarantee. `Negate(int.MinValue)` now throws overflow; `Clamp` rejects reversed bounds. `RoundTo` keeps `Math.Round` semantics. Formatted double precision is bounded to 0-99.
- `ToTimeString` formats signed total hours without 24-hour wrap and supports the full `long` seconds range. It uses invariant formatting.
- Enum description/display use attributes and name fallback; Display resource names resolve using the attribute's resource provider. Null enum receivers throw. `ToEnum<T>` retains its public `struct` constraint and numeric/flags parsing; it does not enforce defined members.
- Claim lookup skips blank duplicate values and trims the first usable value in requested type order. A null principal throws. Empty any-role is false; empty all-role is true. Null role entries cannot match. Role casing follows the supplied principal. These conveniences do not authenticate a principal.
- `ToDataTable` includes public readable non-indexed instance properties, unwraps nullable column types, and stores null property values as `DBNull`. Selected names are consumed once, matched case-insensitively, and emitted in reflection order; unknown names are ignored. Null rows are rejected. Source/getter/schema failures propagate and dispose the incomplete table. The caller owns successful tables and must bound rows; conversion materializes the entire result.
- `SanitizeFileName` retains historical punctuation stripping/collapse, rejects unsafe replacement characters, and prefixes reserved Windows device names with `_`. Null/blank or wholly stripped names yield empty. It does not ensure uniqueness, maximum filename length, or containment beneath a directory. Existing stored names may need a caller-owned alias/migration when output changes.
- `ValidateQid` checks exactly 11 ASCII digits against the historical prefix and nationality-code list. It rejects embedded values, extra text, Unicode digits and line endings. It does not confirm identity, dates, current nationality policy or official registration.
- `GetMimeType` maps the historical image extension set, defaulting to `application/octet-stream` for unknown/null. `GetImageExtension` retains its legacy `.jpg` fallback and short-prefix guesses. `TryGetImageExtension` returns false/empty for unknown or incomplete JPEG/PNG/GIF signatures. Neither guesses MIME securely nor validates an image.
- `SaveToTextFileAsync`/`LoadFromTextFileAsync` retain bool/empty failure results, full-buffer I/O, and UTF-8 file behavior. Save can overwrite an existing file and is not atomic. Use BCL file APIs directly when cancellation, streaming or observable exceptions are required; callers own paths and concurrency.

## Hashing and historical decryption

`ToMd5Hash` intentionally preserves uppercase MD5 of legacy ASCII bytes (null means empty). Distinct Unicode values can alias during ASCII encoding; do not use it for security. For new byte identifiers, use `Utilities.GetHash` (lowercase SHA256 hex) or `Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)))` directly. Do not silently replace persisted legacy hashes.

`CryptoService.Encrypt`, `ICryptoService.Encrypt` and the string `Encrypt` extension have been removed in 2.0. Common supplies **no encryption writer** and does not redirect old calls to a different ciphertext format. Keep the existing `CryptoService(SecurityConfiguration)` and `ICryptoService` registrations for historical `Decrypt` and `ComputeSha256Hash` calls. `CryptoAESKey` remains the exact historical raw UTF-8 key, requiring 32 characters and 32 bytes; do not decode a hex/Base64-looking value or derive a replacement key. Historical ciphertext remains Base64 of its 16-byte IV followed by AES-CBC/PKCS7 ciphertext. Successful decryption does not establish authenticity: modified IV bytes can change accepted plaintext.

The direct reader passes null/empty through; the string `Decrypt` extension maps null/whitespace to empty. Valid padded-empty historical ciphertext still reads as empty. Invalid Base64 throws FormatException; invalid decoded length/padding throws CryptographicException. SHA256 service output stays Base64 of UTF-8 digest bytes; `ToSha256Hex` stays lowercase hex. Historical hash representations are not migrated.

For new protected writes, an application may explicitly adopt the published `MWTech.DataProtection` 0.2.0 API after its own key-ring, context, payload and recovery qualification. That is an optional consumer dependency. Store explicit application-owned format metadata and select the corresponding reader. An authenticated destination failure must never fall back to CBC or plaintext. The [2.0 migration guide](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/docs/MIGRATION-2.0.html) explains the tested workflow, data custody and rollback constraints. Common does not rewrite data, rotate keys or supply another cryptographic engine.

## Verification

Applications must qualify archived data, key recovery, migration and deployed environments separately. Legacy CBC compatibility is not authenticated protection.

## License

MIT License.

The scoped MIT grant covers MWTech-owned source code and associated code documentation. See the packed [LICENSE.txt](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/license.html) and [THIRD-PARTY-NOTICES.txt](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Common.Helpers/2.0.0/third-party-notices.html). Framework components, external dependencies and artwork/logos/trademarks retain their separate terms; the scoped grant does not relicense them or other MWTech packages. Optional `MWTech.DataProtection` 0.2.0 retains its own Apache-2.0 license.
