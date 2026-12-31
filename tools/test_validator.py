#!/usr/bin/env python3
"""Regression tests for the structural validator."""
import tempfile
import unittest
from pathlib import Path
from validate_usercss import validate

URL = "https://raw.githubusercontent.com/CtrlasAltas/example/main/example.user.css"
HEADER = """/* ==UserStyle==
@name Example
@namespace CtrlasAltas.Example
@version 1.0.0
@description Example
@author CtrlasAltas
@license GPL-3.0-only
@updateURL """ + URL + """
==/UserStyle== */
"""
BODY = '@-moz-document domain("example.com") { .test { color: red; content: "}"; } /* {} */ }\n'

class ValidatorTests(unittest.TestCase):
    def run_case(self, header=HEADER, body=BODY, stable=True, paste=None):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            f = root / "example.user.css"
            f.write_text(header + body, encoding="utf-8")
            if paste is not None:
                p = root / "plain.css"
                p.write_text(paste, encoding="utf-8")
            else:
                p = None
            return validate(f, "domain:example.com", URL, stable, p)

    def test_valid(self):
        self.assertEqual(self.run_case(), ("1.0.0", 1))

    def test_prerelease_candidate(self):
        self.assertEqual(self.run_case(HEADER.replace("1.0.0", "1.1.0-alpha.1"), stable=False)[0], "1.1.0-alpha.1")

    def test_prerelease_stable_fail(self):
        with self.assertRaises(ValueError):
            self.run_case(HEADER.replace("1.0.0", "1.1.0-alpha.1"))

    def test_scope_and_balance_failures(self):
        for body in [".test { color: red; }", BODY.replace("example.com", "other.com"), BODY.rstrip()[:-1], BODY + ".global {}",
                     BODY.replace('domain("example.com")', 'domain("example.com") domain("example.com")')]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.run_case(body=body)

    def test_metadata_failures(self):
        for header in [HEADER.replace("GPL-3.0-only", "MIT"), HEADER.replace(URL, "https://example.com/"), HEADER.replace("@name Example\n", "")]:
            with self.subTest(header=header), self.assertRaises(ValueError):
                self.run_case(header=header)

    def test_paste_parity(self):
        with self.assertRaises(ValueError):
            self.run_case(paste=".test { color: blue; }")

if __name__ == "__main__":
    unittest.main()
