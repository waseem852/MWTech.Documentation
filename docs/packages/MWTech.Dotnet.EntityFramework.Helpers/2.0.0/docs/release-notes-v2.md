# EF Helpers 2.0.0 release notes

Version 2.0.0 makes the factory repository an explicit independent-operation API and gives direct DI contexts a Scoped default. This is an approved major-version source/binary break.

Code and dependency terms: [MWTech-owned code license](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/license.html), [third-party notices](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/third-party-notices.html).

- Removed factory Add/AddRange/Update/UpdateRange/Delete(entity/id/range) staging and standalone SaveChanges from both repository interface and implementation. No eager-save compatibility adapter is supplied.
- Preserved materialized reads, safe cancellation overloads, independent AndSave writes and caller-owned BorrowedContextRepository staging/query/save.
- Changed all three direct-context defaults from Singleton to Scoped; reject explicit Singleton direct contexts and invalid lifetime values.
- Validate same-context registration conflicts before helper DI mutation. Register direct context first and configure options once, retaining requested direct/factory/options lifetimes.
- Retained native same-context transactions with explicit commit/rollback, full replacement update semantics, missing-delete exception behavior and migration retry validation.

See [v2 migration](https://waseem852.github.io/MWTech.Documentation/docs/packages/MWTech.Dotnet.EntityFramework.Helpers/2.0.0/docs/migration-v2.html) for API removals, rebuilding old compiled callers, duplicate-registration migration and transaction examples. Applications qualify their database provider, transaction integration and deployed workload separately.

No schema migration, hidden unit-of-work engine, automatic retry/commit recovery, provider expansion or production qualification is introduced.
