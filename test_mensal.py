import unittest
from datetime import date
from unittest.mock import patch

from mensal import BASE, FILES, pending, source


class Monthly(unittest.TestCase):
    def test_schedule(self):
        tags = {"2026-12"}
        self.assertIsNone(pending(date(2027, 1, 14), tags))
        self.assertEqual(pending(date(2027, 1, 15), tags), "2027-01")
        self.assertEqual(pending(date(2027, 2, 1), tags), "2027-01")
        tags.add("2027-01")
        self.assertIsNone(pending(date(2027, 2, 14), tags))
        self.assertEqual(pending(date(2027, 2, 15), tags), "2027-02")

    @patch("mensal.links")
    def test_source(self, links):
        days = {"2027-01-12/", "2027-01-13/", "2026-12-13/"}
        links.side_effect = [days, {x + ".zip" for x in FILES}]
        self.assertEqual(source("2027-01"), BASE + "/2027-01-13")
        links.side_effect = [days, {x + ".zip" for x in FILES[1:]}]
        self.assertIsNone(source("2027-01"))
