"""Small public version check independent of anonymous REST quotas."""
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.request import Request, urlopen

repo = "driver4f-ui/asa-terminarz-updates"
api = f"https://api.github.com/repos/{repo}/releases/latest"
req = Request(api, headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
with urlopen(req, timeout=30) as reply:
    release = json.load(reply)
tag = release["tag_name"]
if not re.fullmatch(r"terminarz-v[0-9]{1,4}(?:\.[0-9]{1,4}){2}", tag):
    raise ValueError("Invalid version")
assets = {a["name"]: a for a in release["assets"]}
digest = assets["asa-files.json"]["digest"]
if "asa-files.bin" not in assets or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
    raise ValueError("Incomplete file update")
record = dict(version=tag.removeprefix("terminarz-v"), index_sha256=digest[7:],
              notes=(release.get("body") or "").strip()[:600])
name = "asa-update.json"
if name not in assets:
    Path(name).write_text(json.dumps(record,ensure_ascii=False),encoding="utf-8")
    subprocess.run(["gh","release","upload",tag,name,"--repo",repo],check=True)
for attempt in range(6):
    try:
        # Match the desktop URL, without a token or API headers.
        with urlopen(Request(f"https://github.com/{repo}/releases/latest/download/{name}",
                             headers={"Cache-Control":"no-cache"}),timeout=20) as reply:
            downloaded = json.load(reply)
        if downloaded["version"] != record["version"] or downloaded["index_sha256"] != record["index_sha256"]:
            raise ValueError("Stale public update file")
        print("Anonymous update check verified:",record["version"])
        break
    except (OSError,ValueError):
        if attempt == 5:
            raise
        time.sleep(8)
