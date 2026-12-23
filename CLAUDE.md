# Autonomous website audit

The Claude Code skill lives in `skills/autonomous-website-audit/`. Keep SKILL.md, phase references, README and script gates consistent. Keep plugin and marketplace versions in sync.

Run from the skill directory. Prepare browser dependencies with `bash scripts/setup.sh` from a clean tooling folder. Use `BOX=$(python3 scripts/local_only.py create)` then `python3 scripts/local_only.py run "$BOX" -- python3 -m unittest discover -s /opt/audit/scripts/tests`. Keep all live app, browser and HTTP testing inside this Linux Bubblewrap sandbox. Python targets 3.10+. Keep generated audit state and credentials out of Git. Test against disposable local fixtures only.
