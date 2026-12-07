"""
Generate docs/api.md (the API reference) from the docstrings of the mk_vtk modules.

Only the standard library (``inspect``) is used: no Sphinx, no build step.
Every public name listed in a module's ``__all__`` is documented: functions with
their signature, classes with their constructor, methods and properties.

Run:
    uv run python scripts/make_api_docs.py          # write docs/api.md
    uv run python scripts/make_api_docs.py --check  # exit 1 if docs/api.md is out of date

Created: 2026.12.07
Updated: 2026.12.07
"""

import argparse
import importlib
import inspect
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "api.md"

# Modules in reading order: data in and out, building geometry, showing it, analysis.
MODULES = [
    "image", "io_numpy", "mesh_io", "polydata", "sources", "synthetic",
    "render", "viewers", "skeleton", "labeling", "curves",
]

# Lines of module docstrings that are not documentation (authors, dates).
_META = re.compile(r"^\s*(\(C\)|Created:|Updated:|Based on:)")


def _clean(doc):
    """Docstring as Markdown: ``code`` -> `code`, metadata lines removed."""
    if not doc:
        return "*(no docstring)*"
    lines = [ln for ln in inspect.cleandoc(doc).splitlines() if not _META.match(ln)]
    text = "\n".join(lines).strip()
    return re.sub(r"``([^`]+)``", r"`\1`", text)


def _signature(obj):
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return "(...)"


def _class_members(cls):
    """Public methods and properties defined in the class itself, in source order."""
    for name, member in cls.__dict__.items():
        if name.startswith("_"):
            continue
        if isinstance(member, property):
            yield name, "property", member.fget.__doc__
        elif inspect.isfunction(member):
            yield name + _signature(member).replace("(self, ", "(").replace("(self)", "()"), \
                "method", member.__doc__


def module_markdown(name):
    mod = importlib.import_module(f"mk_vtk.{name}")
    out = [f"## `mk_vtk.{name}`", "", _clean(mod.__doc__), ""]
    for public in mod.__all__:
        obj = getattr(mod, public)
        if inspect.isclass(obj):
            init = _signature(obj.__init__).replace("(self, ", "(").replace("(self)", "()")
            out += [f"### class `{name}.{public}{init}`", "", _clean(obj.__doc__), ""]
            for member, kind, doc in _class_members(obj):
                label = f"`{member}` *(property)*" if kind == "property" else f"`{member}`"
                out += [f"- {label}: " + _clean(doc).replace("\n", "\n  "), ""]
        else:
            out += [f"### `{name}.{public}{_signature(obj)}`", "", _clean(obj.__doc__), ""]
    return out


def build():
    lines = [
        "# mk_vtk API reference",
        "",
        "Generated from the docstrings by `scripts/make_api_docs.py`; do not edit by hand.",
        "The same text is available in a terminal: `uv run python -m pydoc mk_vtk.image`.",
        "",
        "Arrays use (x, y, z) axis order. Modules:",
        "",
    ]
    lines += [f"- [`mk_vtk.{m}`](#mk_vtk{m})" for m in MODULES]
    lines.append("")
    for m in MODULES:
        lines += module_markdown(m)
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--check", action="store_true",
                        help="do not write; exit 1 if docs/api.md differs from the docstrings")
    args = parser.parse_args()
    text = build()
    if args.check:
        current = OUTPUT.read_text() if OUTPUT.exists() else ""
        if current != text:
            sys.exit(f"{OUTPUT.relative_to(ROOT)} is out of date: run scripts/make_api_docs.py")
        print(f"{OUTPUT.relative_to(ROOT)} is up to date")
        return
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(text)
    print("saved", OUTPUT)


if __name__ == "__main__":
    main()
