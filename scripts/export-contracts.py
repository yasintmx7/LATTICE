import json
from pathlib import Path

from lattice.app import create_app
from lattice.config import Settings

# Schema generation does not connect to a database or use real credentials.
settings = Settings(
    _env_file=None,
    environment="test",
    auth_mode="local",
    storage_mode="local",
    database_url="postgresql+asyncpg://schema:schema@127.0.0.1/schema_test",
    secret_key="schema-generation-only-not-an-authentication-secret",
)
path = Path("packages/contracts/openapi.json")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(
    json.dumps(create_app(settings).openapi(), indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
print("Exported versioned OpenAPI contract")
