# AzureStorage.Helpers version 2 migration

Release target2.0.0 is approved. Identity retained; deliberate safety changes require a major version. Existing stored blobs and ACLs are untouched.

Names and prefixes must contain valid Unicode. Malformed UTF16 surrogate sequences now fail before signing or dispatch because native UTF8 URI conversion otherwise aliases distinct invalid strings onto one replacement-character blob name. Valid Arabic, emoji and literal replacement characters remain supported. Existing objects and URLs are not rewritten.

- Provision explicitly before operations. EnsureContainerAsync defaults private and does not alter existing ACLs. Inventory anonymous sharing consumers and separately authorize ACL migration.
- Reuse native BlobContainerClient. AddBlobStorageUtils now registers one with validated legacy configuration. Config adapters create clients without a global secret-keyed cache; settings must remain immutable. HTTPS required except loopback HTTP emulator.
- Upload results omit query credentials even when the injected client uses a SAS URI. They identify a private resource and do not grant browser access. Generate a least-privilege read SAS explicitly when sharing is authorized. Existing stored URLs are not rewritten. Endpoint userinfo/fragments are rejected.
- UploadBytes/Stream/Base64 restore historical six/seven-position overloads including logger and optional token; latest eight-position overloads remain. Minimal calls retain latest resolution. Rebuild consumers to use restored overloads.
- No-overwrite is now atomic. Conflicts are native RequestFailedException instead of a racy IOException precheck. expectedETag protects replacements/deletes. Never assume timeout/conflict proves no write. Native SDK retry ownership remains client policy; set Retry.MaxRetries explicitly when single-dispatch is required.
- Buffered uploads/downloads cap at 64 MiB and Base64 input is bounded before decoding. Materialized lists cap at 10,000. Use streaming APIs for larger data. Dispose download Content; upload/destination streams remain borrowed. Failed downloads may leave partial destination bytes.
- Names reject dot/empty segments, controls and absolute paths; folders retain legacy normalization. Review stored aliases before changing user-visible names. No rename occurs.
- SAS validity is 1-60 minutes, HTTPS read-only blob scope. Error describes client signing capability, not account policy. Entra user-delegation SAS remains native responsibility.
- Logger arguments remain source bridges and are no longer invoked. Use host-owned redacted diagnostics; do not add throwing post-write callbacks.

Forward: rebuild consumers, explicitly confirm/provision private containers, qualify synthetic paths, then separately authorize Azure ACL/RBAC/provider acceptance. Rollback can retain old binaries for compile recovery only with unsafe public creation disabled; historical behavior is not safe operational rollback. Preserve existing records/URLs while deliberately migrating sharing. No delete-upload, schema or production-data migration occurs.
