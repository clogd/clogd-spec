"""Runs against the installed package: pip install . && python -m unittest discover packages/python/tests"""

import json
import unittest
from importlib.resources import files
from pathlib import Path

import clogd_spec

ROOT = Path(__file__).resolve().parents[3]


class ClogdSpecTest(unittest.TestCase):
    def test_every_built_file_is_listed(self):
        """conformance/build.py writes one JSON file per YAML file."""
        built = sorted(p.name for p in (ROOT / "conformance" / "vectors").glob("*.json"))
        self.assertEqual(built, list(clogd_spec.VECTOR_FILES))

    def test_every_file_is_a_json_array(self):
        for name, text in clogd_spec.vectors().items():
            self.assertIsInstance(json.loads(text), list, name)
        self.assertIn("CLOGD conformance vectors", clogd_spec.schema())
        self.assertIn("Compact Log Directives", clogd_spec.grammar())

    def test_the_package_is_typed(self):
        """PEP 561: type checkers use the package's annotations."""
        self.assertTrue(files("clogd_spec").joinpath("py.typed").is_file())


if __name__ == "__main__":
    unittest.main()
