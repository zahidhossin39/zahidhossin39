#!/usr/bin/env python3
"""Automated verification suite for GitHub profile stats normalization & SVG generation."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import fetch_stats  # noqa: E402
import generate_assets  # noqa: E402

EXPECTED_BASENAMES = [
    "hero",
    "dock-website",
    "dock-youtube",
    "dock-linkedin",
    "dock-email",
    "divider-flagship",
    "card-silent-voice",
    "card-skyshot",
    "divider-studio",
    "card-musely",
    "card-computer-auto",
    "card-bright-rainbow",
    "card-cadence",
    "divider-river",
    "river",
    "divider-stack",
    "stack",
    "footer",
]

FORBIDDEN_CSP_PATTERNS = [
    r"<foreignObject\b",
    r"@font-face",
    r"data:image/",
    r"data:font/",
    r"<image\b",
    r"<script\b",
    r"url\(\s*['\"]?https?://",
]

BANNED_VOICE_WORDS = [
    r"\bworkflow\b",
    r"\bworkflows\b",
    r"\bpipeline\b",
    r"\bpipelines\b",
    r"\bleverage\b",
    r"\bsynergy\b",
    r"\bcutting-edge\b",
]


class TestProfileAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stats = json.loads((SCRIPTS_DIR / "stats.json").read_text(encoding="utf-8"))
        cls.glyphs = json.loads((SCRIPTS_DIR / "glyphs.json").read_text(encoding="utf-8"))
        cls.assets_dir = REPO_ROOT / "assets"
        cls.readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    def test_all_expected_dark_and_light_svgs_exist_and_parse(self) -> None:
        for base in EXPECTED_BASENAMES:
            for theme in ("dark", "light"):
                p = self.assets_dir / f"{base}-{theme}.svg"
                self.assertTrue(p.exists(), f"Missing SVG: {p}")
                raw = p.read_text(encoding="utf-8")
                root = ET.fromstring(raw)
                self.assertTrue(root.tag.endswith("svg"), f"{p.name} root tag is not <svg>")
                for attr in ("viewBox", "width", "height", "role", "aria-label"):
                    val = root.attrib.get(attr, "").strip()
                    self.assertTrue(val, f"{p.name} missing required attribute: {attr}")
                vb = root.attrib["viewBox"].split()
                self.assertEqual(len(vb), 4, f"{p.name} invalid viewBox: {vb}")
                self.assertEqual(root.attrib["width"], vb[2], f"{p.name} width != viewBox width")
                self.assertEqual(root.attrib["height"], vb[3], f"{p.name} height != viewBox height")

    def test_no_double_escaped_entities(self) -> None:
        for p in sorted(self.assets_dir.glob("*.svg")):
            raw = p.read_text(encoding="utf-8")
            self.assertNotIn("&amp;amp;", raw, f"Double-escaped entity in {p.name}")
            self.assertNotIn("&amp;lt;", raw, f"Double-escaped entity in {p.name}")
            self.assertNotIn("&amp;gt;", raw, f"Double-escaped entity in {p.name}")

    def test_github_csp_safety_across_all_svgs(self) -> None:
        svgs = sorted(self.assets_dir.glob("*.svg"))
        self.assertGreaterEqual(len(svgs), 36)
        for p in svgs:
            raw = p.read_text(encoding="utf-8")
            for pat in FORBIDDEN_CSP_PATTERNS:
                self.assertIsNone(
                    re.search(pat, raw, flags=re.IGNORECASE),
                    f"CSP violation ({pat}) found in {p.name}",
                )

    def test_reduced_motion_present_in_all_animated_svgs(self) -> None:
        for p in sorted(self.assets_dir.glob("*.svg")):
            raw = p.read_text(encoding="utf-8")
            is_animated = ("@keyframes" in raw) or ("<animateMotion" in raw) or ("<animate " in raw)
            if is_animated:
                self.assertIn(
                    "prefers-reduced-motion: reduce",
                    raw,
                    f"Animated SVG {p.name} missing prefers-reduced-motion rule",
                )

    def test_brand_voice_guardrails(self) -> None:
        # Check README and all visible text nodes inside SVGs
        for pat in BANNED_VOICE_WORDS:
            self.assertIsNone(
                re.search(pat, self.readme, flags=re.IGNORECASE),
                f"Banned voice word ({pat}) found in README.md",
            )
        for p in sorted(self.assets_dir.glob("*.svg")):
            root = ET.fromstring(p.read_text(encoding="utf-8"))
            visible_text = " ".join(
                (el.text or "") for el in root.iter() if el.tag.endswith("text") or el.tag.endswith("tspan")
            )
            aria = root.attrib.get("aria-label", "")
            combined = f"{visible_text} {aria}"
            for pat in BANNED_VOICE_WORDS:
                self.assertIsNone(
                    re.search(pat, combined, flags=re.IGNORECASE),
                    f"Banned voice word ({pat}) found in {p.name}",
                )
            self.assertNotIn("!", combined, f"Exclamation mark found in copy of {p.name}")

    def test_readme_references_and_verified_links(self) -> None:
        refs = re.findall(r"\./assets/([a-z0-9\-]+\.svg)", self.readme)
        self.assertGreaterEqual(len(refs), 36)
        for fname in refs:
            self.assertTrue((self.assets_dir / fname).exists(), f"README references missing file: {fname}")

        required_urls = [
            "https://zaidhossain.com",
            "https://zaidhossain.com/silent-voice/",
            "https://github.com/zahidhossin39/Silent-Voice",
            "https://zaidhossain.com/skyshot/",
            "https://github.com/zahidhossin39/SkyShot",
            "https://github.com/zahidhossin39/musely",
            "https://github.com/zahidhossin39/Computer-Auto",
            "https://github.com/zahidhossin39/bright-rainbow",
            "https://github.com/zahidhossin39/cadence",
            "https://www.youtube.com/@Zaid_Hossain",
            "https://www.linkedin.com/in/zaid-hossain",
            "mailto:hello.zaidhossain@gmail.com",
        ]
        for url in required_urls:
            self.assertIn(url, self.readme, f"README missing required link: {url}")

        # Verify dark & light <source> parity
        dark_sources = len(re.findall(r'prefers-color-scheme:\s*dark', self.readme))
        light_sources = len(re.findall(r'prefers-color-scheme:\s*light', self.readme))
        self.assertEqual(dark_sources, light_sources)
        self.assertEqual(dark_sources, len(EXPECTED_BASENAMES))

    def test_edge_case_empty_and_zero_stats(self) -> None:
        empty_raw = {"data": {"user": {}}}
        norm = fetch_stats.normalize_stats(empty_raw, login="testuser")
        self.assertEqual(norm["contributions"]["total"], 0)
        self.assertEqual(norm["contributions"]["active_days"], 0)
        self.assertEqual(norm["languages"], [])
        with tempfile.TemporaryDirectory() as tmp:
            files = generate_assets.generate_all(norm, self.glyphs, Path(tmp))
            self.assertEqual(len(files), len(EXPECTED_BASENAMES) * 2)
            for f in files:
                ET.fromstring(f.read_text(encoding="utf-8"))

    def test_edge_case_peak_clamping_left_and_right(self) -> None:
        for peak_week_idx in (0, 51):
            weeks = [
                {
                    "week_start": f"2026-{(i // 4) + 1:02d}-{(i % 4) * 7 + 1:02d}",
                    "total": 90 if i == peak_week_idx else 5,
                    "max_day": 40 if i == peak_week_idx else 2,
                }
                for i in range(52)
            ]
            # Clamp month to valid 1..12
            for i, w in enumerate(weeks):
                m = min(12, (i // 4) + 1)
                d = min(28, (i % 4) * 7 + 1)
                w["week_start"] = f"2026-{m:02d}-{d:02d}"
            stats = {
                "login": "zahidhossin39",
                "contributions": {
                    "total": 345,
                    "active_days": 52,
                    "peak_day": {"date": weeks[peak_week_idx]["week_start"], "count": 40},
                    "weeks": weeks,
                },
                "summary": {"pinned_apps": 6, "pinned_releases": 0},
                "repos": {"Silent-Voice": {"name": "Silent-Voice", "stars": 0, "releases": 0, "latest_release": None}},
                "languages": [],
            }
            svg = generate_assets.render_river("dark", stats)
            root = ET.fromstring(svg)
            # Check peak pill rect stays strictly within [34, 866]
            pills = [
                el for el in root.iter()
                if el.tag.endswith("rect") and el.attrib.get("rx") == "10.5"
            ]
            self.assertEqual(len(pills), 1)
            px = float(pills[0].attrib["x"])
            pw = float(pills[0].attrib["width"])
            self.assertGreaterEqual(px, 34.0)
            self.assertLessEqual(px + pw, 866.0)

    def test_edge_case_xml_escaping_in_repo_tags(self) -> None:
        weird_stats = json.loads(json.dumps(self.stats))
        weird_stats["repos"]["Silent-Voice"]["latest_release"] = "v1.0<beta>&1"
        svg = generate_assets.render_silent_voice("dark", weird_stats)
        root = ET.fromstring(svg)
        self.assertIsNotNone(root)

    def test_deterministic_stats_no_volatile_timestamp(self) -> None:
        raw = {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"totalContributions": 5, "weeks": []}}}}}
        a = json.dumps(fetch_stats.normalize_stats(raw), sort_keys=True)
        b = json.dumps(fetch_stats.normalize_stats(raw), sort_keys=True)
        self.assertEqual(a, b)
        self.assertNotIn("generated_at", a)


if __name__ == "__main__":
    unittest.main()
