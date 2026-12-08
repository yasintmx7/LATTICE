"""Use a separate test database; never truncate a development or production database."""

import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
for key in ("LATTICE_DATABASE_URL", "LATTICE_DATABASE_ADMIN_URL"):
    url = make_url(os.environ[key])
    test_name = os.environ.get("LATTICE_TEST_DATABASE", "lattice_test")
    if not test_name.endswith("_test"):
        raise SystemExit("Isolated test database must end in _test")
    os.environ[key] = url.set(database=test_name).render_as_string(hide_password=False)
os.environ["LATTICE_ENVIRONMENT"] = "test"
os.environ["LATTICE_AUTH_MODE"] = "local"
os.environ["LATTICE_STORAGE_MODE"] = "local"
os.environ["LATTICE_LOCAL_STORAGE"] = ".local/test-uploads"
subprocess.run([sys.executable, "scripts/migrate.py"], check=True)
raise SystemExit(
    subprocess.call(
        [sys.executable, "-m", "pytest", "services/api/tests", *sys.argv[1:]],
        cwd=Path(__file__).resolve().parents[1],
    )
)
