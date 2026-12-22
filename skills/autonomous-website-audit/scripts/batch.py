"""Run discovery or one capture stage for all local personas, continuing past failures."""
import argparse
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from matrix import personas, read_object
from progress import STATE_DIR, find, slug

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["discover", "baseline", "a11y", "verify"])
    parser.add_argument("route", nargs="?")
    parser.add_argument("--base", required=True)
    parser.add_argument("--max-pages", type=int, default=150)
    parser.add_argument("--theme-storage-key")
    parser.add_argument("--wait-for")
    parser.add_argument("--deny")
    args = parser.parse_args()
    base = urlsplit(args.base)
    if (base.scheme not in ("http", "https") or base.hostname not in ("localhost", "127.0.0.1", "::1")
            or base.username is not None or "\\" in args.base):
        parser.error("use a loopback URL")
    names, themes = personas(STATE_DIR)
    progress = STATE_DIR / "progress.json"
    command = ["node", HERE / "crawl.mjs"]
    plan = {}
    if args.stage == "discover":
        command += ["discover", "--compare", progress, "--max-pages", str(args.max_pages),
                    "--out", STATE_DIR / "discover"]
        if args.deny:
            command += ["--deny", args.deny]
    else:
        if not args.route:
            parser.error("capture requires a tracked route")
        page = find(read_object(progress), args.route)
        url = page["url"]
        if not url or not url.startswith("/") or url.startswith("//") or "\\" in url or slug(url) in (".", ".."):
            parser.error("set a local page path first")
        dest = STATE_DIR / "shots" / args.stage
        plan = read_object(STATE_DIR / "flows" / slug(url) / "plan.json")
        if set(plan) != set(names) or any(case["access"] not in ("allow", "deny") for case in plan.values()):
            parser.error("plan needs allow or deny for every persona")
        command += ["capture", "--path", url, "--out", dest, "--themes", ",".join(themes)]
        if args.stage == "a11y":
            command += ["--keyboard", "--viewports", "desktop,phone"]
        if args.theme_storage_key:
            command += ["--theme-storage-key", args.theme_storage_key]
        if args.wait_for:
            command += ["--wait-for", args.wait_for]
    failed = []
    for name in names:
        if plan and plan[name]["access"] == "deny":
            continue  # covered by the access assertions in the flow, not a login screenshot
        auth = [] if name == "anon" else ["--storage", STATE_DIR / "auth" / (name + ".json")]
        if subprocess.run([*command, "--base", args.base, "--label", name, *auth]).returncode:
            failed.append(name)
    if args.stage in ("baseline", "verify"):
        subprocess.run([sys.executable, HERE / "tile.py", dest / slug(url),
                        "--out", STATE_DIR / "tiles" / args.stage / slug(url)], check=True)
    if failed:
        sys.exit("retry failed personas: " + ", ".join(failed))


if __name__ == "__main__":
    main()
