"""Run native_compare2 (calendar days, six-hour protection window) on the archived Nov 30 inputs; read-only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_compare2
sys.argv = ["native_compare2", "data/runs/2026-11.jsonl", "tests/golden/nov30/live_20261130T2038Z.json", "native_compare2"]
native_compare2.main()
