import os
import shutil

import pytest


def pytest_sessionstart(session):
    """Locally, tests for a missing scanner are skipped. In CI every scanner must be installed."""
    missing = [name for name in ("ai_sec", "trivy", "checkov", "tflint") if not shutil.which(name)]
    if os.environ.get("CI") and missing:
        pytest.exit(f"CI is set but these are not on PATH: {', '.join(missing)}", returncode=1)
