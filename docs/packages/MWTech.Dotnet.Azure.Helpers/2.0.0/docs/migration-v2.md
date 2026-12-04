# Azure.Helpers version 2 migration

Release target2.0.0 is approved. Existing identity is preserved. Rebuild affected consumers; existing CLR signatures remain, but safety behavior and Azure.Identity dependency justify a major version.

1. Prefer one host-owned native TokenCredential passed to the new credential overload or directly to SDK clients. Choose managed identity or service principal explicitly; no developer fallback.
2. Legacy config accepts nonempty tenant/client GUIDs, null/client_credentials grant, one absolute https/api resource scope ending /.default, and three Azure authority hosts. BaseUrl/ApiUrl remain source properties but do not drive token requests.
3. useAdfs=true and bypassCertificate=true fail before network. Inventory federation consumers and migrate to a separately verified trusted provider. AD FS is no longer claimed supported. Never restore accept-all TLS.
4. Default retryCount=3 is retained as a source bridge. Nondefault values fail; configure native retry options. The helper never constructs token HTTP requests or retries disposed request content.
5. Use absolute ExpiresOn; never log token results. Message parsers must migrate because raw bodies are removed. Static config calls construct a credential each time; repeated calls should migrate to DI/native reuse.

Forward: deploy rebuilt consumers with explicit settings, verify synthetic boundaries, then obtain separately authorized Azure/federation acceptance. No persisted token format or customer data is migrated. Rollback preserves old packages for compile recovery but must not enable TLS bypass or unsafe retries. Credential rotation requires explicit host-owned replacement, not mutation of the DI snapshot.
