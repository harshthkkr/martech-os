import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "automations" / "outreach-harness"))
sys.path.insert(0, str(ROOT / "automations" / "meeting-actions"))
sys.path.insert(0, str(ROOT / "automations" / "run-tracker"))
os.environ.setdefault("RUN_TRACKER_NO_GIT", "1")
