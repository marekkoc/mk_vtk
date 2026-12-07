"""
Smoke test: every examples/NN_*.py runs offscreen and saves a screenshot.
Examples that need data outside the repository are skipped when it is missing.

Created: 2026.12.07
Updated: 2026.12.07
"""

import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = sorted((Path(__file__).parents[1] / "examples").glob("[0-9][0-9]_*.py"))


@pytest.mark.parametrize("script", EXAMPLES, ids=[p.stem for p in EXAMPLES])
def test_example_runs(script, tmp_path):
    png = tmp_path / "shot.png"
    result = subprocess.run(
        [sys.executable, str(script), "--screenshot", str(png), "--output-dir", str(tmp_path / "out")],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0 and "Data file not found" in result.stderr:
        pytest.skip(f"{script.name}: example data not available")
    assert result.returncode == 0, result.stderr
    assert png.stat().st_size > 1000
