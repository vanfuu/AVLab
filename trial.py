"""AVLab V0.2-dev4. Offline, append-only checkpoints for research trials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from PIL import Image


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def source(root, folder, name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", name):
        raise ValueError("Invalid filename")
    path = root / folder / name
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f"Unexpected link {name}")
    return path


def read_plan(root):
    path = source(root, ".", "requests.json")
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("Duplicate JSON field")
        return obj
    requests = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(requests, dict) or not requests:
        raise ValueError("Empty trial")
    checked = {}
    for key, job in requests.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key) or not isinstance(job, dict):
            raise ValueError("Invalid job")
        names = job.get("images")
        hashes = job.get("sha")
        if not (isinstance(names, list) and isinstance(hashes, list)
                and len(names) == len(hashes) == 2 and isinstance(job.get("prompt"), str)
                and job["prompt"].strip()):
            raise ValueError(f"Incomplete L3 request {key}")
        for name, expected in zip(names, hashes):
            image = source(root, "input", name)
            if name not in checked:
                checked[name] = digest(image)
            if checked[name] != expected:
                raise ValueError(f"Changed input {key}/{name}")
        if hashes[0] == hashes[1]:
            raise ValueError(f"Identical inputs {key}")
    return requests, digest(path)


def read_image(path):
    with Image.open(path) as im:
        if im.format != "PNG" or getattr(im, "n_frames", 1) != 1:
            raise ValueError(f"Expected single PNG {path.name}")
        im.load()
        pixels = hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()
        return dict(sha256=digest(path), size=list(im.size), rgb=pixels)


def checkpoint(root, previous=None):
    requests, sha = read_plan(root)
    if previous is not None and (previous.get("schema") != 1 or previous.get("plan") != sha
                                 or set(previous["jobs"]) != set(requests)):
        raise ValueError("Changed plan or incompatible checkpoint")
    out = {"schema": 1, "plan": sha, "jobs": {}}
    seen = {}
    for key in requests:
        job = {}
        prior = previous["jobs"][key] if previous is not None else {}
        for folder in ("ai", "final"):
            path = source(root, folder, key + ".png")
            if path.exists():
                job[folder] = read_image(path)
            if folder in prior and prior[folder] != job.get(folder):
                raise ValueError(f"Missing or changed {folder}/{key}")
        if "final" in job:
            if "ai" not in job or job["ai"]["size"] != job["final"]["size"]:
                raise ValueError(f"Unpaired output {key}")
            state = "review_required"
        elif "ai" in job:
            state = "post_required"
        elif source(root, "logs", key + ".fail").exists():
            state = "inspect_failure"
        elif source(root, "logs", key + ".utc").exists():
            state = "check_dispatch"
        else:
            state = "no_receipt"
        if "ai" in job:
            identity = (*job["ai"]["size"], job["ai"]["rgb"])
            if identity in seen:
                raise ValueError(f"Duplicate RGB in {key} and {seen[identity]}")
            seen[identity] = key
        job["state"] = state
        out["jobs"][key] = job
    return out


def save(data, path):
    # Only publish a complete new snapshot, never replace an older receipt.
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
        temp = Path(f.name)
        try:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    old = json.loads(args.previous.read_text(encoding="utf-8")) if args.previous else None
    data = checkpoint(args.root, old)
    if args.save:
        save(data, args.save)
    for name, item in data["jobs"].items():
        print(name, item["state"])


if __name__ == "__main__":
    main()
