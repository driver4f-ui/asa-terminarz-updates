"""Check the real public HTTP range contract, including a non-zero offset."""
import hashlib
import json
import os
from urllib.request import Request, urlopen
import zlib

api = "https://api.github.com/repos/driver4f-ui/asa-terminarz-updates/releases"
base = "https://github.com/driver4f-ui/asa-terminarz-updates/releases/download/"
with urlopen(Request(api, headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"]}), timeout=30) as resp:
    releases = [r for r in json.load(resp) if not r["draft"] and not r["prerelease"]
                and any(a["name"] == "asa-files.json" for a in r["assets"])]

def index(release):
    asset = next(a for a in release["assets"] if a["name"] == "asa-files.json")
    with urlopen(asset["browser_download_url"], timeout=45) as response:
        raw = response.read()
    assert "sha256:" + hashlib.sha256(raw).hexdigest() == asset["digest"]
    return json.loads(raw)["files"]

current = releases[0]
files = index(current)
old = {i["name"]: i["sha256"] for i in index(releases[1])} if len(releases)>1 else {}
changed = [i for i in files if old.get(i["name"]) != i["sha256"]]
print(current["tag_name"], "files", len(files), "changed", len(changed),
      "compressed bytes", sum(i["length"] for i in changed), flush=True)
print("Full setup bytes", next(a["size"] for a in current["assets"] if a["name"].startswith("ASA-Terminarz-Setup-") and a["name"].endswith(".exe")))
if old:
    print("Compared with", releases[1]["tag_name"], [i["name"] for i in changed[:15]])
size = sum(i["length"] for i in files)
url = base + current["tag_name"] + "/asa-files.bin"
for item in files:
    if item["name"] not in ("CO_NOWEGO.txt", "ASA-Terminarz-Windows.exe"):
        continue
    a = item["offset"]
    b = a + item["length"] - 1
    with urlopen(Request(url, headers={"Range": f"bytes={a}-{b}"}), timeout=60) as response:
        assert response.status == 206, response.status
        assert response.headers["Content-Range"] == f"bytes {a}-{b}/{size}"
        assert hashlib.sha256(zlib.decompress(response.read())).hexdigest() == item["sha256"]
        print("Verified 206", item["name"], item["length"])
