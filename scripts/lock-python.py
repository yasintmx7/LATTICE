"""Maintainer command: lock installed distributions against published PyPI artifact hashes."""

import json
from importlib import metadata
from pathlib import Path

import httpx

development = {
    "pytest",
    "pytest-asyncio",
    "ruff",
    "iniconfig",
    "packaging",
    "pluggy",
    "pygments",
}
runtime_lines = [
    "# Exact versions and all published distribution hashes; Python 3.12.\n# Regenerate deliberately with scripts/lock-python.py.\n--require-hashes"
]
test_lines = ["--require-hashes", "-r requirements.lock"]
inventory = []
with httpx.Client(timeout=30, follow_redirects=False) as client:
    for dist in sorted(
        metadata.distributions(), key=lambda d: d.metadata["Name"].lower()
    ):
        name, version = dist.metadata["Name"], dist.version
        normalized = name.lower().replace("_", "-")
        if normalized in {"lattice-core", "pip", "setuptools"}:
            continue
        response = client.get(f"https://pypi.org/pypi/{name}/{version}/json")
        response.raise_for_status()
        hashes = sorted({f["digests"]["sha256"] for f in response.json()["urls"]})
        if not hashes:
            raise RuntimeError(f"No published hashes for {name}")
        line = f"{name}=={version}" + "".join(
            f" \\\n    --hash=sha256:{h}" for h in hashes
        )
        (test_lines if normalized in development else runtime_lines).append(line)
        license_name = (
            dist.metadata.get("License-Expression")
            or "; ".join(
                c
                for c in dist.metadata.get_all("Classifier", [])
                if c.startswith("License ::")
            )
            or (dist.metadata.get("License") or "UNDECLARED").splitlines()[0]
        )
        inventory.append(
            {
                "name": name,
                "version": version,
                "purl": f"pkg:pypi/{normalized}@{version}",
                "license": license_name,
                "sha256": hashes,
                "scope": "development" if normalized in development else "runtime",
            }
        )
Path("services/api/requirements.lock").write_text("\n".join(runtime_lines) + "\n")
Path("services/api/requirements-test.lock").write_text("\n".join(test_lines) + "\n")
Path("artifacts").mkdir(exist_ok=True)
Path("artifacts/python-sbom.json").write_text(
    json.dumps(
        {"format": "lattice-dependency-inventory-v1", "packages": inventory}, indent=2
    )
    + "\n"
)
print(f"Locked and inventoried {len(inventory)} distributions; no credentials included")
