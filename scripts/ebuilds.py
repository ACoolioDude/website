import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

OWNER = "ACoolioDude"
REPO = "acooliodude-overlay"
REF = "main"
REPO_URL = f"https://codeberg.org/{OWNER}/{REPO}.git"
SKIP = {"metadata", "profiles", "eclass", "licenses", "scripts", "packages"}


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
    tmpdir = tempfile.mkdtemp(prefix="ebuilds-")
    try:
        repo_dir = Path(tmpdir) / "overlay"
        subprocess.run(
            ["git", "clone", "--depth", "1", "--branch", REF, REPO_URL, str(repo_dir)],
            check=True,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )

        for cat_dir in sorted(repo_dir.iterdir()):
            name = cat_dir.name
            if not cat_dir.is_dir() or name.startswith(".") or name in SKIP:
                continue

            for pkg_dir in sorted(cat_dir.iterdir()):
                if not pkg_dir.is_dir() or pkg_dir.name.startswith("."):
                    continue

                prefix = pkg_dir.name + "-"
                versions = []
                ebuild_files = []
                for f in pkg_dir.iterdir():
                    if f.is_file() and f.name.endswith(".ebuild"):
                        base = f.name[: -len(".ebuild")]
                        ver = base[len(prefix) :] if base.startswith(prefix) else base
                        versions.append(ver)
                        ebuild_files.append((ver, f))

                if not versions:
                    continue

                versions.sort()
                non_live = [(v, p) for v, p in ebuild_files if v != "9999"]
                _, target_path = sorted(non_live)[-1] if non_live else ebuild_files[0]

                desc = ""
                homepage = ""
                try:
                    content = target_path.read_text(encoding="utf-8", errors="replace")
                    desc = parse_var(content, "DESCRIPTION")
                    homepage = parse_var(content, "HOMEPAGE")
                except Exception as exc:
                    print(f"Warning: could not read {target_path}: {exc}")

                entry = {
                    "category": name,
                    "package": pkg_dir.name,
                    "versions": versions,
                }
                if desc:
                    entry["desc"] = desc
                if homepage:
                    entry["homepage"] = homepage
                packages.append(entry)

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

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