# Migration guidance

Review the exact old/new package contracts before upgrading. These notes identify material consumer changes; they do not replace application-specific compatibility tests.

| Area | Migration decision |
| --- | --- |
| Common legacy crypto | New legacy writers are retired. Preserve historical readers and key custody; use a deliberate authenticated-protection migration for new writes. |
| Blazor workbooks | Historical Syncfusion generation is removed from the helper surface. Use data-only `DataImportExport` or an independently licensed workbook product. |
| Blazor downloads | Current packaged methods import their own module. Native stream interop is an alternative; both require browser-memory limits and interactive rendering. |
| Azure authentication | TLS bypass, AD FS and outer retry switches are retired. Reuse explicit native credentials and verify authority/resource permissions. |
| Email adapter | Delivery moves to `MWTech.Email`. Prefer injected cancellable sends; accepted/partial/unknown results must not trigger whole-message automatic replay. |
| OneSignal | Use a reusable caller-owned client and persisted request UUID. Creation evidence does not certify device delivery. |
| EF context | Use explicit safe context/factory lifetimes. Schema migrations and transactions remain application-owned. |
| Web errors | Native ProblemDetails can change clients' legacy JSON parsing. Migrate the wire contract deliberately. |
| File storage | Use provider-relative authorized keys and explicit overwrite. Optional Blob support does not provision or authorize resources at registration. |
| Idempotency | Process-local state is not durable. The optional SQL provider needs a reviewed native-constraint schema and application-owned reconciliation. |

For persisted-data migration, retain the complete original key inventory and recovery proofs. Verify old ciphertext recovery before re-protection, preserve exact purpose/context identity, and coordinate writers/readers and rollback. Do not overwrite unreadable values with plaintext or delete history to make an upgrade appear successful.

Larger `MWTech.DataProtection` 0.2.0 payload policies require compatible readers and storage. Reducing limits after larger writes can make those values unreadable. The default-bound EF column contract needs separate evaluation.

Old gallery anchors in published package READMEs remain unchanged. Use the [versioned catalogue](../packages/index.md) and update documentation URLs in a future authorized package release.
## Links for a future package README

Use absolute HTTPS links to the exact package/version destination. Relative paths are not reliable on the NuGet gallery. For example:

```text
https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.Blazor.Helpers/2.0.0/docs/migration.html
```

A versioned site path preserves the package contract it describes; documentation corrections can still update its prose. If a release needs an immutable document snapshot, use a documentation-repository commit permalink (`blob/<full-commit>/docs/...`) alongside the navigable versioned site link. Do not call a branch name or an unversioned landing page immutable.

Before a future authorized release, verify every absolute destination anonymously and test the gallery preview. This guidance does not authorize rebuilding or changing any already-published package.
