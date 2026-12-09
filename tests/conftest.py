import subprocess, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))


@pytest.fixture(scope='session')
def dist():
    """Build the site once and return dist/."""
    subprocess.run([sys.executable, 'build.py'], cwd=ROOT, check=True, capture_output=True)
    return ROOT / 'dist'
