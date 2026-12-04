#!/usr/bin/env python3
"""Fetch exact public distribution inputs into an explicit external verification directory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parent.parent
lock = json.loads((root / "catalogue/distributions.json").read_text(encoding="utf-8"))
rows = lock["packages"]
if len(rows) != 17 or len({p["id"] for p in rows}) != 17:
    raise SystemExit("Expected seventeen unique pinned distribution inputs")
args.output.mkdir(parents=True, exist_ok=True)
result = []
for item in rows:
    if not re.fullmatch(r"MWTech[.][A-Za-z0-9.]+", item["id"]):
        raise SystemExit("Unexpected distribution identity")
    url = "https://api.nuget.org/v3-flatcontainer/" + item["id"].lower() + "/" + item["version"] + "/" + item["id"].lower() + "." + item["version"] + ".nupkg"
    if url != item["public_package_url"]:
        raise SystemExit("Expected the exact official public download URL")
    target = args.output / (item["id"] + "." + item["version"] + ".nupkg")
    if not target.exists():
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read(20 * 1024 * 1024 + 1)
        if len(data) > 20 * 1024 * 1024:
            raise SystemExit("Distribution exceeds the verification download bound")
        if hashlib.sha256(data).hexdigest().lower() != item["sha256"].lower():
            raise SystemExit("Downloaded distribution differs from its pinned hash")
        target.write_bytes(data)
    if hashlib.sha256(target.read_bytes()).hexdigest().lower() != item["sha256"].lower():
        raise SystemExit("Cached verification input differs from its pinned hash")
    result.append({"id":item["id"],"version":item["version"],"input_path":str(target.resolve()),"input_sha256":item["sha256"],"public_package_url":url})
(args.output / "package-inputs.json").write_text(json.dumps({"packages":result},indent=2)+"\n",encoding="utf-8")
print("Seventeen exact public distributions verified; no source packages are rebuilt.")
