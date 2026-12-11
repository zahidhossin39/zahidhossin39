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
    "divider-pulse",
    "telemetry",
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
            svg = generate_assets.render_telemetry("dark", stats)
            root = ET.fromstring(svg)
            # Check peak pill rect stays strictly within [34, 866] AND never overlaps peak dot/beacon
            pills = [
                el for el in root.iter()
                if el.tag.endswith("rect") and el.attrib.get("rx") == "10"
            ]
            self.assertEqual(len(pills), 1)
            px = float(pills[0].attrib["x"])
            py = float(pills[0].attrib["y"])
            pw = float(pills[0].attrib["width"])
            ph = float(pills[0].attrib["height"])
            self.assertGreaterEqual(px, 34.0)
            self.assertLessEqual(px + pw, 866.0)
            # Peak dot & beacon circle must sit strictly below the pill bottom edge
            peak_dots = [
                el for el in root.iter()
                if el.tag.endswith("circle") and el.attrib.get("r") == "3.8"
            ]
            self.assertEqual(len(peak_dots), 1)
            dot_cy = float(peak_dots[0].attrib["cy"])
            self.assertGreaterEqual(dot_cy - 9.0, py + ph + 4.0)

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

    def test_smil_reduced_motion_hides_animate_motion_elements(self) -> None:
        for p in sorted(self.assets_dir.glob("*.svg")):
            raw = p.read_text(encoding="utf-8")
            if "<animateMotion" in raw:
                self.assertIn(".smil-motion { display: none !important; }", raw, f"{p.name} fails to hide SMIL motion")
                self.assertIn('class="smil-motion"', raw, f"{p.name} missing smil-motion wrapper")
                self.assertIn('class="rm-static"', raw, f"{p.name} missing static reduced-motion fallback")

    def test_live_telemetry_peak_pill_clear_of_peak_dot_and_kpis(self) -> None:
        for theme in ("dark", "light"):
            svg = generate_assets.render_telemetry(theme, self.stats)
            root = ET.fromstring(svg)
            pills = [el for el in root.iter() if el.tag.endswith("rect") and el.attrib.get("rx") == "10"]
            dots = [el for el in root.iter() if el.tag.endswith("circle") and el.attrib.get("r") == "3.8"]
            self.assertEqual(len(pills), 1)
            self.assertEqual(len(dots), 1)
            py = float(pills[0].attrib["y"])
            ph = float(pills[0].attrib["height"])
            dot_cy = float(dots[0].attrib["cy"])
            self.assertGreaterEqual(py, 54.0, "Peak pill collides with top KPI row")
            self.assertGreaterEqual(dot_cy - 9.0, py + ph + 4.0, "Peak pill overlaps peak beacon/dot")

    def test_skyshot_toast_clear_of_redacted_bars_and_equals_aligned(self) -> None:
        svg = generate_assets.render_skyshot("dark", self.stats)
        root = ET.fromstring(svg)
        redact_rects = [
            el for el in root.iter()
            if el.tag.endswith("rect") and el.attrib.get("fill") == "#020508"
        ]
        toast_rects = [
            el for el in root.iter()
            if el.tag.endswith("rect") and el.attrib.get("fill") == "#0F232F"
        ]
        self.assertEqual(len(redact_rects), 2)
        self.assertEqual(len(toast_rects), 1)
        r2_bottom = float(redact_rects[1].attrib["y"]) + float(redact_rects[1].attrib["height"])
        toast_top = float(toast_rects[0].attrib["y"])
        self.assertGreaterEqual(toast_top - r2_bottom, 6.0, "Sky Shot toast overlaps GH_TOKEN REDACTED bar")
        eq_xs = {el.attrib.get("x") for el in root.iter() if el.tag.endswith("text") and (el.text or "").strip() == "="}
        self.assertEqual(eq_xs, {"518"}, "Sky Shot '=' operators must share a single aligned column")

    def test_silent_voice_caret_tracks_ahead_of_clip_reveal(self) -> None:
        svg = generate_assets.render_silent_voice("dark", self.stats)
        self.assertIn('textLength="254"', svg)
        self.assertIn('width="256"', svg)
        self.assertIn('translateX(256px)', svg)
        self.assertNotIn("scaleX(0.02)", svg)

    def test_edge_case_single_week_river_and_percent_rounding(self) -> None:
        single_week_stats = {
            "login": "zahidhossin39",
            "contributions": {
                "total": 12,
                "active_days": 3,
                "peak_day": {"date": "2026-12-01", "count": 6},
                "weeks": [{"week_start": "2026-11-29", "total": 12, "max_day": 6}],
            },
            "summary": {"pinned_apps": 6, "pinned_releases": 2},
            "repos": {},
            "languages": [
                {"name": "Rust", "bytes": 100, "color": "#dea584"},
                {"name": "TypeScript", "bytes": 100, "color": "#3178c6"},
                {"name": "Python", "bytes": 100, "color": "#3572A5"},
            ],
        }
        svg = generate_assets.render_telemetry("dark", single_week_stats)
        root = ET.fromstring(svg)
        self.assertIsNotNone(root)
        self.assertEqual(sum(generate_assets.largest_remainder_percents([100, 100, 100])), 100)
        self.assertEqual(sum(generate_assets.largest_remainder_percents([1857976, 1351735, 620895, 604142])), 100)

    def test_fetch_stats_rejects_null_user_payload(self) -> None:
        with self.assertRaises(RuntimeError):
            fetch_stats.validate_graphql_payload({"data": {"user": None}}, "zahidhossin39")
        with self.assertRaises(RuntimeError):
            fetch_stats.validate_graphql_payload({"errors": [{"message": "API rate limit"}]}, "zahidhossin39")

    def test_seamless_path_length_and_dynamic_bright_rainbow_meta(self) -> None:
        ft = generate_assets.render_footer("dark", self.glyphs)
        self.assertIn('pathLength="600"', ft)
        self.assertIn('pathLength="1000"', ft)
        custom = json.loads(json.dumps(self.stats))
        custom["repos"]["bright-rainbow"] = {"name": "bright-rainbow", "stars": 12, "releases": 2, "latest_release": "v1.1.0"}
        cards = generate_assets.render_studio_cards("dark", custom)
        self.assertIn("v1.1.0 · 2 releases · 12 ★", cards["card-bright-rainbow"])

    def test_hero_dynamic_pills_fit_large_numbers(self) -> None:
        big = json.loads(json.dumps(self.stats))
        big["contributions"]["total"] = 12345
        big["summary"]["pinned_releases"] = 128
        svg = generate_assets.render_hero("dark", big, self.glyphs)
        root = ET.fromstring(svg)
        pills = [el for el in root.iter() if el.tag.endswith("rect") and el.attrib.get("rx") == "15"]
        self.assertEqual(len(pills), 3)
        # Ensure pills never collide with each other or the right-side signature (x=658)
        prev_end = -1.0
        for p in pills:
            x = float(p.attrib["x"])
            w = float(p.attrib["width"])
            self.assertGreater(x, prev_end)
            prev_end = x + w
        self.assertLess(42.0 + prev_end, 640.0)

    def test_original_app_logos_present_and_no_river_motif(self) -> None:
        sky = (self.assets_dir / "card-skyshot-dark.svg").read_text(encoding="utf-8")
        self.assertEqual(sky.count('fill="#FDFCF9"'), 5, "Sky Shot must render all 5 original star petals")
        self.assertIn("skOrigBg", sky)

        mus = (self.assets_dir / "card-musely-dark.svg").read_text(encoding="utf-8")
        self.assertIn("#f4ff90", mus.lower(), "Musely must render its original lime mark")
        self.assertIn("muOrigBg", mus)

        ca = (self.assets_dir / "card-computer-auto-dark.svg").read_text(encoding="utf-8")
        self.assertIn("caOrigBody", ca, "Computer-Auto must render its original mascot logo")

        br = (self.assets_dir / "card-bright-rainbow-dark.svg").read_text(encoding="utf-8")
        self.assertIn('d="M12 44a20 20 0 0 1 40 0"', br, "Bright Rainbow must use verbatim logo.svg")

        cd = (self.assets_dir / "card-cadence-dark.svg").read_text(encoding="utf-8")
        self.assertIn("cdOrigTile", cd, "Cadence must use verbatim breather-tile.svg")

        self.assertNotIn("river", self.readme.lower())
        for name in ("hero-dark.svg", "telemetry-dark.svg", "stack-dark.svg", "footer-dark.svg"):
            raw = (self.assets_dir / name).read_text(encoding="utf-8")
            self.assertNotIn("Contribution River", raw)


if __name__ == "__main__":
    unittest.main()
