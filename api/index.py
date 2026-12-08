"""Optional personal/non-commercial Vercel Python entry point; see free-tier constraints."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services/api/src"))
from lattice.app import create_app

app = create_app()
