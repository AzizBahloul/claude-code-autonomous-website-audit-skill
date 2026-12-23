"""Run local discovery, capture or interaction tests across personas."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import evidence
from local_only import require_sandbox
from matrix import personas, read_object
from progress import STATE_DIR, find, slug

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["discover", "baseline", "a11y", "verify", "functionality", "replay"])
    parser.add_argument("route", nargs="?")
    parser.add_argument("--base", required=True)
    parser.add_argument("--flow", type=Path, help="reviewed local Playwright module")
    parser.add_argument("--max-pages", type=int, default=150)
    parser.add_argument("--theme-storage-key")
    parser.add_argument("--wait-for")
    parser.add_argument("--deny")
    args = parser.parse_args()
    base = urlsplit(args.base)
    if (base.scheme not in ("http", "https") or base.hostname not in ("localhost", "127.0.0.1", "::1")
            or base.username is not None or "\\" in args.base):
        parser.error("use a loopback URL")
    require_sandbox()
    flow = args.stage in ("functionality", "replay")
    if flow and (not args.flow or not args.flow.is_file() or args.flow.suffix != ".mjs"):
        parser.error("pass a reviewed --flow FILE.mjs")
    stage = "verify" if args.stage == "replay" else args.stage
    names, themes = personas(STATE_DIR)
    progress = STATE_DIR / "progress.json"
    state = read_object(progress)
    if not state.get("runId"):
        parser.error("legacy run, start a new full pass with progress.py init")
    metadata = {"runId": state["runId"]}
    if stage in ("discover", "verify"):
        metadata["source"] = evidence.source_stamp(state["sourceRoot"], STATE_DIR)
    command = ["node", HERE / "crawl.mjs"]
    plan = {}
    dest = STATE_DIR / "shots" / stage
    if stage == "discover":
        command += ["discover", "--compare", progress, "--max-pages", str(args.max_pages),
                    "--out", STATE_DIR / "discover"]
        if args.deny:
            command += ["--deny", args.deny]
    else:
        if not args.route:
            parser.error("capture requires a tracked route")
        page = find(state, args.route)
        url = page["url"]
        if not url or not url.startswith("/") or url.startswith("//") or "\\" in url or slug(url) in (".", ".."):
            parser.error("set a local page path first")
        folder = STATE_DIR / "flows" / slug(url)
        plan = read_object(folder / "plan.json")
        if set(plan) != set(names) or any(case["access"] not in ("allow", "deny") for case in plan.values()):
            parser.error("plan needs allow or deny for every persona")
        metadata.update(attempt=page["attempts"][stage], contract=evidence.contract_stamp(STATE_DIR, folder))
        if flow:
            command = ["node", HERE / "flow.mjs", args.flow]
            metadata.update(stage=stage, route=args.route, folder=str(folder), url=url, themes=themes,
                            base=args.base, themeKey=args.theme_storage_key, waitFor=args.wait_for)
        else:
            command += ["capture", "--path", url, "--out", dest, "--themes", ",".join(themes)]
            if stage == "a11y":
                command += ["--keyboard", "--viewports", "desktop,phone"]
            if args.theme_storage_key:
                command += ["--theme-storage-key", args.theme_storage_key]
            if args.wait_for:
                command += ["--wait-for", args.wait_for]
    failed = []
    for name in names:
        if plan and plan[name]["access"] == "deny" and not flow:
            continue
        storage = None if name == "anon" else str(STATE_DIR / "auth" / (name + ".json"))
        if flow:
            marker = folder / f"{name}.{stage}.pending"
            metadata.update(persona=name, access=plan[name]["access"], storage=storage)
            cmd = command
        else:
            marker = (STATE_DIR / "discover" if stage == "discover" else dest / slug(url)) / f"{name}.pending"
            cmd = [*command, "--base", args.base, "--label", name]
            if storage:
                cmd += ["--storage", storage]
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
        env = dict(os.environ, AUDIT_EVIDENCE=json.dumps(metadata))
        if subprocess.run(cmd, env=env).returncode:
            failed.append(name)
        else:
            marker.unlink(missing_ok=True)
    if not flow and stage in ("baseline", "verify") and any((dest / slug(url)).glob("*.png")):
        subprocess.run([sys.executable, HERE / "tile.py", dest / slug(url),
                        "--out", STATE_DIR / "tiles" / stage / slug(url)], check=True)
    if failed:
        sys.exit("retry failed personas: " + ", ".join(failed))


if __name__ == "__main__":
    main()
