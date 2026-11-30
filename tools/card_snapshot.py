"""Read-only: save the live.json the site served at given times, from the update runs' github-pages artifacts
(retained only briefly). Writes snapshots/live_<run created, UTC>.json and a short summary."""
import io
import json
import os
import sys
import tarfile
import zipfile
from pathlib import Path

import requests

REPO = "dotchaos/rainwatch"
RUNS = sys.argv[1:] or ["46440335676", "46443159183", "46445990136", "46448953825", "46451883537", "46454783489"]   # Nov 30 6:33–7:50 AM cards (7:53 AM shower verification event)
H = {"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"}

Path("snapshots").mkdir(exist_ok=True)
print("# Site snapshots\n")
for rid in RUNS:
    run = requests.get(f"https://api.github.com/repos/{REPO}/actions/runs/{rid}", headers=H, timeout=60).json()
    arts = requests.get(f"https://api.github.com/repos/{REPO}/actions/runs/{rid}/artifacts", headers=H, timeout=60).json()["artifacts"]
    pages = [a for a in arts if a["name"] == "github-pages" and not a["expired"]]
    if not pages:
        print(f"- run {rid} ({run.get('created_at')}): no unexpired github-pages artifact")
        continue
    z = requests.get(pages[0]["archive_download_url"], headers=H, timeout=120)
    tar = zipfile.ZipFile(io.BytesIO(z.content)).read("artifact.tar")
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        names = t.getnames()
        live = next(n for n in names if n.endswith("live.json") and "/details/" not in n)
        data = t.extractfile(live).read()
    stamp = run["created_at"].replace(":", "").replace("-", "")[:13]
    Path(f"snapshots/live_{stamp}Z.json").write_bytes(data)
    d = json.loads(data)
    print(f"- run {rid}: created {run['created_at']}, updated {run['updated_at']}; {live} ({len(data)} bytes); "
          f"top-level keys: {sorted(d)[:25]}")
