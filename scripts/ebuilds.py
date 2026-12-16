#!/usr/bin/env python3
"""Fetch the list of ebuilds from Codeberg overlay."""
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone

OWNER = "ACoolioDude"
REPO = "acooliodude-overlay"
REF = "main"
API = f"https://codeberg.org/api/v1/repos/{OWNER}/{REPO}/contents"
RAW = f"https://codeberg.org/{OWNER}/{REPO}/raw/branch/{REF}"
SKIP = {"metadata", "profiles", "eclass", "licenses", "scripts", "packages"}


def list_dir(path=""):
    url = f"{API}/{urllib.parse.quote(path)}?ref={REF}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)


def fetch_raw(path):
    url = f"{RAW}/{urllib.parse.quote(path)}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_var(text, var):
    match = re.search(rf'^{var}=(["\'])(.*?)\1', text, re.MULTILINE | re.DOTALL)
    if not match:
        match = re.search(rf'^{var}=([^\s#]+)', text, re.MULTILINE)
    if not match:
        return ""
    value = match.group(match.lastindex).strip()
    return " ".join(value.split())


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
            ebuild_files = []
            for f in list_dir(f"{name}/{pkg['name']}"):
                if f["type"] == "file" and f["name"].endswith(".ebuild"):
                    base = f["name"][: -len(".ebuild")]
                    ver = base[len(prefix):] if base.startswith(prefix) else base
                    versions.append(ver)
                    ebuild_files.append((ver, f["name"]))

            if not versions:
                continue

            versions.sort()
            non_live = [(v, fn) for v, fn in ebuild_files if v != "9999"]
            _, target_file = sorted(non_live)[-1] if non_live else ebuild_files[0]

            desc = ""
            homepage = ""
            try:
                content = fetch_raw(f"{name}/{pkg['name']}/{target_file}")
                desc = parse_var(content, "DESCRIPTION")
                homepage = parse_var(content, "HOMEPAGE")
            except Exception as exc:
                print(f"Warning: could not fetch {name}/{pkg['name']}/{target_file}: {exc}")

            entry = {
                "category": name,
                "package": pkg["name"],
                "versions": versions,
            }
            if desc:
                entry["desc"] = desc
            if homepage:
                entry["homepage"] = homepage
            packages.append(entry)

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