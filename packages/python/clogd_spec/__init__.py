"""The CLOGD conformance vectors, built from conformance/vectors/*.yaml by conformance/build.py, for implementations'
tests. Each vector file is a JSON array of vectors, as conformance/schema.json describes them.
"""

from importlib.resources import files

__all__ = ["VECTOR_FILES", "vectors", "schema", "grammar"]

#: The vector files, in name order.
VECTOR_FILES = ("core.json", "fields.json", "patterns.json", "spans.json")


def _read(path: str) -> str:
    return files(__name__).joinpath(path).read_text(encoding="utf-8")


def vectors() -> "dict[str, str]":
    """The vector files, in name order: file name to JSON text."""
    return {name: _read(f"conformance/vectors/{name}") for name in VECTOR_FILES}


def schema() -> str:
    """The JSON Schema of a vector file."""
    return _read("conformance/schema.json")


def grammar() -> str:
    """The grammar, ISO/IEC 14977 EBNF."""
    return _read("spec/grammar.ebnf")
