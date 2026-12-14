"""Offline tests for privacy, pagination and generated SVGs."""

import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import cards
import check_public
import public_data


class ProfileTests(unittest.TestCase):
    def test_public_only(self):
        self.assertTrue(public_data.public({"visibility": "PUBLIC"}))
        for visibility in ("PRIVATE", "INTERNAL", None):
            self.assertFalse(public_data.public({"visibility": visibility}))

    def test_pagination(self):
        pages = {
            None: {"nodes": [1], "pageInfo": {"hasNextPage": True, "endCursor": "a"}},
            "a": {"nodes": [2], "pageInfo": {"hasNextPage": False}},
        }
        self.assertEqual(list(public_data.pages(pages.__getitem__)), [1, 2])

    def test_discovery_failure(self):
        with patch.object(check_public.subprocess, "run", side_effect=OSError):
            with self.assertRaises(RuntimeError):
                check_public.private_repo_names()

    def test_mobile_svg(self):
        for theme in ("dark", "light"):
            root = ET.fromstring(cards.narrow(theme))
            self.assertEqual(root.get("width"), "480")
        self.assertIn(
            "terminal-narrow-dark.svg", cards.responsive_picture("talks", "x")
        )
