"""Any module can be imported first: main.py puts fit_score on the path, but a
test of a smaller module does not import main. No test ever probes a provider."""

import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND.parents[1] / "skills" / "journal-atlas" / "scripts"))
os.environ["MODEL_PROBE"] = "off"
