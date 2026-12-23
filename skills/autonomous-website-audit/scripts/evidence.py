"""Bind audit evidence to a run, a layer attempt and the final local source tree."""
import hashlib
import json
import os
import uuid
from pathlib import Path

from inventory import IGNORE_DIRS

# Exclude runtime data, logs and generated reports. Never read credentials or source bodies.
SOURCE_EXTENSIONS = set("""
.ts .mts .cts .tsx .js .mjs .cjs .jsx .mdx .vue .svelte .astro .html .htm
.css .scss .sass .less .styl .svg .json .yaml .yml .toml .graphql .gql .sql .prisma
.py .rb .erb .php .java .kt .cs .go .rs .scala .ex .exs .twig .hbs .ejs .jinja .jinja2
""".split())


def token():
    return uuid.uuid4().hex


def source_stamp(root, state_dir):
    """Use file metadata to detect source edits including uncommitted and untracked work."""
    root, state_dir = Path(root).resolve(), state_dir.resolve()
    if not root.is_dir():
        raise ValueError(f"source root no longer exists: {root}")
    digest = hashlib.sha256()

    def fail(exc):
        raise exc

    for folder, dirs, files in os.walk(root, onerror=fail):
        parent = Path(folder)
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and parent / d != state_dir)
        for name in sorted(files):
            file = parent / name
            if file.suffix.lower() not in SOURCE_EXTENSIONS and not name.startswith(".env"):
                continue
            stat = file.lstat()
            digest.update(os.fsencode(str(file.relative_to(root))))
            digest.update(f":{stat.st_size}:{stat.st_mtime_ns}:{stat.st_ctime_ns}\n".encode())
    return digest.hexdigest()


def contract_stamp(root, folder):
    digest = hashlib.sha256()
    for path in (root / "matrix.json", folder / "plan.json"):
        digest.update(json.dumps(json.loads(path.read_text()), sort_keys=True).encode())
    return digest.hexdigest()


def invalidate(page, layer):
    """Rotate only the affected evidence keys, preserving earlier baseline records."""
    layers = list(page["layers"])
    for step in layers[layers.index(layer):]:
        page["layers"][step] = "pending"
        page.setdefault("attempts", {})[step] = token()
    page.pop("verifiedSource", None)
    page.update(status="pending", finished=None, blocked_reason=None)
