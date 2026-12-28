import unittest
from jofotara_devkit import ProductionClient, parse_submission
class ClientTests(unittest.TestCase):
    def test_explicit_live(self):
        with self.assertRaises(ValueError): ProductionClient("dummy","dummy")
    def test_redacted(self):
        self.assertNotIn("unique-secret",repr(ProductionClient("dummy","unique-secret",live=True)))
    def test_simulation_false(self):
        self.assertFalse(parse_submission(200,{"EINV_STATUS":"SUBMITTED","EINV_QR":"fake","simulated":True})["accepted"])
    def test_status(self):
        self.assertFalse(parse_submission(200,{"EINV_STATUS":"NOT_SUBMITTED","EINV_QR":"fake"})["accepted"])
        self.assertTrue(parse_submission(200,{"EINV_STATUS":"ALREADY_SUBMITTED","EINV_QR":"synthetic-test-only"})["accepted"])
