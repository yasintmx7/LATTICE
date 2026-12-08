import os
import sys

import uvicorn
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
if "--test" in sys.argv:
    for key in ("LATTICE_DATABASE_URL", "LATTICE_DATABASE_ADMIN_URL"):
        url = make_url(os.environ[key])
        os.environ[key] = url.set(database="lattice_test").render_as_string(
            hide_password=False
        )
    os.environ["LATTICE_ENVIRONMENT"] = "test"
    os.environ["LATTICE_ENABLE_TEST_FAILURES"] = "true"
    os.environ["LATTICE_LOCAL_STORAGE"] = ".local/test-uploads"
uvicorn.run(
    "lattice.app:create_app",
    factory=True,
    host="127.0.0.1",
    port=8000,
    access_log=False,
)
