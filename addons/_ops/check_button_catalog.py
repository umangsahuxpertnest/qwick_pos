#!/usr/bin/env python3
"""Diff the two halves of the POS button catalog.

The catalog is deliberately split: Python (models/pos_config.py) decides what
rows a register is seeded with, JavaScript (static/src/app/button_catalog.js)
decides which handler each id belongs to and what a tile falls back to when no
row exists. They share the ids, so they can drift, and a drifted id is a silent
failure -- the row exists in Settings, the tile exists on screen, and they never
find each other.

Run from the repo root:  python3 addons/_ops/check_button_catalog.py
Exit status is non-zero if anything is out of step.
"""
import ast
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bi_pos_theme")
PY_FILE = os.path.join(ROOT, "models", "pos_config.py")
JS_FILE = os.path.join(ROOT, "static", "src", "app", "button_catalog.js")


def python_catalog():
    tree = ast.parse(open(PY_FILE).read())
    out = {"catalog": [], "legacy": {}}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or not isinstance(node.targets[0], ast.Name):
            continue
        name = node.targets[0].id
        if name == "QP_BUTTON_CATALOG":
            out["catalog"] = [ast.literal_eval(e)[0] for e in node.value.elts]
        elif name == "QP_LEGACY_NAMES":
            out["legacy"] = ast.literal_eval(node.value)
    return out


def js_block(source, name):
    """The body of a top-level `export const <name> = { ... };` block."""
    start = source.index(f"export const {name} = {{")
    depth, i = 0, source.index("{", start)
    for j in range(i, len(source)):
        if source[j] == "{":
            depth += 1
        elif source[j] == "}":
            depth -= 1
            if depth == 0:
                return source[i : j + 1]
    raise ValueError(name)


KEY_RE = re.compile(r"""^\s*(?:"([^"]+)"|'([^']+)'|([A-Za-z_$][\w$]*))\s*:""", re.M)


def js_keys(block):
    """Keys of a flat JS object literal: bare, "quoted" or 'quoted'."""
    return {a or b or c for a, b, c in KEY_RE.findall(block)}


def js_values(block):
    return set(re.findall(r':\s*"([^"]+)"\s*,?\s*$', block, re.M))


def main():
    js = open(JS_FILE).read()
    py = python_catalog()

    js_catalog = js_keys(js_block(js, "QP_BUTTON_CATALOG"))
    js_legacy = js_block(js, "QP_LEGACY_NAMES")
    js_legacy_ids = js_values(js_legacy)
    js_signature_ids = js_values(js_block(js, "QP_BUTTON_SIGNATURES"))
    py_catalog = set(py["catalog"])

    problems = []

    for missing in sorted(py_catalog - js_catalog):
        problems.append(
            f"id {missing!r} is seeded by Python but has no entry in the JS catalog "
            f"-> its tile gets no icon, colour or fallback placement"
        )
    for missing in sorted(js_catalog - py_catalog):
        problems.append(
            f"id {missing!r} is in the JS catalog but never seeded by Python "
            f"-> it renders, but no row appears in UI Button Settings"
        )
    for orphan in sorted(js_catalog - js_signature_ids):
        # An id nothing maps a handler onto can still be reached if a template
        # declares data-qp-button-id explicitly, so this is a warning, not an
        # error, and the two the theme declares itself are expected.
        if orphan not in ("product-list", "qwik-item"):
            problems.append(
                f"id {orphan!r} has no handler signature in QP_BUTTON_SIGNATURES "
                f"and is not declared on any template -> nothing will match it"
            )
    for bad in sorted(js_legacy_ids - js_catalog):
        problems.append(f"legacy name maps to {bad!r}, which is not a catalog id")

    py_legacy_ids = set(py["legacy"].values())
    if py_legacy_ids - py_catalog:
        for bad in sorted(py_legacy_ids - py_catalog):
            problems.append(f"Python legacy name maps to {bad!r}, not a Python catalog id")

    only_py = set(py["legacy"]) - set(js_keys(js_legacy))
    only_js = set(js_keys(js_legacy)) - set(py["legacy"])
    for name in sorted(only_js):
        problems.append(f"legacy caption {name!r} is known to JS but not to Python")
    for name in sorted(only_py):
        problems.append(f"legacy caption {name!r} is known to Python but not to JS")

    print(f"python catalog: {len(py_catalog)} ids")
    print(f"js catalog:     {len(js_catalog)} ids")
    print(f"js signatures:  {len(js_signature_ids)} ids mapped from handlers")
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for p in problems:
            print("  -", p)
        return 1
    print("\nthe two halves agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
