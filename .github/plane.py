"""Publish only the tested merge of an owner-reviewed upstream Plane PR."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

REPO = "ykorovko/orca-plane"
CATALOG = Path("orca-catalog.json")


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def version(value):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
        raise ValueError(f"Expected a stable version, got {value!r}")
    return tuple(map(int, value.split(".")))


def select(current, preview):
    if preview:
        return current["version"], current["commit"]
    candidates = []
    pulls = api("pulls?state=closed&base=develop&sort=updated&direction=desc&per_page=100")
    for pr in pulls:
        match = re.fullmatch(r"upstream/([0-9]+\.[0-9]+\.[0-9]+)", pr["head"]["ref"])
        if (match and pr["merged_at"] and pr["user"]["login"] == "github-actions[bot]"
                and (pr["head"]["repo"] or {}).get("full_name") == REPO
                and version(match[1]) > version(current["version"])):
            candidates.append((version(match[1]), pr["number"], match[1]))
    if not candidates:
        print("No newer merged Plane update.", file=sys.stderr)
        return
    _, number, target = max(candidates)
    pr = api(f"pulls/{number}")
    if not pr["merged"] or pr["merged_by"]["login"] != "ykorovko":
        raise RuntimeError(f"PR #{number} was not merged by the maintainer")
    commit = pr["merge_commit_sha"]
    runs = api(f"actions/workflows/ci.yml/runs?event=push&branch=develop&head_sha={commit}")
    if not runs["workflow_runs"] or runs["workflow_runs"][0]["conclusion"] != "success":
        raise RuntimeError(f"Waiting for successful develop CI on {commit}")
    return target, commit


def generate(plugin, entry, preview):
    manifest = json.loads(Path("plane/orca-plugin.json").read_text())
    entry["repository"] = manifest["repository"]
    entry["license"] = manifest["license"]
    if (entry["version"] != os.environ["VERSION"] or entry["commit"] != os.environ["COMMIT"]
            or entry.get("repository") != f"https://github.com/{REPO}"):
        raise ValueError("Unexpected plugin repository, version or commit")
    images = entry["images"]
    for image in [images["icon"], images["cover"], *images["screenshots"]]:
        source = Path(image["path"])
        if (not source.is_relative_to("assets") or ".." in source.parts
                or not (Path("plane") / source).resolve().is_relative_to(Path("plane/assets").absolute())):
            raise ValueError(f"Unexpected image path {source}")
        origin = Path("plane") / source
        if hashlib.sha256(origin.read_bytes()).hexdigest() != image["sha256"]:
            raise ValueError(f"Invalid digest for {source}")
        dest = Path("assets/plane") / source.relative_to("assets")
        if not dest.exists() or dest.read_bytes() != origin.read_bytes():
            dest = Path("assets/plane") / entry["version"] / source.relative_to("assets")
        image["path"] = str(dest)
        if not preview:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origin, dest)
    current = plugin["releases"][0]
    if preview:
        if entry != current:
            raise ValueError("Generated entry does not match the catalog")
        return
    if version(entry["version"]) <= version(current["version"]):
        raise ValueError("Refusing to overwrite an existing version")
    plugin["source"]["ref"] = "develop"
    plugin["releases"].insert(0, entry)


if __name__ == "__main__":
    catalog = json.loads(CATALOG.read_text())
    plane = next(p for p in catalog["plugins"] if p["id"] == "ykorovko.plane")
    preview = os.getenv("PREVIEW") == "true"
    if sys.argv[1] == "select":
        release = select(plane["releases"][0], preview)
        if release:
            print(f"version={release[0]}\ncommit={release[1]}")
    elif sys.argv[1] == "generate":
        result = json.loads(Path(sys.argv[2]).read_text())
        generate(plane, result["result"]["entry"], preview)
        if not preview:
            CATALOG.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")
    else:
        raise SystemExit("Expected select or generate")
