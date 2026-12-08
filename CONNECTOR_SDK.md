# Connector and provider extension contracts

`lattice.connectors.Connector` is the replaceable protocol. A factory receives `ConnectorContext(db, workspace_id, request)` from trusted orchestration. Register it with `ConnectorRegistry.register(capabilities, factory)` in `default_registry`; the research stages discover it by selected platform ID without platform-specific changes to orchestration. Credentials and endpoints must come from trusted server configuration, never the research request or source text.

Capabilities declare identifier, platforms, operations, authentication, availability, limitations, timeout, requests/minute and the normalized result schema. Implement `search → list[SourceHit]`, `fetch_source → EvidenceRecord`, `fetch_metadata`, `fetch_profile`, `health` and `validate_authentication`. A declared unsupported operation must raise `CAPABILITY_UNAVAILABLE`; it must not fabricate a response. Operation-level rate enforcement for a future remote connector is required before enabling it; the current upload connector uses no external API quota and inherits API/job bounds.

## Current implementation

`OwnedUploadsConnector` searches only the bound workspace's ready, unexpired, non-deleted UTF-8 text/CSV/JSON uploads. Explicit file IDs are rechecked against the bound workspace. Uploaded PDFs/images may be discovered, but `fetch_source` reports `EXTRACTION_UNAVAILABLE`; it does not parse or run them. Publication date/domain restrictions exclude uploads because that metadata is unknown. Public profile access is unsupported. Metadata returns unknown author/publication as null. Health checks the actual database connection.

`agent_reach`, `crawl4ai`, `searxng` and `rsshub` are capability descriptors only and remain unavailable. No third-party collection service is called, installed or assumed hosted for free. Registering future factories requires the separate phase review, access/license assessment, configured rate policy and connector security tests.

## Evidence contract

`schemas.EvidenceRecord` is the sole normalization input. Include UUID; platform; original source URL/title/reference; nullable author, publication time and engagement; actual UTC retrieval time; bounded content/type; metadata; extraction method; provenance; verification status; and SHA-256 of actual UTF-8 content. Owned files use `urn:lattice:upload:<id>` rather than an invented public URL. A hash match establishes integrity, not factual truth. The default verification status is `unverified`.

`evidence.persist_record` deduplicates the workspace/platform/reference source and source/content-hash version. Search results and citations point to those stored records. Original file bytes have a separate upload hash; UTF-8 BOM removal can legitimately change the extracted-text hash. Missing facts remain null. Never infer authors, original timestamps, popularity, locations, entity relationships or citations merely to fill fields.

Source strings are untrusted. Do not execute commands, evaluate expressions, deserialize objects, render raw HTML or let content select tools, budgets, keys or URLs. Future remote fetches require pinned DNS/redirect egress protection; the existing resolver is a validation helper, not a complete transport.

## Provider boundary

`lattice.providers.Provider` declares an ID, model-to-capability mapping and a future `generate` operation receiving bounded untrusted evidence and a budget. `ProviderRegistry` is deliberately empty. Capability discovery lists future text, structured output, tools, reasoning, vision and embeddings without claiming model availability. Provider configurations can persist disabled preferences/priority only; keys and enabled models are rejected by the API. Zero-cost mode and zero spend are enforced by schemas and database constraints. No provider usage is invented. Priority is the future fallback order input; no fallback calls occur in Phase 3.

Before any provider is enabled, implement actual entitlement verification, atomic token/cost reservations, cancellation/uncertain-consumption accounting, private credential rotation and capability/fallback tests. The core upload/evidence pipeline already runs without generative AI.

Tests cover actual upload connector search/fetch/metadata/health/auth behavior, null metadata, unsupported operations, content hashes, private scope and retention. See [TEST_REPORT.md](TEST_REPORT.md).
