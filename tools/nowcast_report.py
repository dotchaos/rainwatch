"""Merge the nowcast data-pass parts and write the findings at both decision lines (read-only)."""
import json
import subprocess
import sys
from pathlib import Path

parts = ["nowcast_study", "nowcast_study_p1", "nowcast_study_p2", "nowcast_study_p3", "nowcast_study_p4"]
merged = {"leads_min": None, "storms": {}}
for p in parts:
    f = Path("data") / f"{p}.json"
    if f.exists():
        d = json.loads(f.read_text())
        merged["leads_min"] = d["leads_min"]
        merged["storms"].update(d["storms"])
Path("nowcast_report.json").write_text(json.dumps(merged, separators=(",", ":")))
here = Path(__file__).resolve().parent
out = []
for p in ("0.5", "0.3"):
    subprocess.run([sys.executable, str(here / "nowcast_analysis.py"), "nowcast_report.json", "data/forecasts",
                    f"_r{p}.md", "--p", p, "--dec26"], check=True)
    out.append(Path(f"_r{p}.md").read_text())
print("\n\n---\n\n".join(out))
