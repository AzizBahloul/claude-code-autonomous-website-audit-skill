"""Cross-check the declared personas, capture reports and Playwright assertions."""
import json
import re
from pathlib import Path


def read_object(path):
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object in {path}")
    return data


def personas(root):
    config = read_object(root / "matrix.json")
    names = config["personas"]
    if not isinstance(names, list) or "anon" not in names or any(
        not isinstance(n, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", n) for n in names
    ) or len(set(names)) != len(names):
        raise ValueError("matrix.json needs unique persona labels including anon")
    if config["themes"] not in (["light"], ["light", "dark"]):
        raise ValueError("themes must be light or light and dark")
    return names, config["themes"]


def discovery(root):
    errors = []
    try:
        names = personas(root)[0]
        detected = read_object(root / "roles-detected.json")
        mapping = read_object(root / "matrix.json").get("candidates", {})
        for item in detected["roles"]:
            role = item["role"]
            match = mapping.get(role, role)
            if not (isinstance(match, str) and (
                (match in names and match != "anon") or
                (match.startswith("exclude:") and len(match[8:].strip()) >= 12)
            )):
                errors.append(f"unmapped role candidate {role}: map or explain in matrix.json candidates")
        for name in names:
            report = read_object(root / "discover" / f"{name}.json")
            if (report["label"] != name or report["signedIn"] is not (name != "anon")
                    or report["truncated"] is not False or report["sessionLost"]
                    or report["untracked"] != [] or not report["pages"]
                    or any(p.get("error") for p in report["pages"])):
                errors.append(f"{name}: incomplete discovery, retry discover --compare")
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        errors.append(f"discovery evidence: {exc}")
    return errors


def inspect_page(root: Path, page, slug, layer):
    errors = []
    if layer not in ("baseline", "functionality", "a11y", "verify"):
        return errors
    try:
        names, themes = personas(root)
        folder = root / "flows" / slug
        plan = read_object(folder / "plan.json")
        if set(plan) != set(names):
            return [f"{folder}/plan.json must cover exactly {names}"]
        if not any(case["access"] == "allow" for case in plan.values()):
            return ["no allowed persona for this page"]
        for name in names:
            case = plan[name]
            access = case["access"]
            if access not in ("allow", "deny"):
                raise ValueError(f"{name}: expected allow or deny")
            extra = case["checks"]
            if not isinstance(extra, list) or any(not isinstance(x, str) or not x.strip() for x in extra):
                raise ValueError(f"{name}: checks must be a list of names")
            required = {"identity", access, *extra}
            if layer == "verify":
                required.add("security")
                if access == "allow":
                    required.update(("design", "performance", "a11y", "i18n"))
            if access == "allow":
                required.update("component:" + c for c in page.get("components", []))
                stages = {"functionality": ["baseline"], "verify": ["baseline", "verify"]}.get(layer, [layer])
                for stage in stages:
                    widths = ["desktop", "phone"] if stage == "a11y" else ["desktop", "tablet", "phone"]
                    for width in widths:
                        for theme in themes:
                            stem = f"{name}__{width}__{theme}"
                            file = root / "shots" / stage / slug / (stem + ".json")
                            r = read_object(file)
                            if (r["path"] != page["url"] or r["label"] != name or r["viewport"] != width
                                    or r["theme"] != theme or r["signedIn"] is not (name != "anon")
                                    or r.get("navigationError") or r.get("waitForMissing")
                                    or r["summary"].get("redirectedToLogin")
                                    or r["status"] != case.get("status", 200)):
                                errors.append(f"invalid capture {file}")
                            if stage == "a11y":
                                if not isinstance(r.get("a11y"), list) or (width == "desktop" and not isinstance(r.get("keyboard"), dict)):
                                    errors.append(f"missing axe or keyboard evidence in {file}")
                                continue
                            if not file.with_suffix(".png").is_file():
                                errors.append(f"missing screenshot for {file}")
                            if stage == "baseline" and not any((root / "tiles/baseline" / slug).glob(stem + ".tile-*.png")):
                                errors.append(f"missing tiles for {stem}")
                            if not isinstance(r["controls"], list):
                                raise ValueError(f"missing controls in {file}")
                            required.update("control:" + c for c in r["controls"])
            if layer in ("functionality", "verify"):
                result = read_object(folder / f"{name}.{layer}.json")
                if (result["route"] != page["route"] or result["persona"] != name
                        or result["stage"] != layer or result["passed"] is not True):
                    errors.append(f"{name}: wrong or failed {layer} run")
                checks = result["assertions"]
                if not isinstance(checks, dict):
                    raise ValueError("assertions must be a mapping")
                missing = sorted(k for k in required if not isinstance(checks.get(k), str) or not checks[k].strip())
                if missing:
                    errors.append(f"{name}: {len(missing)} missing assertions, starting with {missing[:5]}")
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        errors.append(f"{slug} {layer} matrix evidence: {exc}")
    return errors
