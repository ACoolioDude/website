#!/usr/bin/env python3
"""Fetch the list of ebuilds from the Codeberg overlay and write ebuilds.json."""
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone

OWNER = "ACoolioDude"
REPO = "acooliodude-overlay"
REF = "main"
API = f"https://codeberg.org/api/v1/repos/{OWNER}/{REPO}/contents"
SKIP = {"metadata", "profiles", "eclass", "licenses", "scripts", "packages"}


def list_dir(path=""):
    url = f"{API}/{urllib.parse.quote(path)}?ref={REF}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)


def main():
    packages = []
    for cat in list_dir():
        name = cat["name"]
        if cat["type"] != "dir" or name.startswith(".") or name in SKIP:
            continue
        for pkg in list_dir(name):
            if pkg["type"] != "dir":
                continue
            prefix = pkg["name"] + "-"
            versions = []
            for f in list_dir(f"{name}/{pkg['name']}"):
                if f["type"] == "file" and f["name"].endswith(".ebuild"):
                    base = f["name"][: -len(".ebuild")]
                    versions.append(base[len(prefix):] if base.startswith(prefix) else base)
            if versions:
                packages.append({
                    "category": name,
                    "package": pkg["name"],
                    "versions": sorted(versions),
                })

    packages.sort(key=lambda p: (p["category"], p["package"]))
    data = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "repo": f"https://codeberg.org/{OWNER}/{REPO}",
        "packages": packages,
    }
    with open("ebuilds.json", "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    print(f"Wrote {len(packages)} ebuild packages")


if __name__ == "__main__":
    main()