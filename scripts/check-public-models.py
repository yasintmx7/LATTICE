"""Public catalog observation only. No authentication or inference is performed."""

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx

url = "https://openrouter.ai/api/v1/models"
with (
    httpx.Client(timeout=20, follow_redirects=False, trust_env=False) as client,
    client.stream("GET", url) as response,
):
    response.raise_for_status()
    body = bytearray()
    for chunk in response.iter_bytes():
        body.extend(chunk)
        if len(body) > 4 * 1024 * 1024:
            raise RuntimeError("Catalog size limit")
rows = json.loads(body)["data"]
free = [
    {
        "id": m["id"],
        "context_window": m.get("context_length"),
        "pricing": m.get("pricing"),
    }
    for m in rows
    if "deepseek" in m["id"].lower() and m["id"].endswith(":free")
]
result = {
    "checked_at": datetime.now(UTC).isoformat(),
    "source_url": url,
    "http_status": 200,
    "authentication": False,
    "inference_performed": False,
    "scope": "public catalog, not account entitlement or inference verification",
    "deepseek_free_variants": free,
}
Path("artifacts/ai-public-catalog-check.json").write_text(
    json.dumps(result, indent=2) + "\n"
)
print(
    f"Public catalog recorded; {len(free)} DeepSeek :free variants listed; no inference called"
)
