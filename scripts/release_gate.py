"""Offline candidate and read-only catalog checks. No public write credentials."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import subprocess
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "maintenance"
OWNER = "djkt2067-byte"
REPOS = {k: OWNER + "/Jellyfin-Studio-" + v for k, v in (
    ("src", "Source"), ("dist", "Distribution"))}
GUID = "14bb9567-bde1-4b37-8e38-9543d01c3459"
CATEGORIES = ["New Features", "Improvements", "Bug Fixes", "Reliability",
              "Security", "Compatibility", "Important Notes", "Resources"]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate JSON key")
    return dict(pairs)


def parse(data):
    return json.loads(data, object_pairs_hook=unique)


def load(file):
    return parse(Path(file).read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def version(tag):
    match = re.fullmatch(r"v((?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))(?:-exp\.([1-9]\d*))?", tag)
    require(match, f"bad tag {tag}")
    result = match[1] + "." + (match[2] or "0")
    require(max(map(int, result.split("."))) <= 65534, "invalid assembly component")
    return result


def channel(tag):
    return "experimental" if "-exp." in tag else "stable"


def base(repo, tag):
    return f"https://github.com/{REPOS[repo]}/releases/download/{tag}"


def render(tag, notes):
    version(tag)
    require(isinstance(notes, dict) and set(notes) <= set(CATEGORIES), "unknown section")
    require({"Compatibility", "Important Notes"} <= notes.keys() and len(notes) >= 3,
            "include changes, compatibility and safety guidance")
    output = []
    seen = set()
    for key in CATEGORIES:
        if key not in notes:
            continue
        bullets = notes[key]
        require(type(bullets) is list and bullets, f"empty {key}")
        output.append("## " + key)
        for line in bullets:
            require(type(line) is str and line.isprintable() and 0 < len(line) <= 100
                    and line == line.strip() and line.casefold() not in seen
                    and not re.search(r"(^[-*#]|https?:|<|example\.invalid|\b(?:TODO|FIXME|placeholder)\b)", line, re.I),
                    f"invalid bullet in {tag}: {line}")
            seen.add(line.casefold())
            output.append("- " + line)
        output.append("")
    body = "\n".join(output) + f"\n[GPLv3 source](https://github.com/{REPOS['src']}/releases/tag/{tag})"
    require(len(body) <= 1500, f"notes exceed 1500 in {tag}")
    return body


def validate(notes, history):
    require(bool(history) and set(history) <= notes.keys(), "missing historical notes")
    used = set()
    for tag, sections in notes.items():
        render(tag, sections)
        changes = [s for k, lines in sections.items()
                   if k not in ("Resources", "Compatibility", "Important Notes") for s in lines]
        require(changes and all(x.casefold() not in used for x in changes), "missing or repeated changes")
        used.update(x.casefold() for x in changes)
        if tag in history:
            abi = history[tag]["entry"]["targetAbi"]
            require(".".join(abi.split(".")[:3]) in " ".join(sections["Compatibility"]), "ABI notes mismatch")
        if channel(tag) == "experimental":
            safety = " ".join(sections["Important Notes"]).lower()
            require(all(x in safety for x in ("pause", "back up", "rollback")), "missing safety warning")


def catalogs(location, history, notes, mode):
    require({p.name for p in Path(location).glob("*.json")} == {"stable.json", "experimental.json"},
            "unexpected feed")
    for ch in ("stable", "experimental"):
        doc = load(Path(location) / (ch + ".json"))
        require(len(doc) == 1 and doc[0]["guid"] == GUID and doc[0]["name"] == "Jellyfin Studio", ch)
        tags = sorted([t for t in history if channel(t) == ch],
                      key=lambda t: list(map(int, version(t).split("."))), reverse=True)
        require(doc[0]["imageUrl"] == base("dist", tags[0]) + "/studio.png", "image URL")
        require({k: v for k, v in doc[0].items() if k not in ("imageUrl", "versions")} == {
            "guid": GUID, "name": "Jellyfin Studio", "owner": "Jellyfin Studio Project",
            "category": "General", "overview": "Studio modules, diagnostics, and recovery",
            "description": "Central administration for Jellyfin Studio."}, "changed catalog identity")
        entries = doc[0]["versions"]
        require(len(entries) == len(tags), "catalog history differs")
        for row, tag in zip(entries, tags):
            item = history[tag]
            require(item["channel"] == ch and row["version"] == version(tag), "channel/version/order")
            require({k: v for k, v in row.items() if k != "changelog"} == item["entry"], "changed history")
            abi = ".".join(row["targetAbi"].split(".")[:3])
            name = f"Jellyfin-Studio-{tag[1:]}-for-Jellyfin-{abi}.zip"
            require(row["sourceUrl"] == base("dist", tag) + "/" + name, "download URL")
            require(name in item["dist"]["assets"], "unlisted ZIP")
            check_text(item, tag, "catalog", row["changelog"], notes, mode)


def check_text(item, tag, kind, actual, notes, mode):
    if mode == "original" and "original" in item:
        require(sha(actual.encode()) == item["original"][kind], f"original text drift {tag} {kind}")
    else:
        require(actual.strip().replace("\r\n", "\n") == render(tag, notes[tag]), f"note drift {tag} {kind}")


def verify_zip(tag, kind, blob, entry):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        require(len(set(names)) == len(names) and all(not re.search(r"(^/|\\|:|(^|/)\.\.(/|$))", n)
                for n in names) and z.testzip() is None, "unsafe or corrupt archive")
        prefix = "src/Jellyfin.Plugin.Studio/" if kind == "src" else ""
        meta = parse(z.read(prefix + "meta.json"))
        require(meta["guid"] == GUID and meta["name"] == "Jellyfin Studio"
                and meta["targetAbi"] == entry["targetAbi"], f"{tag} identity")
        legacy = kind == "src" and tag in {f"v0.2.0-exp.{i}" for i in range(4, 10)}
        require(meta["version"] == ("0.2.0.0" if legacy else version(tag)), f"{tag} version")
        if kind == "src":
            require({"LICENSE", "README.md", "scripts/Build-Studio.ps1", prefix + "Jellyfin.Plugin.Studio.csproj",
                     "src/Studio.Core/Studio.Core.csproj"} <= set(names), "missing source files")
            require(b"GNU GENERAL PUBLIC LICENSE" in z.read("LICENSE") and b"Version 3" in z.read("LICENSE"),
                    "missing GPLv3")
            require(not any(n.lower().endswith((".dll", ".exe", ".pdb", ".env", ".pem"))
                            or ".git/" in n for n in names), "unexpected source contents")
        else:
            require(set(names) == {"meta.json", "GPL-3.0.txt", "SOURCE-NOTICE.txt", "studio.png",
                                    "Jellyfin.Plugin.Studio.dll", "Studio.Core.dll"}, "binary layout")
            require(hashlib.md5(blob, usedforsecurity=False).hexdigest() == entry["checksum"], "catalog MD5")


def fetch(url, api=False):
    headers = {"User-Agent": "Jellyfin-Studio-release-verifier"}
    if api and os.getenv("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as resp:
        return resp.read()


def baseline(ref, history, notes):
    require(re.fullmatch("[0-9a-f]{40}", ref), "invalid base")
    prior_history = {}
    for key, values in (("history", history), ("notes", notes)):
        prior = parse(subprocess.check_output(["git", "show", f"{ref}:maintenance/{key}.json"], cwd=ROOT))
        for tag, item in prior.items():
            if tag in history and (key == "history" or tag in prior_history):
                require(values[tag] == item, f"historical {key} changed for {tag}")
            elif key == "history":
                raise ValueError("historical release removed")
        if key == "history":
            prior_history = prior


def assets(kind, history, notes, mode, cache=None):
    root = f"https://api.github.com/repos/{REPOS[kind]}"
    records = load(cache / (kind + "-releases.json")) if cache else parse(fetch(root + "/releases?per_page=100", True))
    tags = load(cache / (kind + "-tags.json")) if cache else parse(fetch(root + "/tags?per_page=100", True))
    require(set(history) == {r["tag_name"] for r in records if not r["draft"]}, "unexpected release")
    require(set(history) == {t["name"] for t in tags}, "unexpected public tag")
    refs = {t["name"]: t["commit"]["sha"] for t in tags}
    for tag, item in history.items():
        pinned = item[kind]
        release = next(x for x in records if x["tag_name"] == tag)
        require(not release["draft"] and release["prerelease"] == (channel(tag) == "experimental")
                and refs[tag] == pinned["commit"] and all(release[k] == pinned[k] for k in
                ("id", "created_at", "published_at", "name", "prerelease")), f"release drift {tag}")
        check_text(item, tag, kind, release["body"], notes, mode)
        expected = pinned["assets"]
        require(set(expected) == {x["name"] for x in release["assets"]}, "asset list")
        files = {}
        for a in release["assets"]:
            name = a["name"]
            info = expected[name]
            url = base(kind, tag) + "/" + name
            require(re.fullmatch(r"[\w.-]+", name) and name not in (".", "..")
                    and info["url"] == url == a["browser_download_url"] and info["id"] == a["id"], "asset URL or ID")
            require(a["digest"] == "sha256:" + info["sha256"], "GitHub digest mismatch")
            data = (cache / "downloads" / kind / tag / name).read_bytes() if cache else fetch(url)
            require(len(data) == info["size"] and sha(data) == info["sha256"], "SHA-256 mismatch " + name)
            files[name] = data
        name = (item["entry"]["sourceUrl"].split("/")[-1] if kind == "dist"
                else f"Jellyfin-Studio-{tag[1:]}-source.zip")
        require(files[name+".sha256"].decode("utf-8-sig").split() == [sha(files[name]), name], "SHA sidecar")
        verify_zip(tag, kind, files[name], item["entry"])
        if "original" not in item:
            if kind == "dist":
                require(files[f"Jellyfin-Studio-{tag[1:]}-release-notes.md"].decode() ==
                        render(tag, notes[tag]), "attached notes differ")
                require({"studio.png", "SHA256SUMS.txt", "Restore-StudioLock.ps1",
                         "PremiereProtection.md", "Windows-Updates.md", "Update-StudioOffline.ps1"}
                        <= files.keys(), "missing recovery assets")
                with zipfile.ZipFile(io.BytesIO(files[name])) as z:
                    require(files["studio.png"] == z.read("studio.png"), "artwork differs")
            else:
                with zipfile.ZipFile(io.BytesIO(files[name])) as z:
                    require(b"Build-Studio.ps1" in z.read("README.md") and "NOTICE.md" in z.namelist(),
                            "missing instructions")
        if "SHA256SUMS.txt" in files:
            for line in files["SHA256SUMS.txt"].decode("utf-8-sig").splitlines():
                digest, filename = line.split()
                require(sha(files[filename]) == digest, "SHA256SUMS")
        print(kind, tag, len(files), "verified")


if __name__ == "__main__":
    notes, history = (load(POLICY / f"{name}.json") for name in ("notes", "history"))
    validate(notes, history)
    action, *args = sys.argv[1:]
    if action == "render":
        print(render(args[0], notes[args[0]]))
    elif action == "candidate-notes":
        tag, = args
        require(tag not in history, "historical versions are immutable")
        print(render(tag, notes[tag]))
    elif action == "check":
        kind, mode, *cache = args
        require(mode in ("original", "approved") and kind in REPOS, "invalid mode")
        folder = Path(cache[0]) if cache else None
        if kind == "dist":
            catalogs(folder / "dist/manifests" if folder else ROOT / "manifests", history, notes, mode)
        assets(kind, history, notes, mode, folder)
    elif action == "baseline":
        baseline(args[0], history, notes)
    elif action == "lint":
        print("Validated", len(notes), "release descriptions")
    else:
        raise ValueError("unknown action")
