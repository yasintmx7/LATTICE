"""Check candidate Git files for this environment's secret values without printing them."""

import json
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

values = dotenv_values(".env")
secrets = []
for credential in json.loads(values.get("LATTICE_AI_APPLICATION_CREDENTIALS") or "{}").values():
    api_key = credential.get("api_key")
    if api_key and len(api_key) >= 8:
        secrets.append(api_key.encode())
for key, value in values.items():
    if not value:
        continue
    if (
        any(part in key for part in ("SECRET_KEY", "WORKER_TOKEN", "SERVICE_KEY"))
        and len(value) >= 20
    ):
        secrets.append(value.encode())
    if "DATABASE" in key and "URL" in key:
        password = urlsplit(value).password
        if password and len(password) >= 12:
            secrets.append(password.encode())
paths = (
    subprocess.check_output(["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"])
    .decode()
    .split("\0")
)
matches = []
for name in set(paths):
    if not name or not Path(name).is_file():
        continue
    content = Path(name).read_bytes()
    if any(secret in content for secret in secrets):
        matches.append(name)
if matches:
    print("Secret value found in candidate files: " + ", ".join(sorted(matches)))
    raise SystemExit(1)
print(
    f"Checked {len(set(paths)) - 1} Git candidate files; no configured secret values found"
)
