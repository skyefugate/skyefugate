"""Seasonal windows and banner rendering."""

import unittest
from datetime import date, timedelta
from xml.etree import ElementTree as ET

import build
import seasonal


class SeasonalTests(unittest.TestCase):
    def test_fixed_windows(self):
        for year in (2026, 2027, 2028):
            for start, end, theme in (
                (date(year, 6, 20), date(year, 7, 7), "summer"),
                (date(year, 10, 17), date(year, 11, 3), "halloween"),
                (date(year, 12, 11), date(year + 1, 1, 3), "winter"),
            ):
                with self.subTest(start=start):
                    self.assertEqual(seasonal.pick_theme(start), theme)
                    self.assertEqual(seasonal.pick_theme(end), theme)
                    self.assertEqual(
                        seasonal.pick_theme(start - timedelta(days=1)), "default"
                    )
                    self.assertEqual(
                        seasonal.pick_theme(end + timedelta(days=1)), "default"
                    )

    def test_thanksgiving(self):
        for year, day in ((2026, 26), (2027, 25), (2028, 23)):
            center = date(year, 11, day)
            self.assertEqual(seasonal.thanksgiving(year), center)
            for offset in (-14, 0, 3):
                self.assertEqual(
                    seasonal.pick_theme(center + timedelta(days=offset)), "fall"
                )
            for offset in (-15, 4):
                self.assertEqual(
                    seasonal.pick_theme(center + timedelta(days=offset)), "default"
                )

    def test_rendering(self):
        day = date(2026, 12, 14)
        for theme in seasonal.THEMES:
            svg = build.banner(day, theme)
            root = ET.fromstring(svg)
            self.assertEqual(root.get("viewBox"), "0 0 760 200")
            self.assertIn("NETWORK", svg)
            if theme == "default":
                self.assertNotIn("seasonal-accents", svg)
            else:
                self.assertIn(f'data-season="{theme}"', svg)
                self.assertIn("prefers-reduced-motion: reduce", svg)
                self.assertIn(".season-drift, .season-glow { animation: none; }", svg)
        self.assertEqual(build.banner(day), build.banner(day, "winter"))
        self.assertEqual(build.banner(day, "typo"), build.banner(day, "default"))
