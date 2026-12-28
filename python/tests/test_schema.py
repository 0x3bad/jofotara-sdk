"""Tests use synthetic XSD only; not an official UBL schema."""
import importlib.util
import tempfile
from pathlib import Path
import unittest
from jofotara_devkit.schema import validate_xsd

@unittest.skipUnless(importlib.util.find_spec("lxml"),"optional lxml not installed")
class SchemaTests(unittest.TestCase):
    def test_valid_and_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"synthetic.xsd"
            p.write_text('<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:element name="demo" type="xs:integer"/></xs:schema>')
            self.assertTrue(validate_xsd("<demo>42</demo>",p)["valid"])
            self.assertFalse(validate_xsd("<demo>wrong</demo>",p)["valid"])
            self.assertFalse(validate_xsd("<demo>42</demo>",p)["official"])
    def test_unsafe_xml_rejected(self):
        with self.assertRaises(ValueError):
            validate_xsd('<!DOCTYPE demo [<!ENTITY x SYSTEM "file:///etc/passwd">]><demo>&x;</demo>',"unused.xsd")
