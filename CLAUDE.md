# Autonomous website audit

The Claude Code skill lives in `skills/autonomous-website-audit/`. Keep SKILL.md, phase references, README and script gates consistent. Keep plugin and marketplace versions in sync.

Run from the skill directory. Use `bash scripts/setup.sh` for browser dependencies and `python3 -m unittest discover -s scripts/tests` for the local fixture suite. Python targets 3.10+. Keep generated audit state and credentials out of Git. Test against disposable local fixtures only.
