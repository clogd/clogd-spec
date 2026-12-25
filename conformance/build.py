#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["pyyaml>=6", "jsonschema>=4.18"]
# ///
"""Writes conformance/vectors/*.json from conformance/vectors/*.yaml after a lint and a schema check.

    uv run conformance/build.py            write the JSON files
    uv run conformance/build.py --check    fail when a JSON file is missing or differs (CI)

Without uv: pip install --requirements-from-script conformance/build.py (pip 26 and later) or
pip install pyyaml jsonschema, then python3 conformance/build.py [--check].
"""
import json
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).parents[1]
SCHEMA = json.loads((ROOT / "conformance" / "schema.json").read_text())


def lint(node, path):
    """YAML 1.1 reads bare off/on/yes/no as booleans: only `expect` and record fields may hold one."""
    errors = []
    if isinstance(node, dict):
        for key, value in node.items():
            errors += lint(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            errors += lint(value, f"{path}[{i}]")
    elif isinstance(node, bool) and not (path.endswith(".expect") or ".fields." in path):
        errors.append(f"{path}: {node!r} is a boolean; quote it")
    return errors


def build(source):
    vectors = yaml.safe_load(source.read_text(encoding="utf-8")) or []
    errors = lint(vectors, source.name)
    for e in jsonschema.Draft202012Validator(SCHEMA).iter_errors(vectors):
        errors.append(f"{source.name}: /{'/'.join(map(str, e.absolute_path))}: {e.message}")
    names = [v.get("name") for v in vectors if isinstance(v, dict)]
    errors += [f"{source.name}: duplicate name {n!r}" for n in sorted({n for n in names if names.count(n) > 1})]
    return json.dumps(vectors, ensure_ascii=False, indent=2) + "\n", errors


def main():
    check = "--check" in sys.argv[1:]
    failed = False
    for source in sorted((ROOT / "conformance" / "vectors").glob("*.yaml")):
        text, errors = build(source)
        target = source.with_suffix(".json")
        for error in errors:
            print(error, file=sys.stderr)
        failed |= bool(errors)
        if check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                print(f"{target.name} is out of date: run conformance/build.py", file=sys.stderr)
                failed = True
        elif not errors:
            target.write_text(text, encoding="utf-8")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
