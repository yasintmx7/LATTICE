# Model registry

Models are discovered from fixed official provider endpoints, scoped to workspace and credential fingerprint. Identifiers are validated and never hardcoded as guaranteed free models. Catalog pages and responses are bounded. Key rotation invalidates prior discovery; re-test the replacement key.

Each entry records provider, exact identifier, display name, optional family, context/output limits, capability flags, pricing metadata, discovery timestamp, availability and credential scope. Unknown capability, pricing, quota and context fields remain unknown. A catalog connection test verifies metadata access only; inference status is separate.

Execution requires selected model IDs, enabled provider, data consent, fresh matching catalog metadata and a deployment-owner free-access receipt. Receipts may supply verified capability/context limits when the catalog omits them. Explicit negative catalog capabilities cannot be overridden. Catalog and receipts expire after at most 24 hours. No model is automatically enabled after discovery.

Text, streaming, structured output, tool proposals, reasoning, vision and embeddings are represented separately. Current image-analysis workflow is unavailable. Embeddings return bounded vectors without creating a vector database. Tool proposals never automatically execute.

The public OpenRouter catalog observation is recorded in `artifacts/ai-public-catalog-check.json`: no DeepSeek identifier ending in `:free` was observed at that timestamp. This does not verify account access or inference and does not establish availability elsewhere.
