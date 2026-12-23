"""Run the audited app and clients together in a disposable, disconnected Linux environment."""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

BOXES = Path.home() / ".local/state/website-audit/sandboxes"
MARKER = Path("/run/audit-parent-net")


def require_sandbox():
    if (not MARKER.is_file() or not re.fullmatch(r"net:\[\d+\]", MARKER.read_text())
            or MARKER.read_text() == os.readlink("/proc/self/ns/net")
            or {name for _, name in socket.if_nameindex()} != {"lo"}):
        sys.exit("Private loopback required. Run the disposable stack and clients together via local_only.py.")


def validate_url(url):
    parsed = urlsplit(url)
    if (parsed.scheme not in ("http", "https") or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.username is not None or "\\" in url):
        sys.exit("Target is not local. Only loopback HTTP and HTTPS are permitted.")
    require_sandbox()
    return parsed.hostname


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def local_open(request, timeout):
    validate_url(request if isinstance(request, str) else request.full_url)
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirects()).open(request, timeout=timeout)


def validate_box(root):
    if root.parent != BOXES.resolve() or not root.name.startswith("box-") or not root.is_dir():
        sys.exit("Use a directory from local_only.py create")

    def fail(error):
        raise error

    for directory, dirs, files in os.walk(root, onerror=fail):
        for name in dirs + files:
            item = Path(directory) / name
            if name in (".git", ".env") or name.startswith(".env."):
                sys.exit("Exclude Git metadata and environment files")
            if item.is_symlink():
                if not item.resolve().is_relative_to(root):
                    sys.exit("External link in disposable copy")
            elif not item.is_dir() and (not item.is_file() or item.stat().st_nlink != 1):
                sys.exit("Exclude sockets, hard links and special files")


def main(args):
    os.umask(0o077)
    if args == ["create"]:
        if any((p / ".git").exists() for p in [BOXES.resolve(), *BOXES.resolve().parents]):
            sys.exit("Workspaces must be outside Git")
        BOXES.mkdir(mode=0o700, parents=True, exist_ok=True)
        print(tempfile.mkdtemp(prefix="box-", dir=BOXES))
        return 0
    if len(args) < 4 or args[0] != "run" or args[2] != "--":
        sys.exit("local_only.py create | local_only.py run BOX -- COMMAND [ARGS...]")
    box = Path(args[1]).resolve()
    validate_box(box)
    bwrap = shutil.which("bwrap", path="/usr/bin:/bin")
    if not bwrap or sys.platform != "linux":
        sys.exit("Linux Bubblewrap required for live testing. Continue with static review only.")
    script_dir = Path(__file__).resolve().parent
    opts = [bwrap, "--unshare-all", "--unshare-net", "--die-with-parent", "--new-session", "--clearenv",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
            "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--dir", "/run", "--dir", "/home/audit", "--ro-bind", str(script_dir), "/opt/audit/scripts",
            "--bind", str(box), "/work", "--chdir", "/work"]
    for source, target in [(Path("/etc/fonts"), "/etc/fonts"),
                           (Path.home() / ".cache/ms-playwright", "/home/audit/.cache/ms-playwright")]:
        if source.is_dir() and not source.is_symlink():
            opts += ["--ro-bind", str(source), target]
    for key, val in dict(PATH="/usr/bin:/bin", HOME="/home/audit", NEXT_TELEMETRY_DISABLED="1",
                         CLAUDE_SKILL_DIR="/opt/audit", S="/opt/audit/scripts", PYTHONDONTWRITEBYTECODE="1").items():
        opts += ["--setenv", key, val]
    with tempfile.TemporaryFile() as marker:
        marker.write(os.readlink("/proc/self/ns/net").encode())
        marker.seek(0)
        opts += ["--ro-bind-data", str(marker.fileno()), str(MARKER), "--", *args[3:]]
        return subprocess.run(opts, pass_fds=(marker.fileno(),), stdin=subprocess.DEVNULL,
                              env={"PATH": "/usr/bin:/bin"}).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
