"""Put the skill's scripts/ folder on sys.path for the tests (shared; synced into both skills)."""
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR / "scripts"))
