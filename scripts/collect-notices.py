import json
from importlib import metadata
from pathlib import Path

target = Path("artifacts/licenses/phase3")
target.mkdir(parents=True, exist_ok=True)
count = 0
inventory = json.loads(Path("artifacts/python-sbom.json").read_text())
for package in inventory["packages"]:
    dist = metadata.distribution(package["name"])
    for file in dist.files or []:
        if ".dist-info/" in str(file) and any(
            part in file.name.lower() for part in ("license", "notice", "copying")
        ):
            source = Path(dist.locate_file(file))
            if source.is_file():
                (target / f"{package['name']}-{file.name}").write_bytes(
                    source.read_bytes()
                )
                count += 1
for package in ("@tanstack/react-query", "@tanstack/query-core"):
    source = Path("apps/web/node_modules") / package / "LICENSE"
    (target / (package.replace("/", "_") + "-LICENSE")).write_bytes(source.read_bytes())
print(f"Retained {count} Python and two TanStack upstream notice files")
