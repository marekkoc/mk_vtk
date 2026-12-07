"""
docs/api.md matches the docstrings (regenerate with scripts/make_api_docs.py).

Created: 2026.12.07
Updated: 2026.12.07
"""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "make_api_docs.py"


def test_api_docs_up_to_date():
    result = subprocess.run([sys.executable, str(SCRIPT), "--check"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
