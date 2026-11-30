"""Run native_compare on the archived Nov 30 inputs (data/runs and the 12:38 PM card); read-only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_compare
sys.argv = ["native_compare", "data/runs/2026-11.jsonl", "tests/golden/nov30/live_20261130T2038Z.json", "native_compare"]
native_compare.main()
