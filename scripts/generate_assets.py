#!/usr/bin/env python3
"""Generate all dual-theme pure-vector animated SVGs for github.com/zahidhossin39.

Constraints enforced by design:
  - Python 3 stdlib only (no pip dependencies required in GitHub Actions)
  - 100% pure native SVG vector geometry (zero <foreignObject>, zero @font-face,
    zero data-URI or external <image>, fully compliant with GitHub raw/camo CSP)
  - Explicit viewBox, width, height on every SVG
  - @media (prefers-reduced-motion: reduce) in every animated SVG
  - Dual -dark.svg and -light.svg variants with crisp card borders
"""

from __future__ import annotations

import argparse
import html
import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

# Exact tapered brush stroke from Zaid's YouTube & LinkedIn banners (final.html L88)
BRUSH_STROKE_D = "M2 15 C 110 3, 270 5, 398 9 C 280 9.5, 130 9, 2 15 Z"

# Exact geometric Z monogram from zahidhossin39/The-Zaid/public/favicon.svg
Z_MONOGRAM_D = "M4 3H13V5L6.5 11H13V13H3V11L9.5 5H4Z"

# Exact diagonal leaf geometry from zahidhossin39/cadence (App.tsx)
CADENCE_LEAF_D = "M512 788 C 316 690 320 378 512 236 C 708 372 704 712 512 788 Z"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg0": "#0B0D14",
        "bg1": "#111522",
        "bg2": "#070910",
        "surface": "#131724",
        "surface2": "#181D2D",
        "border": "#26262B",
        "border_soft": "#232839",
        "specular": "rgba(255,255,255,0.08)",
        "ink": "#F4F1EA",
        "ink_soft": "#DCD9D0",
        "muted": "#9AA1B4",
        "faint": "#6F778B",
        "gold": "#F0C451",
        "gold_soft": "#F7DB82",
        "gold_bg": "rgba(240,196,81,0.11)",
        "gold_bd": "rgba(240,196,81,0.38)",
        "cyan": "#67E8F9",
        "cyan_deep": "#0891B2",
        "cyan_bg": "rgba(103,232,249,0.11)",
        "cyan_bd": "rgba(103,232,249,0.34)",
        "ember": "#F97316",
        "ember_soft": "#FDBA74",
        "ember_bg": "rgba(249,115,22,0.13)",
        "ember_bd": "rgba(249,115,22,0.38)",
        "violet": "#8B7CF6",
        "violet_soft": "#C8BFFF",
        "violet_bg": "rgba(139,124,246,0.13)",
        "sage": "#7DD6C0",
        "sage_bg": "rgba(125,214,192,0.12)",
        "rose": "#FB7185",
        "rose_bg": "rgba(251,113,133,0.12)",
        "chip_bg": "#151927",
        "chip_bd": "#2A3044",
        "chip_txt": "#CBD2E2",
        "divider_line": "#252B3D",
        "sky0": "#070912",
        "sky1": "#0E1322",
        "mtn_far": "#151C2E",
        "mtn_mid": "#0E1320",
        "mtn_near": "#080B13",
        "tree": "#05070C",
        "moon_core": "#FAF6EB",
        "moon_glow": "#F0C451",
        "swirl": "rgba(244,241,234,0.15)",
        "swirl_gold": "rgba(240,196,81,0.24)",
        "sig_gold": "#F0C451",
        "river_ch": "#172236",
        "river_grid": "rgba(255,255,255,0.05)",
        "stage_bg": "#0A0D15",
        "stage_bd": "#272E42",
        "z_bg": "#F4F1EA",
        "z_fg": "#0B0D14",
        "cta_bg": "rgba(240,196,81,0.10)",
        "cta_txt": "#F7DB82",
    },
    "light": {
        "bg0": "#FAF8F4",
        "bg1": "#F3F0E8",
        "bg2": "#EAE5DA",
        "surface": "#FFFFFF",
        "surface2": "#F6F3EC",
        "border": "#E2DFD7",
        "border_soft": "#DBD7CC",
        "specular": "rgba(255,255,255,0.9)",
        "ink": "#151722",
        "ink_soft": "#2A2E3E",
        "muted": "#50576A",
        "faint": "#757C90",
        "gold": "#B07A0E",
        "gold_soft": "#C98F19",
        "gold_bg": "rgba(176,122,14,0.10)",
        "gold_bd": "rgba(176,122,14,0.38)",
        "cyan": "#0E7490",
        "cyan_deep": "#0891B2",
        "cyan_bg": "rgba(14,116,144,0.09)",
        "cyan_bd": "rgba(14,116,144,0.32)",
        "ember": "#D94E08",
        "ember_soft": "#EA580C",
        "ember_bg": "rgba(217,78,8,0.09)",
        "ember_bd": "rgba(217,78,8,0.32)",
        "violet": "#5B4AE6",
        "violet_soft": "#6755EF",
        "violet_bg": "rgba(91,74,230,0.09)",
        "sage": "#0F7A64",
        "sage_bg": "rgba(15,122,100,0.09)",
        "rose": "#DC264A",
        "rose_bg": "rgba(220,38,74,0.09)",
        "chip_bg": "#EFECE3",
        "chip_bd": "#DCD7CA",
        "chip_txt": "#303647",
        "divider_line": "#D8D3C6",
        "sky0": "#F5F0E4",
        "sky1": "#EAE2D1",
        "mtn_far": "#DED6C8",
        "mtn_mid": "#CEC5B6",
        "mtn_near": "#C4BAAB",
        "tree": "#3D3A35",
        "moon_core": "#FFFDF7",
        "moon_glow": "#D49B26",
        "swirl": "rgba(21,23,34,0.11)",
        "swirl_gold": "rgba(176,122,14,0.22)",
        "sig_gold": "#5A3A02",
        "river_ch": "#DCE6ED",
        "river_grid": "rgba(21,23,34,0.06)",
        "stage_bg": "#0C1018",
        "stage_bd": "#D8D3C6",
        "z_bg": "#151722",
        "z_fg": "#FAF8F4",
        "cta_bg": "rgba(176,122,14,0.09)",
        "cta_txt": "#8C5E06",
    },
}

REDUCED_MOTION_CSS = (
    ".rm-static { display: none; } "
    "@media (prefers-reduced-motion: reduce) { "
    "*, *::before, *::after { animation: none !important; transition: none !important; } "
    ".smil-motion { display: none !important; } "
    ".rm-static { display: inline !important; } "
    "}"
)


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def fmt_int(n: int) -> str:
    return f"{int(n):,}"


def fmt_bytes(b: int) -> str:
    if b >= 1_000_000:
        return f"{b / 1_000_000:.2f} MB"
    if b >= 1_000:
        return f"{round(b / 1_000)} KB"
    return f"{b} B"


def fmt_short_date(iso_date: str) -> str:
    if not iso_date:
        return ""
    try:
        dt = datetime.strptime(iso_date[:10], "%Y-%m-%d")
        return dt.strftime("%b %d").replace(" 0", " ")
    except ValueError:
        return iso_date


def repo_meta_line(stats: dict[str, Any], repo_name: str, fallback: str, extra: str = "") -> str:
    info = (stats.get("repos") or {}).get(repo_name)
    if not info:
        return fallback
    parts: list[str] = []
    if info.get("latest_release"):
        parts.append(str(info["latest_release"]))
    rels = int(info.get("releases") or 0)
    if rels > 0:
        parts.append(f"{rels} release" + ("s" if rels != 1 else ""))
    stars = int(info.get("stars") or 0)
    if stars > 0:
        parts.append(f"{stars} ★")
    if extra:
        parts.append(extra)
    return " · ".join(parts) if parts else fallback


def catmull_rom_path(points: list[tuple[float, float]], tension: float = 0.22) -> str:
    """Build a smooth SVG cubic Bezier path passing cleanly through points."""
    if not points:
        return ""
    if len(points) == 1:
        x, y = points[0]
        return f"M {x:.2f} {y:.2f}"
    parts = [f"M {points[0][0]:.2f} {points[0][1]:.2f}"]
    n = len(points)
    for i in range(n - 1):
        p0 = points[i - 1] if i > 0 else points[i]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[i + 2] if i + 2 < n else points[i + 1]
        cp1x = p1[0] + (p2[0] - p0[0]) * tension
        cp1y = p1[1] + (p2[1] - p0[1]) * tension
        cp2x = p2[0] - (p3[0] - p1[0]) * tension
        cp2y = p2[1] - (p3[1] - p1[1]) * tension
        parts.append(
            f"C {cp1x:.2f} {cp1y:.2f}, {cp2x:.2f} {cp2y:.2f}, {p2[0]:.2f} {p2[1]:.2f}"
        )
    return " ".join(parts)


def render_chips(
    chips: list[tuple[str, int]],
    start_x: float,
    y: float,
    t: dict[str, str],
    height: float = 23,
    font_size: float = 10.8,
    gap: float = 7,
    accent_first: str | None = None,
) -> str:
    out: list[str] = []
    cx = start_x
    for idx, (label, w) in enumerate(chips):
        fill = t["chip_bg"]
        stroke = accent_first if (idx == 0 and accent_first) else t["chip_bd"]
        txt_col = t["chip_txt"]
        out.append(
            f'<rect x="{cx:.1f}" y="{y:.1f}" width="{w}" height="{height:.1f}" rx="6.5" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{cx + w / 2:.1f}" y="{y + height * 0.68:.1f}" text-anchor="middle" '
            f'font-family="{FONT_SANS}" font-size="{font_size}" font-weight="500" '
            f'fill="{txt_col}">{esc(label)}</text>'
        )
        cx += w + gap
    return "\n  ".join(out)


def render_hero(theme: str, stats: dict[str, Any], glyphs: dict[str, Any]) -> str:
    t = THEMES[theme]
    total_contribs = fmt_int(stats["contributions"]["total"])
    total_rels = fmt_int(stats["summary"]["pinned_releases"])
    pinned_apps = fmt_int(stats["summary"]["pinned_apps"])

    name_g = glyphs["hero_name"]
    sig_g = glyphs["hero_sig"]
    site_g = glyphs["hero_site_sig"]

    # River curve running smoothly from beneath the moon across the hero bottom
    river_main = "M 910 248 C 770 232, 650 282, 480 274 C 310 266, 175 294, -10 282"
    river_upper = "M 910 241 C 765 224, 646 273, 478 266 C 308 259, 175 286, -10 275"
    river_lower = "M 910 258 C 775 244, 655 292, 484 284 C 314 276, 178 302, -10 291"

    moon_halo_op = "0.34" if theme == "dark" else "0.28"
    left_mask_end = "0.97" if theme == "dark" else "0.96"
    sig_stroke_attr = (
        'stroke="rgba(7,9,16,0.78)" stroke-width="1.6" paint-order="stroke"'
        if theme == "dark"
        else ""
    )
    site_stroke_attr = (
        'stroke="rgba(7,9,16,0.72)" stroke-width="1.3" paint-order="stroke"'
        if theme == "dark"
        else ""
    )
    sig_scrim_svg = (
        '<ellipse cx="758" cy="198" rx="146" ry="52" fill="url(#hSigMist)"/>'
        if theme == "light"
        else ""
    )

    # Dynamic, symmetrically padded metric pills (overflow-safe for large numbers)
    metric_specs = [
        (total_contribs, "contributions", t["cyan"]),
        (total_rels, "releases", t["gold"]),
        (pinned_apps, "shipped apps", t["ember"]),
    ]
    pills_svg: list[str] = []
    px = 0.0
    for val_s, lbl_s, dot_col in metric_specs:
        pw = round(26.0 + len(val_s) * 7.2 + 5.0 + len(lbl_s) * 5.9 + 14.0, 1)
        pills_svg.append(
            f'<rect x="{px:.1f}" y="0" width="{pw:.1f}" height="30" rx="15" '
            f'fill="{t["surface"]}" stroke="{t["border_soft"]}" stroke-width="1"/>'
            f'<circle cx="{px + 15.0:.1f}" cy="15" r="3.5" fill="{dot_col}"/>'
            f'<text x="{px + 26.0:.1f}" y="19.5" font-size="11.5">'
            f'<tspan font-family="{FONT_MONO}" font-weight="700" fill="{t["ink"]}">{esc(val_s)}</tspan>'
            f'<tspan dx="5" font-family="{FONT_SANS}" fill="{t["muted"]}">{esc(lbl_s)}</tspan>'
            f'</text>'
        )
        px += pw + 10.0

    mist_col = "#1D263B" if theme == "dark" else "#FAF8F4"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 310" width="900" height="310" role="img" aria-label="Zaid Hossain — Independent builder of local-first desktop apps, web tools, and AI automations">
  <defs>
    <linearGradient id="hBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="55%" stop-color="{t['bg1']}"/>
      <stop offset="100%" stop-color="{t['sky1']}"/>
    </linearGradient>
    <linearGradient id="hSkyFade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['bg0']}" stop-opacity="1"/>
      <stop offset="48%" stop-color="{t['bg0']}" stop-opacity="{left_mask_end}"/>
      <stop offset="68%" stop-color="{t['bg0']}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="{t['bg0']}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="hMoonAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['moon_core']}" stop-opacity="0.92"/>
      <stop offset="32%" stop-color="{t['moon_glow']}" stop-opacity="{moon_halo_op}"/>
      <stop offset="100%" stop-color="{t['moon_glow']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hSigMist" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FAF8F4" stop-opacity="0.88"/>
      <stop offset="52%" stop-color="#FAF8F4" stop-opacity="0.54"/>
      <stop offset="100%" stop-color="#FAF8F4" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="hMist" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{mist_col}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{mist_col}" stop-opacity="{'0.34' if theme == 'dark' else '0.45'}"/>
      <stop offset="100%" stop-color="{mist_col}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="hRiverGrad" x1="1" y1="0" x2="0" y2="0">
      <stop offset="0%" stop-color="{t['gold']}" stop-opacity="0.92"/>
      <stop offset="42%" stop-color="{t['cyan']}" stop-opacity="0.82"/>
      <stop offset="78%" stop-color="{t['violet']}" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="{t['gold']}" stop-opacity="0.25"/>
    </linearGradient>
    <linearGradient id="hRiverSoft" x1="1" y1="0" x2="0" y2="0">
      <stop offset="0%" stop-color="{t['gold']}" stop-opacity="0.34"/>
      <stop offset="50%" stop-color="{t['cyan']}" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="{t['violet']}" stop-opacity="0.06"/>
    </linearGradient>
    <linearGradient id="hBrushGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['gold']}"/>
      <stop offset="60%" stop-color="{t['gold_soft']}"/>
      <stop offset="100%" stop-color="{t['gold']}" stop-opacity="0.45"/>
    </linearGradient>
    <linearGradient id="hTitleSheen" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['ink']}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{t['gold_soft']}" stop-opacity="0.85"/>
      <stop offset="55%" stop-color="#FFFFFF" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{t['ink']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="hCardClip">
      <rect x="0.5" y="0.5" width="899" height="309" rx="16"/>
    </clipPath>
    <clipPath id="hNameClip">
      <path d="{name_g['d']}" transform="translate(42, 72)"/>
    </clipPath>
    <path id="hSparkPath1" d="{river_main}"/>
    <path id="hSparkPath2" d="{river_upper}"/>
  </defs>

  <style>
    .swirl-a {{ transform-origin: 738px 102px; animation: hSpinA 42s linear infinite; }}
    .swirl-b {{ transform-origin: 738px 102px; animation: hSpinB 58s linear infinite reverse; }}
    .moon-halo {{ transform-origin: 738px 102px; animation: hBreathe 7s ease-in-out infinite; }}
    .star-1 {{ animation: hTwinkle 3.8s ease-in-out infinite; }}
    .star-2 {{ animation: hTwinkle 5.1s ease-in-out 1.2s infinite; }}
    .star-3 {{ animation: hTwinkle 4.4s ease-in-out 2.4s infinite; }}
    .river-flow {{ stroke-dasharray: 220 780; animation: hRiverGlide 7.5s linear infinite; }}
    .river-flow2 {{ stroke-dasharray: 150 850; animation: hRiverGlide 10.5s linear -3.5s infinite; }}
    .live-dot {{ transform-origin: 79px 48px; animation: hPulseDot 2.8s ease-in-out infinite; }}
    .name-sheen {{ animation: hSheen 8.5s ease-in-out infinite; }}
    @keyframes hSpinA {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes hSpinB {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes hBreathe {{ 0%, 100% {{ transform: scale(1); opacity: 0.88; }} 50% {{ transform: scale(1.07); opacity: 1; }} }}
    @keyframes hTwinkle {{ 0%, 100% {{ opacity: 0.25; }} 50% {{ opacity: 0.95; }} }}
    @keyframes hRiverGlide {{ from {{ stroke-dashoffset: 0; }} to {{ stroke-dashoffset: 1000; }} }}
    @keyframes hPulseDot {{ 0%, 100% {{ transform: scale(1); opacity: 0.9; }} 50% {{ transform: scale(1.38); opacity: 0.45; }} }}
    @keyframes hSheen {{
      0%, 62% {{ transform: translateX(-140px); opacity: 0; }}
      72% {{ opacity: 0.72; }}
      88% {{ transform: translateX(340px); opacity: 0; }}
      100% {{ transform: translateX(340px); opacity: 0; }}
    }}
    {REDUCED_MOTION_CSS}
  </style>

  <!-- Card Background -->
  <g clip-path="url(#hCardClip)">
    <rect width="900" height="310" fill="url(#hBg)"/>

    <!-- Subtle Sky Starry-Night Ink Swirls around Moon (Right Hemisphere) -->
    <g opacity="0.92">
      <circle cx="738" cy="102" r="118" fill="url(#hMoonAura)" class="moon-halo"/>
      <g class="swirl-a" fill="none" stroke-linecap="round">
        <circle cx="738" cy="102" r="64" stroke="{t['swirl']}" stroke-width="1.2" stroke-dasharray="58 26 24 38"/>
        <circle cx="738" cy="102" r="88" stroke="{t['swirl_gold']}" stroke-width="1.1" stroke-dasharray="84 42 18 46"/>
        <circle cx="738" cy="102" r="118" stroke="{t['swirl']}" stroke-width="1" stroke-dasharray="110 64 36 52"/>
      </g>
      <g class="swirl-b" fill="none" stroke-linecap="round">
        <circle cx="738" cy="102" r="76" stroke="{t['swirl']}" stroke-width="0.9" stroke-dasharray="36 54 68 32"/>
        <circle cx="738" cy="102" r="103" stroke="{t['swirl']}" stroke-width="0.9" stroke-dasharray="62 44 26 68"/>
      </g>

      <!-- Subtle distant stars -->
      <circle cx="578" cy="48" r="1.4" fill="{t['gold_soft']}" class="star-1"/>
      <circle cx="626" cy="76" r="1.1" fill="{t['ink']}" class="star-2"/>
      <circle cx="848" cy="46" r="1.5" fill="{t['cyan']}" class="star-3"/>
      <circle cx="868" cy="96" r="1.1" fill="{t['gold_soft']}" class="star-1"/>
      <circle cx="604" cy="118" r="1.0" fill="{t['ink']}" class="star-3"/>

      <!-- Full Moon Disc -->
      <circle cx="738" cy="102" r="40" fill="{t['moon_core']}" opacity="0.96"/>
      <circle cx="749" cy="94" r="35" fill="{t['moon_core']}" opacity="0.18"/>

      <!-- Layered Sumi-e Mountain Ridges with Distant Pine Silhouettes -->
      <path d="M 450 232 C 520 198, 578 166, 636 184 C 690 200, 742 162, 804 176 C 850 186, 878 164, 912 154 L 912 312 L 450 312 Z" fill="{t['mtn_far']}" opacity="0.88"/>
      <g fill="{t['mtn_mid']}" opacity="0.78">
        <polygon points="562,190 568,166 574,190"/>
        <polygon points="576,188 583,160 590,188"/>
        <polygon points="592,192 598,170 604,192"/>
        <polygon points="610,196 615,176 620,196"/>
      </g>
      <rect x="460" y="182" width="440" height="44" fill="url(#hMist)"/>
      <path d="M 480 258 C 556 218, 616 196, 678 212 C 722 224, 756 178, 818 192 C 864 202, 886 188, 912 182 L 912 312 L 480 312 Z" fill="{t['mtn_mid']}" opacity="0.94"/>
      <!-- Crag beneath the Moon with Stylized Pine Silhouette -->
      <path d="M 656 266 L 698 186 L 728 150 L 752 144 L 774 162 L 824 234 L 912 226 L 912 312 L 620 312 Z" fill="{t['mtn_near']}"/>
      <!-- Stylized Bonsai-Pine Branch Reaching Across Moon Base -->
      <g fill="{t['tree']}">
        <path d="M 736 152 C 734 134, 738 120, 744 112 C 749 105, 742 102, 738 110 C 732 120, 728 134, 728 152 Z"/>
        <path d="M 736 126 C 722 124, 706 122, 694 126 C 708 128, 722 130, 736 132 Z"/>
        <path d="M 739 120 C 750 116, 761 115, 770 118 C 760 120, 749 122, 739 124 Z"/>
        <ellipse cx="705" cy="120" rx="18" ry="5.5" transform="rotate(-7 705 120)"/>
        <ellipse cx="732" cy="110" rx="22" ry="6.5" transform="rotate(-3 732 110)"/>
        <ellipse cx="757" cy="117" rx="17" ry="5.2" transform="rotate(6 757 117)"/>
        <ellipse cx="742" cy="101" rx="13" ry="4.5"/>
      </g>

      <!-- Left soft scrim so typography has pure gallery legibility -->
      <rect x="0" y="0" width="660" height="310" fill="url(#hSkyFade)"/>
    </g>

    <!-- Luminous Flowing River Ribbon Threading Across Lower Canvas -->
    <g fill="none" stroke-linecap="round">
      <path d="{river_main}" stroke="{t['river_ch']}" stroke-width="18" opacity="0.62"/>
      <path d="{river_upper}" stroke="url(#hRiverSoft)" stroke-width="2.2"/>
      <path d="{river_lower}" stroke="url(#hRiverSoft)" stroke-width="1.6"/>
      <path d="{river_main}" stroke="url(#hRiverGrad)" stroke-width="2.2" opacity="0.52"/>
      <path d="{river_main}" pathLength="1000" stroke="url(#hRiverGrad)" stroke-width="2.8" class="river-flow"/>
      <path d="{river_upper}" pathLength="1000" stroke="{t['cyan']}" stroke-width="1.4" opacity="0.65" class="river-flow2"/>
    </g>

    <!-- Drifting River Light Sparks (SMIL hidden cleanly under prefers-reduced-motion) -->
    <g class="smil-motion">
      <circle r="2.6" fill="{t['gold_soft']}" opacity="0.92">
        <animateMotion dur="9.5s" repeatCount="indefinite" rotate="auto">
          <mpath href="#hSparkPath1"/>
        </animateMotion>
      </circle>
      <circle r="2.0" fill="{t['cyan']}" opacity="0.82">
        <animateMotion dur="12.5s" begin="-4.2s" repeatCount="indefinite" rotate="auto">
          <mpath href="#hSparkPath2"/>
        </animateMotion>
      </circle>
    </g>
    <g class="rm-static">
      <circle cx="592" cy="268" r="2.6" fill="{t['gold_soft']}" opacity="0.92"/>
      <circle cx="322" cy="274" r="2.0" fill="{t['cyan']}" opacity="0.82"/>
    </g>

    <!-- Outlined Nanum Brush Signature tucked on Moonlit Ridge (Matches YouTube/LinkedIn Banners) -->
    {sig_scrim_svg}
    <g transform="translate(658, 174) rotate(-3.2)">
      <g transform="scale(0.86)">
        <path d="{sig_g['d']}" fill="{t['sig_gold']}" {sig_stroke_attr}/>
      </g>
      <g transform="translate(6, 27) scale(0.47, 0.72)">
        <path d="{BRUSH_STROKE_D}" fill="url(#hBrushGrad)" opacity="0.95"/>
      </g>
      <g transform="translate(104, 38) scale(0.84)">
        <path d="{site_g['d']}" fill="{t['sig_gold']}" {site_stroke_attr} opacity="0.96"/>
      </g>
    </g>

    <!-- LEFT EDITORIAL COMPOSITION -->
    <!-- Eyebrow Row: Geometric Z Monogram + Live Dot + Role -->
    <g transform="translate(42, 36)">
      <rect width="24" height="24" rx="6" fill="{t['z_bg']}"/>
      <path d="{Z_MONOGRAM_D}" transform="translate(4, 4) scale(1)" fill="{t['z_fg']}"/>
    </g>
    <circle cx="79" cy="48" r="3.2" fill="{t['gold']}" class="live-dot"/>
    <circle cx="79" cy="48" r="2.5" fill="{t['gold']}"/>
    <text x="91" y="52" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" letter-spacing="1.6" fill="{t['muted']}">INDEPENDENT BUILDER · LOCAL-FIRST SOFTWARE &amp; AI</text>

    <!-- Bespoke Outlined Instrument Serif Display Name -->
    <path d="{name_g['d']}" transform="translate(42, 72)" fill="{t['ink']}"/>
    <g clip-path="url(#hNameClip)">
      <rect x="42" y="66" width="96" height="60" fill="url(#hTitleSheen)" class="name-sheen"/>
    </g>

    <!-- Signature Tapered Gold Brush Accent (Matches final.html L88) -->
    <g transform="translate(42, 123) scale(0.56, 0.92)">
      <path d="{BRUSH_STROKE_D}" fill="url(#hBrushGrad)"/>
    </g>

    <!-- Calm Plain-Voice Positioning Copy -->
    <text x="42" y="162" font-family="{FONT_SANS}" font-size="14.6" font-weight="500" fill="{t['ink_soft']}">I build local-first desktop apps, web tools, and AI automations.</text>
    <text x="42" y="184" font-family="{FONT_SANS}" font-size="13.8" font-weight="400" fill="{t['muted']}">Documenting the real builds, and what broke along the way, on YouTube.</text>

    <!-- Live Metric Chips (Auto-Updated Daily by GitHub Actions) -->
    <g transform="translate(42, 208)">
      {''.join(pills_svg)}
    </g>

    <!-- Subtle Top Specular Edge -->
    <line x1="28" y1="1.2" x2="872" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>
  </g>

  <!-- Crisp Outer Border -->
  <rect x="0.5" y="0.5" width="899" height="309" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_dock_pill(
    theme: str,
    title: str,
    subtitle: str,
    accent_key: str,
    bg_key: str,
    icon_svg: str,
    aria: str,
) -> str:
    t = THEMES[theme]
    accent = t[accent_key]
    badge_bg = t[bg_key]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 142 46" width="142" height="46" role="img" aria-label="{esc(aria)}">
  <defs>
    <linearGradient id="dBg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['surface']}"/>
      <stop offset="100%" stop-color="{t['bg0']}"/>
    </linearGradient>
  </defs>
  <rect x="0.5" y="0.5" width="141" height="45" rx="11" fill="url(#dBg)" stroke="{t['border']}" stroke-width="1"/>
  <line x1="14" y1="1.2" x2="128" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>
  <rect x="8" y="10" width="26" height="26" rx="7.5" fill="{badge_bg}" stroke="{accent}" stroke-opacity="0.32" stroke-width="1"/>
  <g transform="translate(13, 15)">{icon_svg}</g>
  <text x="40" y="21" font-family="{FONT_SANS}" font-size="11.5" font-weight="600" fill="{t['ink']}">{esc(title)}</text>
  <text x="40" y="34.5" font-family="{FONT_MONO}" font-size="8.6" fill="{t['muted']}">{esc(subtitle)}</text>
  <path d="M 127 19 L 133 19 L 133 25 M 133 19 L 126 26" fill="none" stroke="{accent}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" opacity="0.82"/>
</svg>
'''


def render_all_docks(theme: str) -> dict[str, str]:
    t = THEMES[theme]
    icon_web = (
        f'<circle cx="8" cy="8" r="6.2" fill="none" stroke="{t["gold"]}" stroke-width="1.4"/>'
        f'<ellipse cx="8" cy="8" rx="2.9" ry="6.2" fill="none" stroke="{t["gold"]}" stroke-width="1.2"/>'
        f'<line x1="2" y1="8" x2="14" y2="8" stroke="{t["gold"]}" stroke-width="1.2"/>'
    )
    icon_yt = (
        f'<rect x="1" y="3" width="14" height="10" rx="3" fill="none" stroke="{t["rose"]}" stroke-width="1.4"/>'
        f'<polygon points="6.6,5.6 11.2,8 6.6,10.4" fill="{t["rose"]}"/>'
    )
    icon_li = (
        f'<circle cx="4.3" cy="4.2" r="1.2" fill="{t["cyan"]}"/>'
        f'<rect x="3.2" y="6.6" width="2.2" height="6.4" rx="0.6" fill="{t["cyan"]}"/>'
        f'<path d="M 7.6 6.6 H 9.7 V 7.6 C 10.2 6.8 11 6.4 12.1 6.4 C 13.7 6.4 14.5 7.4 14.5 9.2 V 13 H 12.3 V 9.6 C 12.3 8.7 11.9 8.2 11.1 8.2 C 10.2 8.2 9.8 8.8 9.8 9.7 V 13 H 7.6 Z" fill="{t["cyan"]}"/>'
    )
    icon_mail = (
        f'<rect x="1.5" y="3.2" width="13" height="9.6" rx="2" fill="none" stroke="{t["violet"]}" stroke-width="1.4"/>'
        f'<path d="M 2.3 4.3 L 8 8.7 L 13.7 4.3" fill="none" stroke="{t["violet"]}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    return {
        "dock-website": render_dock_pill(theme, "Website", "zaidhossain.com", "gold", "gold_bg", icon_web, "Visit zaidhossain.com"),
        "dock-youtube": render_dock_pill(theme, "YouTube", "@Zaid_Hossain", "rose", "rose_bg", icon_yt, "Visit YouTube @Zaid_Hossain"),
        "dock-linkedin": render_dock_pill(theme, "LinkedIn", "in/zaid-hossain", "cyan", "cyan_bg", icon_li, "Visit LinkedIn zaid-hossain"),
        "dock-email": render_dock_pill(theme, "Email", "Say hello", "violet", "violet_bg", icon_mail, "Email hello.zaidhossain@gmail.com"),
    }


def render_divider(
    theme: str,
    glyph_key: str,
    right_label: str,
    accent_a: str,
    accent_b: str,
    glyphs: dict[str, Any],
) -> str:
    t = THEMES[theme]
    g = glyphs[glyph_key]
    title_x = 18.0
    baseline_y = 30.0
    title_y = baseline_y - float(g["baseline"])
    line_x0 = title_x + float(g["width"]) + 18.0
    # Estimate right label width in 10.5px mono (~7.5px/char with 1.5 letter-spacing)
    right_w = len(right_label) * 7.8 + 14.0
    line_x1 = max(line_x0 + 80.0, 894.0 - right_w)
    mid1 = line_x0 + (line_x1 - line_x0) * 0.33
    mid2 = line_x0 + (line_x1 - line_x0) * 0.67
    wave_d = f"M {line_x0:.1f} 24 Q {mid1:.1f} 19, {(line_x0 + line_x1) / 2:.1f} 24 T {line_x1:.1f} 24"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 44" width="900" height="44" role="img" aria-label="{esc(g['text'])}">
  <defs>
    <linearGradient id="divGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t[accent_a]}"/>
      <stop offset="100%" stop-color="{t[accent_b]}"/>
    </linearGradient>
    <linearGradient id="divPulse" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t[accent_a]}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t[accent_a]}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{t[accent_b]}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>
    .div-flow {{ stroke-dasharray: 90 560; animation: divGlide 6.5s linear infinite; }}
    @keyframes divGlide {{ from {{ stroke-dashoffset: 650; }} to {{ stroke-dashoffset: 0; }} }}
    {REDUCED_MOTION_CSS}
  </style>
  <rect x="4" y="12" width="4" height="20" rx="2" fill="url(#divGrad)"/>
  <path d="{g['d']}" transform="translate({title_x:.1f}, {title_y:.2f})" fill="{t['ink']}"/>
  <path d="{wave_d}" fill="none" stroke="{t['divider_line']}" stroke-width="1.2" stroke-linecap="round"/>
  <path d="{wave_d}" pathLength="650" fill="none" stroke="url(#divPulse)" stroke-width="2" stroke-linecap="round" class="div-flow"/>
  <text x="896" y="27.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" letter-spacing="1.4" fill="{t['faint']}">{esc(right_label)}</text>
</svg>
'''


def render_silent_voice(theme: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme]
    meta = repo_meta_line(stats, "Silent-Voice", "v0.4.0 · 18 releases · 4 ★", "Win · Mac · Linux")

    # 19 symmetric rounded voice waveform bars centered inside stage (cx=620, cy=92)
    bar_heights = [10, 14, 22, 18, 30, 24, 40, 34, 48, 58, 48, 34, 40, 24, 30, 18, 22, 14, 10]
    bars_svg: list[str] = []
    start_bx = 620 - ((len(bar_heights) - 1) * 14) / 2
    for idx, bh in enumerate(bar_heights):
        bx = start_bx + idx * 14
        by = 92 - bh / 2
        is_center = idx == 9
        fill = "#FFFFFF" if is_center else "url(#svEmber)"
        dur = 1.45 + (idx % 5) * 0.24
        delay = -0.18 * idx
        bars_svg.append(
            f'<rect x="{bx - 3.2:.1f}" y="{by:.1f}" width="6.4" height="{bh:.1f}" rx="3.2" '
            f'fill="{fill}" class="sv-bar" style="transform-origin:{bx:.1f}px 92px;animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
        )

    chips = render_chips(
        [("Tauri 2", 58), ("Rust", 46), ("whisper.cpp", 84), ("Piper TTS", 72)],
        start_x=28,
        y=124,
        t=t,
        accent_first=t["ember_bd"],
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 215" width="840" height="215" role="img" aria-label="Silent Voice — Local-first offline voice dictation and TTS desktop app">
  <defs>
    <linearGradient id="svCard" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="100%" stop-color="{t['bg1']}"/>
    </linearGradient>
    <radialGradient id="svGlow" cx="18%" cy="14%" r="55%">
      <stop offset="0%" stop-color="#F97316" stop-opacity="{'0.14' if theme == 'dark' else '0.09'}"/>
      <stop offset="100%" stop-color="#F97316" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="svStageAura" cx="50%" cy="46%" r="54%">
      <stop offset="0%" stop-color="#F97316" stop-opacity="0.28"/>
      <stop offset="65%" stop-color="#C2410C" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0D0F14" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="svEmber" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="#C2410C"/>
      <stop offset="55%" stop-color="#F97316"/>
      <stop offset="100%" stop-color="#FDBA74"/>
    </linearGradient>
    <clipPath id="svClip">
      <rect x="0.5" y="0.5" width="839" height="214" rx="16"/>
    </clipPath>
    <clipPath id="svTextReveal">
      <rect x="454" y="152" width="256" height="24" class="sv-reveal"/>
    </clipPath>
  </defs>

  <style>
    .sv-bar {{ animation: svPulse 1.8s ease-in-out infinite; }}
    .sv-rec {{ animation: svRecBlink 1.8s ease-in-out infinite; }}
    .sv-ring {{ transform-origin: 620px 92px; animation: svRingOut 3.2s ease-out infinite; }}
    .sv-reveal {{ transform-origin: 454px 164px; animation: svType 6.2s ease-in-out infinite; }}
    .sv-caret {{ animation: svCaretMove 6.2s ease-in-out infinite, svCaretBlink 0.9s steps(2, end) infinite; }}
    @keyframes svPulse {{
      0%, 100% {{ transform: scaleY(0.42); opacity: 0.78; }}
      50% {{ transform: scaleY(1.06); opacity: 1; }}
    }}
    @keyframes svRecBlink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.32; }} }}
    @keyframes svRingOut {{
      0% {{ transform: scale(0.75); opacity: 0.42; }}
      100% {{ transform: scale(1.65); opacity: 0; }}
    }}
    @keyframes svType {{
      0%, 34% {{ transform: scaleX(1); }}
      40%, 46% {{ transform: scaleX(0); }}
      88%, 100% {{ transform: scaleX(1); }}
    }}
    @keyframes svCaretMove {{
      0%, 34% {{ transform: translateX(256px); }}
      40%, 46% {{ transform: translateX(0px); }}
      88%, 100% {{ transform: translateX(256px); }}
    }}
    @keyframes svCaretBlink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0.15; }} }}
    {REDUCED_MOTION_CSS}
    @media (prefers-reduced-motion: reduce) {{
      .sv-reveal {{ transform: scaleX(1); }}
      .sv-caret {{ transform: translateX(256px); opacity: 1; }}
    }}
  </style>

  <g clip-path="url(#svClip)">
    <rect width="840" height="215" fill="url(#svCard)"/>
    <rect width="840" height="215" fill="url(#svGlow)"/>
    <line x1="24" y1="1.2" x2="816" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>

    <!-- LEFT EDITORIAL SIDE -->
    <!-- Authentic 5-bar Silent Voice Icon (from Silent-Voice/app-icon.svg) -->
    <g transform="translate(28, 24)">
      <rect width="38" height="38" rx="9" fill="#0D0F14" stroke="#2B2E38" stroke-width="1"/>
      <rect x="8.6"  y="16.0" width="3.0" height="6.0"  rx="1.5" fill="#F97316"/>
      <rect x="13.4" y="13.1" width="3.0" height="11.9" rx="1.5" fill="#F97316"/>
      <rect x="18.1" y="9.4"  width="3.0" height="19.3" rx="1.5" fill="#FFFFFF"/>
      <rect x="22.9" y="13.1" width="3.0" height="11.9" rx="1.5" fill="#F97316"/>
      <rect x="27.6" y="16.0" width="3.0" height="6.0"  rx="1.5" fill="#F97316"/>
    </g>

    <text x="78" y="42" font-family="{FONT_SANS}" font-size="20.5" font-weight="700" fill="{t['ink']}">Silent Voice</text>
    <rect x="198" y="25.5" width="66" height="19" rx="9.5" fill="{t['ember_bg']}" stroke="{t['ember_bd']}" stroke-width="1"/>
    <text x="231" y="38.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="700" letter-spacing="0.9" fill="{t['ember']}">FLAGSHIP</text>
    <text x="78" y="59" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t['ember']}">Offline Voice Dictation &amp; Text-to-Speech</text>

    <text x="28" y="88" font-family="{FONT_SANS}" font-size="13" fill="{t['ink_soft']}">Press a shortcut, speak naturally, paste anywhere.</text>
    <text x="28" y="107" font-family="{FONT_SANS}" font-size="12.8" fill="{t['muted']}">Runs completely offline with local Whisper and Piper voices.</text>

    {chips}

    <line x1="28" y1="166" x2="398" y2="166" stroke="{t['divider_line']}" stroke-width="1"/>
    <text x="28" y="188" font-family="{FONT_MONO}" font-size="10.2" fill="{t['muted']}">{esc(meta)}</text>
    <text x="398" y="188" text-anchor="end" font-family="{FONT_SANS}" font-size="11.8" font-weight="600" fill="{t['ember']}">Explore ↗</text>

    <!-- RIGHT ANIMATED LIVE STAGE -->
    <g>
      <rect x="420" y="16" width="402" height="183" rx="12" fill="#0D0F14" stroke="{t['stage_bd']}" stroke-width="1"/>
      <rect x="421" y="17" width="400" height="181" rx="11" fill="url(#svStageAura)"/>

      <!-- Stage Header Bar -->
      <circle cx="437" cy="32" r="3" fill="#3A3F52"/>
      <circle cx="448" cy="32" r="3" fill="#3A3F52"/>
      <circle cx="459" cy="32" r="3" fill="#3A3F52"/>
      <text x="474" y="35.5" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="1.1" fill="#8C93A8">SILENT VOICE · LOCAL</text>

      <rect x="708" y="22.5" width="98" height="19" rx="9.5" fill="rgba(249,115,22,0.14)" stroke="rgba(249,115,22,0.42)" stroke-width="1"/>
      <circle cx="720" cy="32" r="3.2" fill="#F97316" class="sv-rec"/>
      <text x="729" y="35.2" font-family="{FONT_MONO}" font-size="9" font-weight="700" fill="#FDBA74">OFFLINE REC</text>

      <line x1="421" y1="48" x2="821" y2="48" stroke="#1E2332" stroke-width="1"/>

      <!-- Sound Aura Ring & Live 19-Bar Ember Waveform -->
      <circle cx="620" cy="92" r="24" fill="none" stroke="#F97316" stroke-width="1.2" class="sv-ring"/>
      <line x1="458" y1="92" x2="782" y2="92" stroke="rgba(249,115,22,0.16)" stroke-width="1" stroke-dasharray="3 5"/>
      {''.join(bars_svg)}

      <!-- Live Dictation Transcript Box -->
      <rect x="438" y="138" width="366" height="44" rx="9" fill="#141824" stroke="#252B3D" stroke-width="1"/>
      <text x="454" y="152" font-family="{FONT_MONO}" font-size="8.2" font-weight="600" letter-spacing="1.1" fill="#747C94">LIVE TRANSCRIPT · ZERO CLOUD</text>
      <g clip-path="url(#svTextReveal)">
        <text x="454" y="170" font-family="{FONT_MONO}" font-size="11.3" font-weight="500" fill="#F4F1EA" textLength="254" lengthAdjust="spacing">Fast local voice notes, zero cloud lag.</text>
      </g>
      <rect x="456" y="158" width="2.2" height="14" rx="1" fill="#FDBA74" class="sv-caret"/>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="839" height="214" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_skyshot(theme: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme]
    meta = repo_meta_line(stats, "SkyShot", "v1.5.0 · 18 releases · 1 ★", "Win · Mac · Linux")
    chips = render_chips(
        [("Tauri 2", 58), ("Rust", 46), ("Smart Redact", 90), ("Offline OCR", 82)],
        start_x=28,
        y=124,
        t=t,
        accent_first=t["cyan_bd"],
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 215" width="840" height="215" role="img" aria-label="Sky Shot — Fast cross-platform screenshot tool with Smart Redact and offline OCR">
  <defs>
    <linearGradient id="skCard" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="100%" stop-color="{t['bg1']}"/>
    </linearGradient>
    <radialGradient id="skGlow" cx="18%" cy="14%" r="55%">
      <stop offset="0%" stop-color="#82D3E3" stop-opacity="{'0.14' if theme == 'dark' else '0.10'}"/>
      <stop offset="100%" stop-color="#82D3E3" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="skStageBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#08121B"/>
      <stop offset="65%" stop-color="#0F1C27"/>
      <stop offset="100%" stop-color="#112734"/>
    </linearGradient>
    <radialGradient id="skDawn" cx="84%" cy="18%" r="48%">
      <stop offset="0%" stop-color="#FFB53C" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="#F38B6B" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#08121B" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="skBeamTrail" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#82D3E3" stop-opacity="0"/>
      <stop offset="100%" stop-color="#82D3E3" stop-opacity="0.34"/>
    </linearGradient>
    <clipPath id="skClip">
      <rect x="0.5" y="0.5" width="839" height="214" rx="16"/>
    </clipPath>
    <clipPath id="skScanArea">
      <rect x="444" y="56" width="354" height="122" rx="8"/>
    </clipPath>
  </defs>

  <style>
    .sk-beam {{ animation: skSweep 6.4s linear -2.4s infinite; }}
    .sk-flash1 {{ animation: skFlashOne 6.4s linear -2.4s infinite; }}
    .sk-redact1 {{ animation: skBarOne 6.4s linear -2.4s infinite; }}
    .sk-flash2 {{ animation: skFlashTwo 6.4s linear -2.4s infinite; }}
    .sk-redact2 {{ animation: skBarTwo 6.4s linear -2.4s infinite; }}
    .sk-toast {{ animation: skToastShow 6.4s ease-out -2.4s infinite; }}
    .sk-frame {{ animation: skBracketPulse 6.4s ease-in-out -2.4s infinite; }}
    @keyframes skSweep {{
      0%, 8% {{ transform: translateY(-4px); opacity: 0; }}
      10% {{ transform: translateY(0px); opacity: 1; }}
      58% {{ transform: translateY(120px); opacity: 1; }}
      64%, 100% {{ transform: translateY(126px); opacity: 0; }}
    }}
    @keyframes skFlashOne {{
      0%, 23% {{ opacity: 0; }}
      25.5%, 31% {{ opacity: 1; }}
      33.5%, 100% {{ opacity: 0; }}
    }}
    @keyframes skBarOne {{
      0%, 31% {{ opacity: 0; }}
      33.5%, 89% {{ opacity: 1; }}
      95%, 100% {{ opacity: 0; }}
    }}
    @keyframes skFlashTwo {{
      0%, 41% {{ opacity: 0; }}
      43%, 48.5% {{ opacity: 1; }}
      51%, 100% {{ opacity: 0; }}
    }}
    @keyframes skBarTwo {{
      0%, 48.5% {{ opacity: 0; }}
      51%, 89% {{ opacity: 1; }}
      95%, 100% {{ opacity: 0; }}
    }}
    @keyframes skToastShow {{
      0%, 52% {{ opacity: 0; transform: translateY(4px); }}
      58%, 87% {{ opacity: 1; transform: translateY(0); }}
      94%, 100% {{ opacity: 0; transform: translateY(4px); }}
    }}
    @keyframes skBracketPulse {{
      0%, 100% {{ opacity: 0.72; }}
      24%, 54% {{ opacity: 1; }}
    }}
    {REDUCED_MOTION_CSS}
    @media (prefers-reduced-motion: reduce) {{
      .sk-beam {{ transform: translateY(60px); opacity: 0.85; }}
      .sk-redact1, .sk-redact2, .sk-toast {{ opacity: 1; transform: none; }}
      .sk-flash1, .sk-flash2 {{ opacity: 0; }}
    }}
  </style>

  <g clip-path="url(#skClip)">
    <rect width="840" height="215" fill="url(#skCard)"/>
    <rect width="840" height="215" fill="url(#skGlow)"/>
    <line x1="24" y1="1.2" x2="816" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>

    <!-- LEFT EDITORIAL SIDE -->
    <!-- Custom Sky Shot Viewfinder & Dawn Sun Aperture Icon -->
    <g transform="translate(28, 24)">
      <rect width="38" height="38" rx="9" fill="#08121B" stroke="#1E3A4A" stroke-width="1"/>
      <path d="M 10 14 V 10 H 14 M 24 10 H 28 V 14 M 28 24 V 28 H 24 M 14 28 H 10 V 24" fill="none" stroke="#82D3E3" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="19" cy="19" r="4.6" fill="#FFB53C"/>
      <circle cx="19" cy="19" r="7.2" fill="none" stroke="#FFD49A" stroke-opacity="0.4" stroke-width="1"/>
    </g>

    <text x="78" y="42" font-family="{FONT_SANS}" font-size="20.5" font-weight="700" fill="{t['ink']}">Sky Shot</text>
    <rect x="174" y="25.5" width="66" height="19" rx="9.5" fill="{t['cyan_bg']}" stroke="{t['cyan_bd']}" stroke-width="1"/>
    <text x="207" y="38.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="700" letter-spacing="0.9" fill="{t['cyan']}">FLAGSHIP</text>
    <text x="78" y="59" font-family="{FONT_SANS}" font-size="11.5" font-weight="500" fill="{t['cyan']}">Screenshot Studio · Smart Redact · Offline OCR</text>

    <text x="28" y="88" font-family="{FONT_SANS}" font-size="13" fill="{t['ink_soft']}">Fast cross-platform capture with instant blur and redact.</text>
    <text x="28" y="107" font-family="{FONT_SANS}" font-size="12.8" fill="{t['muted']}">Detects sensitive keys automatically and grabs offline text.</text>

    {chips}

    <line x1="28" y1="166" x2="398" y2="166" stroke="{t['divider_line']}" stroke-width="1"/>
    <text x="28" y="188" font-family="{FONT_MONO}" font-size="10.2" fill="{t['muted']}">{esc(meta)}</text>
    <text x="398" y="188" text-anchor="end" font-family="{FONT_SANS}" font-size="11.8" font-weight="600" fill="{t['cyan']}">Explore ↗</text>

    <!-- RIGHT ANIMATED LIVE STAGE -->
    <g>
      <rect x="420" y="16" width="402" height="183" rx="12" fill="url(#skStageBg)" stroke="{t['stage_bd']}" stroke-width="1"/>
      <rect x="421" y="17" width="400" height="181" rx="11" fill="url(#skDawn)"/>

      <!-- Top Capture Bar -->
      <circle cx="437" cy="32" r="3" fill="#2A4656"/>
      <circle cx="448" cy="32" r="3" fill="#2A4656"/>
      <circle cx="459" cy="32" r="3" fill="#2A4656"/>
      <text x="474" y="35.5" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="1.1" fill="#8DB0C0">SKY SHOT · VIEWFINDER</text>

      <rect x="678" y="22.5" width="84" height="19" rx="9.5" fill="rgba(130,211,227,0.12)" stroke="rgba(130,211,227,0.42)" stroke-width="1"/>
      <text x="720" y="35.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.6" font-weight="700" fill="#82D3E3">SMART REDACT</text>
      <rect x="768" y="22.5" width="38" height="19" rx="9.5" fill="rgba(255,181,60,0.14)" stroke="rgba(255,181,60,0.44)" stroke-width="1"/>
      <text x="787" y="35.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.6" font-weight="700" fill="#FFD49A">OCR</text>

      <line x1="421" y1="48" x2="821" y2="48" stroke="#183242" stroke-width="1"/>

      <!-- Captured Code Window -->
      <rect x="444" y="56" width="354" height="122" rx="8" fill="#071018" stroke="#193446" stroke-width="1"/>

      <!-- Viewfinder Corner Brackets -->
      <g class="sk-frame" fill="none" stroke="#82D3E3" stroke-width="2" stroke-linecap="round">
        <path d="M 441 68 V 53 H 456"/>
        <path d="M 786 53 H 801 V 68"/>
        <path d="M 801 166 V 181 H 786"/>
        <path d="M 456 181 H 441 V 166"/>
      </g>
      <text x="786" y="70" text-anchor="end" font-family="{FONT_MONO}" font-size="8.5" fill="#5D8496">840 × 520</text>

      <!-- Config Rows Inside Capture (Aligned Key / Operator / Value Columns) -->
      <text x="458" y="76" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">MODE</text>
      <text x="518" y="76" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">=</text>
      <text x="532" y="76" font-family="{FONT_MONO}" font-size="10.5" fill="#82D3E3">"local-offline"</text>

      <text x="458" y="98" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">API_KEY</text>
      <text x="518" y="98" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">=</text>
      <text x="532" y="98" font-family="{FONT_MONO}" font-size="10.5" fill="#FFD49A">sk_live_94xK8m2Q7p</text>
      <!-- Coral Alert Detection Frame + Solid Black Redact Bar (Secret 1) -->
      <rect x="528" y="86" width="154" height="17" rx="4" fill="rgba(255,93,93,0.28)" stroke="#FF5D5D" stroke-width="1.5" class="sk-flash1"/>
      <g class="sk-redact1">
        <rect x="528" y="86" width="154" height="17" rx="4" fill="#020508" stroke="#82D3E3" stroke-opacity="0.58" stroke-width="1"/>
        <text x="605" y="97.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.4" font-weight="700" letter-spacing="1.2" fill="#82D3E3">REDACTED</text>
      </g>

      <text x="458" y="120" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">OCR_LANG</text>
      <text x="518" y="120" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">=</text>
      <text x="532" y="120" font-family="{FONT_MONO}" font-size="10.5" fill="#82D3E3">"en-us · instant"</text>

      <text x="458" y="142" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">GH_TOKEN</text>
      <text x="518" y="142" font-family="{FONT_MONO}" font-size="10.5" fill="#6F93A4">=</text>
      <text x="532" y="142" font-family="{FONT_MONO}" font-size="10.5" fill="#FFD49A">ghp_82vP9qR4nT6w</text>
      <!-- Coral Alert Detection Frame + Solid Black Redact Bar (Secret 2) -->
      <rect x="528" y="130" width="154" height="17" rx="4" fill="rgba(255,93,93,0.28)" stroke="#FF5D5D" stroke-width="1.5" class="sk-flash2"/>
      <g class="sk-redact2">
        <rect x="528" y="130" width="154" height="17" rx="4" fill="#020508" stroke="#82D3E3" stroke-opacity="0.58" stroke-width="1"/>
        <text x="605" y="141.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.4" font-weight="700" letter-spacing="1.2" fill="#82D3E3">REDACTED</text>
      </g>

      <!-- Sweeping Cyan Laser Scan Curtain (clipped cleanly inside code window) -->
      <g clip-path="url(#skScanArea)">
        <g class="sk-beam">
          <rect x="444" y="30" width="354" height="26" fill="url(#skBeamTrail)"/>
          <line x1="444" y1="56" x2="798" y2="56" stroke="#82D3E3" stroke-width="2"/>
          <line x1="690" y1="56" x2="792" y2="56" stroke="#FFB53C" stroke-width="2" opacity="0.85"/>
        </g>
      </g>

      <!-- Completion Toast Pill (Clean 9px gap below Secret 2 Redact Bar) -->
      <g class="sk-toast">
        <rect x="644" y="156" width="144" height="17" rx="8.5" fill="#0F232F" stroke="#FFB53C" stroke-opacity="0.68" stroke-width="1"/>
        <circle cx="654" cy="164.5" r="2.6" fill="#FFB53C"/>
        <text x="662" y="167.7" font-family="{FONT_MONO}" font-size="8.2" font-weight="700" fill="#FFD49A">2 SECRETS MASKED</text>
      </g>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="839" height="214" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_studio_card(
    theme: str,
    card_id: str,
    title: str,
    line1: str,
    line2: str,
    chips: list[tuple[str, int]],
    footer_meta: str,
    accent: str,
    accent_soft: str,
    icon_bg: str,
    icon_svg: str,
    stage_svg: str,
    extra_defs: str,
    extra_css: str,
    aria: str,
) -> str:
    t = THEMES[theme]
    chips_html = render_chips(chips, start_x=20, y=121, t=t, height=22, font_size=10.3, gap=6)
    aura_op = "0.14" if theme == "dark" else "0.09"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 410 198" width="410" height="198" role="img" aria-label="{esc(aria)}">
  <defs>
    <linearGradient id="{card_id}Bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="100%" stop-color="{t['bg1']}"/>
    </linearGradient>
    <radialGradient id="{card_id}Aura" cx="85%" cy="18%" r="60%">
      <stop offset="0%" stop-color="{accent}" stop-opacity="{aura_op}"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="{card_id}Clip">
      <rect x="0.5" y="0.5" width="409" height="197" rx="16"/>
    </clipPath>
    {extra_defs}
  </defs>
  <style>
    {extra_css}
    {REDUCED_MOTION_CSS}
  </style>

  <g clip-path="url(#{card_id}Clip)">
    <rect width="410" height="198" fill="url(#{card_id}Bg)"/>
    <rect width="410" height="198" fill="url(#{card_id}Aura)"/>
    <line x1="20" y1="1.2" x2="390" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>

    <!-- Left Content -->
    <rect x="20" y="20" width="30" height="30" rx="8.5" fill="{icon_bg}" stroke="{accent}" stroke-opacity="0.38" stroke-width="1"/>
    <g transform="translate(27, 27)">{icon_svg}</g>

    <text x="58" y="40.5" font-family="{FONT_SANS}" font-size="17.5" font-weight="700" fill="{t['ink']}">{esc(title)}</text>

    <text x="20" y="75" font-family="{FONT_SANS}" font-size="12.2" fill="{t['ink_soft']}">{esc(line1)}</text>
    <text x="20" y="93" font-family="{FONT_SANS}" font-size="12.0" fill="{t['muted']}">{esc(line2)}</text>

    {chips_html}

    <!-- Right Animated Motif Stage -->
    <rect x="268" y="18" width="122" height="126" rx="12" fill="{t['stage_bg']}" stroke="{t['stage_bd']}" stroke-width="1"/>
    {stage_svg}

    <!-- Footer Metadata -->
    <line x1="20" y1="158" x2="390" y2="158" stroke="{t['divider_line']}" stroke-width="1"/>
    <circle cx="25" cy="177" r="3" fill="{accent}"/>
    <text x="35" y="180.5" font-family="{FONT_MONO}" font-size="10.5" fill="{t['muted']}">{esc(footer_meta)}</text>
    <text x="390" y="180.5" text-anchor="end" font-family="{FONT_SANS}" font-size="11.2" font-weight="600" fill="{accent_soft}">View repo ↗</text>
  </g>

  <rect x="0.5" y="0.5" width="409" height="197" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_studio_cards(theme: str, stats: dict[str, Any]) -> dict[str, str]:
    t = THEMES[theme]
    is_dark = theme == "dark"

    # 1. Musely — Violet (#6755EF / #C8BFFF) + Lime (#F4FF90)
    musely_accent = "#7C6CF5" if is_dark else "#5B4AE6"
    musely_soft = "#C8BFFF" if is_dark else "#5B4AE6"
    musely_icon = (
        '<circle cx="8" cy="8" r="6.2" fill="none" stroke="#C8BFFF" stroke-width="1.5"/>'
        '<circle cx="8" cy="8" r="2.2" fill="#F4FF90"/>'
    )
    eq_bars = []
    eq_h = [9, 15, 21, 13, 24, 16, 10]
    for i, h in enumerate(eq_h):
        x = 295 + i * 11
        col = "#F4FF90" if i in (2, 4) else "#8B7CF6"
        eq_bars.append(
            f'<rect x="{x}" y="{134 - h}" width="5.5" height="{h}" rx="2.75" fill="{col}" '
            f'class="mu-eq" style="transform-origin:{x + 2.75}px 134px;animation-delay:{-0.25 * i:.2f}s"/>'
        )
    musely_stage = f'''
      <g class="mu-spin">
        <circle cx="329" cy="66" r="35" fill="#131026" stroke="#6755EF" stroke-opacity="0.55" stroke-width="1.2"/>
        <circle cx="329" cy="66" r="27" fill="none" stroke="#8B7CF6" stroke-opacity="0.34" stroke-width="1" stroke-dasharray="28 14 18 16"/>
        <circle cx="329" cy="66" r="20" fill="none" stroke="#C8BFFF" stroke-opacity="0.28" stroke-width="1" stroke-dasharray="20 12"/>
        <path d="M 329 33 A 33 33 0 0 1 359 54" fill="none" stroke="#F4FF90" stroke-width="2" stroke-linecap="round" opacity="0.88"/>
        <circle cx="329" cy="66" r="10.5" fill="#6755EF"/>
        <circle cx="329" cy="66" r="3.2" fill="#F4FF90"/>
      </g>
      {''.join(eq_bars)}
    '''
    musely_css = (
        ".mu-spin { transform-origin: 329px 66px; animation: muRotate 9s linear infinite; }\n"
        ".mu-eq { animation: muBounce 1.7s ease-in-out infinite; }\n"
        "@keyframes muRotate { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }\n"
        "@keyframes muBounce { 0%, 100% { transform: scaleY(0.38); opacity: 0.72; } 50% { transform: scaleY(1.04); opacity: 1; } }"
    )
    musely_svg = render_studio_card(
        theme=theme,
        card_id="mu",
        title="Musely",
        line1="Material 3 Android music player.",
        line2="Offline-first playback with Media3.",
        chips=[("Kotlin", 50), ("Compose", 64), ("Media3", 56)],
        footer_meta=repo_meta_line(stats, "musely", "v4.0.0 · 6 releases"),
        accent=musely_accent,
        accent_soft=musely_soft,
        icon_bg="#181330",
        icon_svg=musely_icon,
        stage_svg=musely_stage,
        extra_defs="",
        extra_css=musely_css,
        aria="Musely — Clean Material 3 Android music player built with Kotlin and Jetpack Compose",
    )

    # 2. Computer-Auto — M3 Lavender (#D0BCFF) + Sky Cyan (#7DD3FC)
    ca_accent = "#A78BFA" if is_dark else "#4F46E5"
    ca_soft = "#7DD3FC" if is_dark else "#0284C7"
    ca_icon = (
        '<rect x="2" y="3.5" width="12" height="9" rx="3" fill="none" stroke="#D0BCFF" stroke-width="1.4"/>'
        '<circle cx="5.8" cy="8" r="1.4" fill="#7DD3FC"/>'
        '<circle cx="10.2" cy="8" r="1.4" fill="#7DD3FC"/>'
    )
    ca_bars = []
    for i, h in enumerate([8, 16, 22, 12, 18, 10, 14]):
        x = 295 + i * 11
        col = "#7DD3FC" if i % 2 == 0 else "#D0BCFF"
        ca_bars.append(
            f'<rect x="{x}" y="{134 - h}" width="5" height="{h}" rx="2.5" fill="{col}" '
            f'class="ca-bar" style="transform-origin:{x + 2.5}px 134px;animation-delay:{-0.22 * i:.2f}s"/>'
        )
    ca_stage = f'''
      <circle cx="329" cy="65" r="36" fill="none" stroke="#D0BCFF" stroke-opacity="0.16" stroke-width="1" stroke-dasharray="4 6"/>
      <g class="ca-float">
        <line x1="329" y1="36" x2="329" y2="45" stroke="#D0BCFF" stroke-width="2" stroke-linecap="round"/>
        <circle cx="329" cy="34" r="3.2" fill="#7DD3FC"/>
        <rect x="301" y="46" width="56" height="39" rx="14" fill="#18192A" stroke="#D0BCFF" stroke-width="1.6"/>
        <rect x="309" y="54" width="40" height="22" rx="8" fill="#090D16" stroke="#7DD3FC" stroke-opacity="0.45" stroke-width="1"/>
        <g class="ca-eyes">
          <rect x="317" y="61" width="7" height="8" rx="3.5" fill="#7DD3FC"/>
          <rect x="334" y="61" width="7" height="8" rx="3.5" fill="#7DD3FC"/>
        </g>
        <path d="M 322 79 Q 329 83, 336 79" fill="none" stroke="#D0BCFF" stroke-width="1.3" stroke-linecap="round" opacity="0.7"/>
      </g>
      {''.join(ca_bars)}
    '''
    ca_css = (
        ".ca-float { animation: caBob 3.8s ease-in-out infinite; }\n"
        ".ca-eyes { transform-origin: 329px 65px; animation: caBlink 4.6s ease-in-out infinite; }\n"
        ".ca-bar { animation: caSpec 1.6s ease-in-out infinite; }\n"
        "@keyframes caBob { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-5px); } }\n"
        "@keyframes caBlink { 0%, 44%, 52%, 100% { transform: scaleY(1); } 48% { transform: scaleY(0.12); } }\n"
        "@keyframes caSpec { 0%, 100% { transform: scaleY(0.35); opacity: 0.7; } 50% { transform: scaleY(1.05); opacity: 1; } }"
    )
    ca_svg = render_studio_card(
        theme=theme,
        card_id="ca",
        title="Computer-Auto",
        line1="Windows voice and GUI agent.",
        line2="Offline Parakeet STT with Vision.",
        chips=[("Python", 52), ("Parakeet STT", 84), ("Vision", 50)],
        footer_meta=repo_meta_line(stats, "Computer-Auto", "v2.5.1 · 7 releases"),
        accent=ca_accent,
        accent_soft=ca_soft,
        icon_bg="#16182C",
        icon_svg=ca_icon,
        stage_svg=ca_stage,
        extra_defs="",
        extra_css=ca_css,
        aria="Computer-Auto — Local-first Windows voice and GUI automation agent",
    )

    # 3. Bright Rainbow — Coral (#F87171) + Amber (#FBBF24) + Indigo (#6366F1)
    br_accent = "#FBBF24" if is_dark else "#D97706"
    br_soft = "#F87171" if is_dark else "#DC2626"
    br_icon = (
        '<path d="M 2.5 12 A 5.5 5.5 0 0 1 13.5 12" fill="none" stroke="#F87171" stroke-width="1.8" stroke-linecap="round"/>'
        '<path d="M 4.5 12 A 3.5 3.5 0 0 1 11.5 12" fill="none" stroke="#FBBF24" stroke-width="1.7" stroke-linecap="round"/>'
        '<circle cx="8" cy="12" r="1.4" fill="#6366F1"/>'
    )
    br_defs = (
        '<path id="brArc" d="M 284 96 Q 316 26, 366 49"/>'
        '<path id="brKoiPath" d="M 278 126 Q 329 114, 380 128"/>'
    )
    br_stage = '''
      <!-- Slingshot Fork & Trajectory Arc -->
      <path d="M 284 106 V 96 M 284 96 L 279 88 M 284 96 L 289 88" fill="none" stroke="#94A3B8" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M 284 96 Q 316 26, 366 49" fill="none" stroke="#FBBF24" stroke-opacity="0.45" stroke-width="1.3" stroke-dasharray="3 4"/>

      <!-- 4 Effort Towers (Low -> Max) -->
      <rect x="303" y="90" width="12" height="18" rx="3" fill="#6366F1" opacity="0.88"/>
      <rect x="321" y="79" width="12" height="29" rx="3" fill="#8B5CF6" opacity="0.92"/>
      <rect x="339" y="66" width="12" height="42" rx="3" fill="#FBBF24" opacity="0.94"/>
      <rect x="357" y="52" width="14" height="56" rx="3.5" fill="#F87171" class="br-peak"/>
      <circle cx="364" cy="52" r="7" fill="none" stroke="#FBBF24" stroke-width="1.4" class="br-hit"/>

      <!-- Launching Ember Orb (SMIL hidden cleanly under prefers-reduced-motion) -->
      <g class="smil-motion">
        <circle r="4.2" fill="#FBBF24" stroke="#FFFBEB" stroke-width="1">
          <animateMotion dur="3.4s" begin="-1.3s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 0.78 0.35 1">
            <mpath href="#brArc"/>
          </animateMotion>
        </circle>
      </g>
      <g class="rm-static">
        <circle cx="322" cy="59" r="4.2" fill="#FBBF24" stroke="#FFFBEB" stroke-width="1"/>
      </g>

      <!-- Tiny Swimming Ink Koi Along Quiet Current -->
      <path d="M 278 126 Q 329 114, 380 128" fill="none" stroke="#6366F1" stroke-opacity="0.26" stroke-width="1.2"/>
      <g class="smil-motion">
        <g>
          <path d="M -5 0 C -2 -2.6, 2 -2.6, 5 0 C 2 2.6, -2 2.6, -5 0 Z M -5 0 L -8.2 -2.4 L -7.4 0 L -8.2 2.4 Z" fill="#F87171" opacity="0.9"/>
          <animateMotion dur="6.2s" begin="-2.6s" repeatCount="indefinite" rotate="auto">
            <mpath href="#brKoiPath"/>
          </animateMotion>
        </g>
      </g>
      <g class="rm-static">
        <g transform="translate(329, 120)">
          <path d="M -5 0 C -2 -2.6, 2 -2.6, 5 0 C 2 2.6, -2 2.6, -5 0 Z M -5 0 L -8.2 -2.4 L -7.4 0 L -8.2 2.4 Z" fill="#F87171" opacity="0.9"/>
        </g>
      </g>
    '''
    br_css = (
        ".br-peak { animation: brTowerHit 3.4s ease-out -1.3s infinite; }\n"
        ".br-hit { opacity: 0; transform-origin: 364px 52px; animation: brImpact 3.4s ease-out -1.3s infinite; }\n"
        "@keyframes brTowerHit { 0%, 84% { opacity: 0.86; } 96%, 100% { opacity: 1; } }\n"
        "@keyframes brImpact { 0%, 88% { transform: scale(0.5); opacity: 0; } 96% { transform: scale(1.2); opacity: 0.85; } 100% { transform: scale(1.7); opacity: 0; } }"
    )
    br_svg = render_studio_card(
        theme=theme,
        card_id="br",
        title="Bright Rainbow",
        line1="Slingshot effort slider and quota",
        line2="chips built for Antigravity.",
        chips=[("Node.js", 56), ("CDP Sidecar", 78), ("Plugin", 48)],
        footer_meta=repo_meta_line(stats, "bright-rainbow", "Antigravity Plugin"),
        accent=br_accent,
        accent_soft=br_soft,
        icon_bg="#1F1722",
        icon_svg=br_icon,
        stage_svg=br_stage,
        extra_defs=br_defs,
        extra_css=br_css,
        aria="Bright Rainbow — Slingshot effort slider and quota monitor plugin for Antigravity",
    )

    # 4. Cadence — Sage Teal (#7DD6C0) + Apricot (#FFB77C) + Lavender (#C6C0FF)
    cd_accent = "#7DD6C0" if is_dark else "#0F7A64"
    cd_soft = "#7DD6C0" if is_dark else "#0F7A64"
    cd_icon = (
        f'<g transform="translate(8,8) rotate(22) scale(0.019) translate(-512,-512)">'
        f'<path d="{CADENCE_LEAF_D}" fill="#7DD6C0"/>'
        f'</g>'
    )
    cd_defs = (
        '<linearGradient id="cdLeafG" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#7DD6C0"/>'
        '<stop offset="62%" stop-color="#FFB77C"/>'
        '<stop offset="100%" stop-color="#C6C0FF"/>'
        '</linearGradient>'
    )
    cd_stage = f'''
      <!-- Flowtime Concentric Timing Rings -->
      <circle cx="329" cy="81" r="44" fill="none" stroke="#C6C0FF" stroke-opacity="0.22" stroke-width="1.2"/>
      <circle cx="329" cy="81" r="44" fill="none" stroke="#FFB77C" stroke-width="2" stroke-linecap="round" stroke-dasharray="104 174" class="cd-ring"/>
      <circle cx="329" cy="81" r="33" fill="none" stroke="#7DD6C0" stroke-opacity="0.30" stroke-width="1" stroke-dasharray="4 6"/>
      <circle cx="329" cy="81" r="26" fill="#7DD6C0" opacity="0.14" class="cd-aura"/>

      <!-- Authentic Diagonal Cadence Leaf Breathing on 8s Cycle -->
      <g class="cd-leaf">
        <g transform="translate(329, 81) rotate(24) scale(0.088) translate(-512, -512)">
          <path d="{CADENCE_LEAF_D}" fill="url(#cdLeafG)"/>
          <path d="M 512 290 C 510 470, 514 630, 512 758" fill="none" stroke="#0C1018" stroke-opacity="0.45" stroke-width="20" stroke-linecap="round"/>
        </g>
      </g>
    '''
    cd_css = (
        ".cd-leaf { transform-origin: 329px 81px; animation: cdBreathe 8s ease-in-out infinite; }\n"
        ".cd-aura { transform-origin: 329px 81px; animation: cdAura 8s ease-in-out infinite; }\n"
        ".cd-ring { transform-origin: 329px 81px; animation: cdRing 16s linear infinite; }\n"
        "@keyframes cdBreathe { 0%, 100% { transform: scale(0.86); } 50% { transform: scale(1.08); } }\n"
        "@keyframes cdAura { 0%, 100% { transform: scale(0.75); opacity: 0.08; } 50% { transform: scale(1.38); opacity: 0.28; } }\n"
        "@keyframes cdRing { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }"
    )
    cd_svg = render_studio_card(
        theme=theme,
        card_id="cd",
        title="Cadence",
        line1="Seam-aware break reminders.",
        line2="Flowtime focus and verified rest.",
        chips=[("Tauri 2", 54), ("Rust", 44), ("TypeScript", 74)],
        footer_meta=repo_meta_line(stats, "cadence", "v0.1.2 · 3 releases"),
        accent=cd_accent,
        accent_soft=cd_soft,
        icon_bg="#102120",
        icon_svg=cd_icon,
        stage_svg=cd_stage,
        extra_defs=cd_defs,
        extra_css=cd_css,
        aria="Cadence — Seam-aware break reminders and Flowtime focus sessions built with Tauri and Rust",
    )

    return {
        "card-musely": musely_svg,
        "card-computer-auto": ca_svg,
        "card-bright-rainbow": br_svg,
        "card-cadence": cd_svg,
    }


def largest_remainder_percents(values: list[int]) -> list[int]:
    """Return integer percentages summing cleanly to 100 (or all 0 if sum is 0)."""
    total = sum(values)
    if total <= 0:
        return [0 for _ in values]
    exact = [(v / total) * 100.0 for v in values]
    floors = [int(math.floor(x)) for x in exact]
    remainder = 100 - sum(floors)
    order = sorted(range(len(values)), key=lambda i: -(exact[i] - floors[i]))
    for idx in order[:remainder]:
        floors[idx] += 1
    return floors


def render_river(theme: str, stats: dict[str, Any]) -> str:
    t = THEMES[theme]
    contribs = stats["contributions"]
    weeks = list(contribs.get("weeks") or [])
    total_c = fmt_int(contribs.get("total", 0))
    active_d = fmt_int(contribs.get("active_days", 0))
    peak_info = contribs.get("peak_day") or {"date": "", "count": 0}
    peak_cnt = int(peak_info.get("count") or 0)
    peak_date_str = fmt_short_date(str(peak_info.get("date") or ""))
    total_rels = fmt_int(stats["summary"]["pinned_releases"])

    # Chart bounding area (vertical budget guarantees peak pill NEVER touches KPIs or peak dot/beacon)
    x0, x1 = 34.0, 866.0
    baseline_y = 168.0
    max_up = 74.0
    min_up = 5.5

    if not weeks:
        weeks = [{"week_start": "", "total": 0, "max_day": 0} for _ in range(12)]
    elif len(weeks) == 1:
        weeks = [weeks[0], dict(weeks[0])]

    # Lightly smooth weekly values (0.18*prev + 0.64*curr + 0.18*next) so river flows organically
    raw_vals = [max(0, int(w.get("total") or 0)) for w in weeks]
    n_w = len(raw_vals)
    smooth_vals: list[float] = []
    for i, val in enumerate(raw_vals):
        prev_v = raw_vals[i - 1] if i > 0 else val
        next_v = raw_vals[i + 1] if i + 1 < n_w else val
        smooth_vals.append(0.18 * prev_v + 0.64 * val + 0.18 * next_v)

    max_s = max(smooth_vals) if smooth_vals else 0.0
    top_pts: list[tuple[float, float]] = []
    ref_pts: list[tuple[float, float]] = []

    for i, sv in enumerate(smooth_vals):
        frac_x = i / max(1, n_w - 1)
        px = x0 + frac_x * (x1 - x0)
        if max_s > 0:
            norm = math.pow(sv / max_s, 0.72)
        else:
            norm = 0.0
        amp = min_up + norm * (max_up - min_up)
        top_pts.append((px, baseline_y - amp))
        ref_pts.append((px, baseline_y + amp * 0.27))

    crest_d = catmull_rom_path(top_pts, tension=0.20)
    area_d = f"{crest_d} L {x1:.2f} {baseline_y:.2f} L {x0:.2f} {baseline_y:.2f} Z"
    ref_curve = catmull_rom_path(ref_pts, tension=0.20)
    ref_area_d = f"{ref_curve} L {x1:.2f} {baseline_y:.2f} L {x0:.2f} {baseline_y:.2f} Z"

    # Locate peak week strictly matching peak_day within [week_start, week_start + 7d), else max weekly total
    peak_idx = max(range(n_w), key=lambda i: raw_vals[i]) if max_s > 0 else n_w - 1
    peak_iso = str(peak_info.get("date") or "")
    if peak_iso and n_w > 0:
        try:
            peak_dt = datetime.strptime(peak_iso[:10], "%Y-%m-%d")
            for i, w in enumerate(weeks):
                ws = str(w.get("week_start") or "")
                if not ws:
                    continue
                try:
                    w_dt = datetime.strptime(ws[:10], "%Y-%m-%d")
                except ValueError:
                    continue
                if w_dt <= peak_dt < w_dt + timedelta(days=7):
                    peak_idx = i
                    break
        except ValueError:
            pass

    peak_x, peak_y = top_pts[peak_idx]
    peak_label = f"Peak · {peak_cnt}" + (f" ({peak_date_str})" if peak_date_str else "")
    pill_w = round(max(130.0, len(peak_label) * 6.3 + 24.0), 1)
    pill_h = 20.0
    pill_x = round(max(34.0, min(866.0 - pill_w, peak_x - pill_w / 2.0)), 1)
    # peak_y >= 94.0, so pill_y <= 56.0 -> pill bottom <= 76.0 -> always >= 18px above peak dot & >= 9px above beacon
    pill_y = round(max(54.0, peak_y - 38.0), 1)

    # Static reduced-motion spark positions directly on the computed curve
    s1_pt = top_pts[max(0, min(n_w - 1, int(n_w * 0.35)))]
    s2_pt = top_pts[max(0, min(n_w - 1, int(n_w * 0.72)))]

    # Month axis ticks derived from actual GraphQL week dates
    month_ticks: list[str] = []
    last_month = ""
    last_label_x = -999.0
    span_start = ""
    span_end = ""
    for i, w in enumerate(weeks):
        ws = str(w.get("week_start") or "")
        if not ws:
            continue
        try:
            dt = datetime.strptime(ws[:10], "%Y-%m-%d")
        except ValueError:
            continue
        if not span_start:
            span_start = dt.strftime("%b %Y").upper()
        span_end = dt.strftime("%b %Y").upper()
        mk = dt.strftime("%Y-%m")
        if mk != last_month:
            px = x0 + (i / max(1, n_w - 1)) * (x1 - x0)
            if px - last_label_x >= 62.0 and px <= 845.0:
                month_ticks.append(
                    f'<line x1="{px:.1f}" y1="78" x2="{px:.1f}" y2="190" stroke="{t["river_grid"]}" stroke-width="1"/>'
                    f'<text x="{px:.1f}" y="204" font-family="{FONT_MONO}" font-size="9.5" fill="{t["faint"]}">{dt.strftime("%b")}</text>'
                )
                last_label_x = px
            last_month = mk
    span_label = f"{span_start} — {span_end}" if (span_start and span_end) else "LAST 52 WEEKS"

    # Top 4 core languages across pinned repos (Rust, TypeScript, Python, Kotlin)
    core_order = [
        ("Rust", "#E88B5A" if theme == "dark" else "#C85A24"),
        ("TypeScript", "#38BDF8" if theme == "dark" else "#0284C7"),
        ("Python", "#F0C451" if theme == "dark" else "#B88114"),
        ("Kotlin", "#A78BFA" if theme == "dark" else "#6D28D9"),
    ]
    lang_map = {str(x["name"]): int(x["bytes"]) for x in (stats.get("languages") or [])}
    lang_items = [(name, lang_map.get(name, 0), col) for name, col in core_order if lang_map.get(name, 0) > 0]
    if not lang_items:
        for x in (stats.get("languages") or [])[:4]:
            lang_items.append((str(x["name"]), int(x["bytes"]), str(x.get("color") or t["cyan"])))
    total_lang_bytes = sum(b for _, b, _ in lang_items)

    bar_x = 34.0
    bar_w = 832.0
    bar_y = 218.0
    bar_segs: list[str] = []
    legend_svg: list[str] = []
    if total_lang_bytes > 0:
        percents = largest_remainder_percents([b for _, b, _ in lang_items])
        # Compute dynamic gap so legend NEVER reaches "AUTO-SYNCED DAILY" at x~755
        item_widths = [
            13.0 + len(lname) * 6.4 + len(f"{fmt_bytes(lbytes)} ({pct}%)") * 6.2
            for (lname, lbytes, _), pct in zip(lang_items, percents)
        ]
        avail_for_gaps = max(24.0, 710.0 - sum(item_widths))
        leg_gap = min(22.0, avail_for_gaps / max(1, len(lang_items) - 1))

        cur_x = bar_x
        leg_x = 34.0
        for idx, ((lname, lbytes, lcol), pct) in enumerate(zip(lang_items, percents)):
            seg_w = (lbytes / total_lang_bytes) * bar_w
            gap = 3.0 if idx < len(lang_items) - 1 else 0.0
            draw_w = max(4.0, seg_w - gap)
            bar_segs.append(
                f'<rect x="{cur_x:.1f}" y="{bar_y:.1f}" width="{draw_w:.1f}" height="7" rx="3.5" fill="{lcol}"/>'
            )
            cur_x += seg_w
            stat_txt = f"{fmt_bytes(lbytes)} ({pct}%)"
            legend_svg.append(
                f'<circle cx="{leg_x + 4:.1f}" cy="242" r="3.4" fill="{lcol}"/>'
                f'<text x="{leg_x + 13:.1f}" y="245.5">'
                f'<tspan font-family="{FONT_SANS}" font-size="11" font-weight="600" fill="{t["ink_soft"]}">{esc(lname)}</tspan>'
                f'<tspan dx="6" font-family="{FONT_MONO}" font-size="10.2" fill="{t["muted"]}">{esc(stat_txt)}</tspan>'
                f'</text>'
            )
            leg_x += item_widths[idx] + leg_gap
    else:
        bar_segs.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="7" rx="3.5" fill="{t["divider_line"]}"/>'
        )
        legend_svg.append(
            f'<text x="34" y="245.5" font-family="{FONT_MONO}" font-size="10.2" fill="{t["muted"]}">Pinned repository language breakdown pending</text>'
        )

    peak_callout_svg = ""
    if peak_cnt > 0:
        peak_callout_svg = f'''
      <line x1="{peak_x:.1f}" y1="{pill_y + pill_h:.1f}" x2="{peak_x:.1f}" y2="{baseline_y:.1f}" stroke="{t['gold']}" stroke-opacity="0.52" stroke-width="1" stroke-dasharray="3 3"/>
      <circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="9" fill="none" stroke="{t['gold']}" stroke-width="1.3" class="rv-beacon"/>
      <circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="3.8" fill="{t['gold']}" stroke="{t['bg0']}" stroke-width="1.4"/>
      <rect x="{pill_x:.1f}" y="{pill_y:.1f}" width="{pill_w:.1f}" height="{pill_h:.1f}" rx="10" fill="{t['surface']}" stroke="{t['gold_bd']}" stroke-width="1"/>
      <text x="{pill_x + pill_w / 2:.1f}" y="{pill_y + 13.5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.4" font-weight="700" fill="{t['gold']}">{esc(peak_label)}</text>
        '''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 264" width="900" height="264" role="img" aria-label="Live 52-week GitHub Contribution River: {esc(total_c)} contributions across {esc(active_d)} active days">
  <defs>
    <linearGradient id="rvBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="100%" stop-color="{t['bg1']}"/>
    </linearGradient>
    <linearGradient id="rvArea" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['violet']}" stop-opacity="{'0.22' if theme == 'dark' else '0.18'}"/>
      <stop offset="52%" stop-color="{t['cyan']}" stop-opacity="{'0.34' if theme == 'dark' else '0.26'}"/>
      <stop offset="82%" stop-color="{t['gold']}" stop-opacity="{'0.42' if theme == 'dark' else '0.32'}"/>
      <stop offset="100%" stop-color="{t['ember']}" stop-opacity="{'0.38' if theme == 'dark' else '0.28'}"/>
    </linearGradient>
    <linearGradient id="rvRef" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['violet']}" stop-opacity="0.06"/>
      <stop offset="58%" stop-color="{t['cyan']}" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="{t['gold']}" stop-opacity="0.16"/>
    </linearGradient>
    <linearGradient id="rvCrest" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['violet']}"/>
      <stop offset="48%" stop-color="{t['cyan']}"/>
      <stop offset="82%" stop-color="{t['gold']}"/>
      <stop offset="100%" stop-color="{t['ember']}"/>
    </linearGradient>
    <clipPath id="rvClip">
      <rect x="0.5" y="0.5" width="899" height="263" rx="16"/>
    </clipPath>
    <path id="rvCrestPath" d="{crest_d}"/>
  </defs>

  <style>
    .rv-sheen {{ stroke-dasharray: 160 840; animation: rvGlide 6.8s linear infinite; }}
    .rv-beacon {{ transform-origin: {peak_x:.1f}px {peak_y:.1f}px; animation: rvPulse 2.8s ease-out infinite; }}
    @keyframes rvGlide {{ from {{ stroke-dashoffset: 1000; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes rvPulse {{ 0% {{ transform: scale(0.7); opacity: 0.85; }} 100% {{ transform: scale(1.9); opacity: 0; }} }}
    {REDUCED_MOTION_CSS}
  </style>

  <g clip-path="url(#rvClip)">
    <rect width="900" height="264" fill="url(#rvBg)"/>
    <line x1="24" y1="1.2" x2="876" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>

    <!-- Header Row -->
    <circle cx="38" cy="27" r="3.5" fill="{t['cyan']}"/>
    <text x="50" y="30.5" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.4" fill="{t['ink_soft']}">52-WEEK ACTIVITY FLOW</text>
    <text x="50" y="45.5" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1.1" fill="{t['faint']}">{esc(span_label)}</text>

    <!-- 4 Live KPI Callouts -->
    <g transform="translate(476, 16)">
      <text x="0" y="16" font-family="{FONT_MONO}" font-size="17" font-weight="700" fill="{t['ink']}">{esc(total_c)}</text>
      <text x="0" y="30" font-family="{FONT_SANS}" font-size="10.2" fill="{t['muted']}">contributions</text>

      <text x="112" y="16" font-family="{FONT_MONO}" font-size="17" font-weight="700" fill="{t['cyan']}">{esc(active_d)}</text>
      <text x="112" y="30" font-family="{FONT_SANS}" font-size="10.2" fill="{t['muted']}">active days</text>

      <text x="218" y="16" font-family="{FONT_MONO}" font-size="17" font-weight="700" fill="{t['gold']}">{esc(peak_cnt)}</text>
      <text x="218" y="30" font-family="{FONT_SANS}" font-size="10.2" fill="{t['muted']}">best day</text>

      <text x="308" y="16" font-family="{FONT_MONO}" font-size="17" font-weight="700" fill="{t['ember']}">{esc(total_rels)}</text>
      <text x="308" y="30" font-family="{FONT_SANS}" font-size="10.2" fill="{t['muted']}">releases</text>
    </g>

    <!-- Subtle Vertical Month Grid & Labels -->
    {''.join(month_ticks)}

    <!-- Waterline -->
    <line x1="34" y1="{baseline_y:.1f}" x2="866" y2="{baseline_y:.1f}" stroke="{t['divider_line']}" stroke-width="1"/>

    <!-- Mirrored Under-Water Reflection + Main Streamgraph Area -->
    <path d="{ref_area_d}" fill="url(#rvRef)"/>
    <path d="{area_d}" fill="url(#rvArea)"/>

    <!-- Crest Curve + Gliding Current Sheen -->
    <path d="{crest_d}" fill="none" stroke="url(#rvCrest)" stroke-width="2.2" stroke-linecap="round"/>
    <path d="{crest_d}" pathLength="1000" fill="none" stroke="#FFFFFF" stroke-opacity="{'0.72' if theme == 'dark' else '0.58'}" stroke-width="2.4" stroke-linecap="round" class="rv-sheen"/>

    <!-- Drifting River Light Sparks Along Actual Weekly Curve -->
    <g class="smil-motion">
      <circle r="2.6" fill="{t['gold_soft']}" opacity="0.92">
        <animateMotion dur="8.4s" repeatCount="indefinite">
          <mpath href="#rvCrestPath"/>
        </animateMotion>
      </circle>
      <circle r="2.1" fill="{t['cyan']}" opacity="0.86">
        <animateMotion dur="11.2s" begin="-4.5s" repeatCount="indefinite">
          <mpath href="#rvCrestPath"/>
        </animateMotion>
      </circle>
    </g>
    <g class="rm-static">
      <circle cx="{s1_pt[0]:.1f}" cy="{s1_pt[1]:.1f}" r="2.3" fill="{t['cyan']}" opacity="0.88"/>
      <circle cx="{s2_pt[0]:.1f}" cy="{s2_pt[1]:.1f}" r="2.6" fill="{t['gold_soft']}" opacity="0.92"/>
    </g>

    {peak_callout_svg}

    <!-- Bottom Pinned-Repo Language Spectrum Bar -->
    {''.join(bar_segs)}
    {''.join(legend_svg)}
    <text x="866" y="245.5" text-anchor="end" font-family="{FONT_MONO}" font-size="9.2" fill="{t['faint']}">AUTO-SYNCED DAILY</text>
  </g>

  <rect x="0.5" y="0.5" width="899" height="263" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_stack(theme: str) -> str:
    t = THEMES[theme]
    pillars = [
        (
            24,
            "DESKTOP & MOBILE",
            t["ember"],
            [("Rust", 62), ("Tauri 2", 78), ("Kotlin", 74)],
            [("Jetpack Compose", 132), ("Cross-Platform", 104)],
        ),
        (
            317,
            "WEB & PRODUCT",
            t["cyan"],
            [("TypeScript", 94), ("React", 64), ("Next.js", 70)],
            [("Astro", 68), ("Tailwind CSS", 108)],
        ),
        (
            610,
            "LOCAL AI & AUTOMATION",
            t["gold"],
            [("Python", 68), ("whisper.cpp", 96), ("ONNX", 62)],
            [("llama.cpp", 88), ("AI Coding Agents", 132)],
        ),
    ]

    cols_svg: list[str] = []
    for idx, (px, heading, accent, row1, row2) in enumerate(pillars):
        r1 = render_chips(row1, start_x=px + 14, y=54, t=t, height=26, font_size=11.4, gap=6)
        r2 = render_chips(row2, start_x=px + 14, y=88, t=t, height=26, font_size=11.4, gap=6)
        cols_svg.append(
            f'''
      <rect x="{px}" y="16" width="266" height="114" rx="12" fill="{t['surface']}" stroke="{t['border_soft']}" stroke-width="1"/>
      <rect x="{px + 14}" y="16" width="58" height="2.6" rx="1.3" fill="{accent}"/>
      <circle cx="{px + 20}" cy="37" r="3.2" fill="{accent}" class="st-dot" style="animation-delay:{idx * 0.9:.1f}s"/>
      <text x="{px + 31}" y="40.5" font-family="{FONT_MONO}" font-size="10.6" font-weight="700" letter-spacing="1.2" fill="{t['muted']}">{esc(heading)}</text>
      {r1}
      {r2}'''
        )

    st_wave = "M -10 147 C 180 138, 360 154, 540 145 C 710 137, 810 151, 910 144"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 162" width="900" height="162" role="img" aria-label="Core Stack: Desktop and Mobile, Web and Product, Local AI and Automation">
  <defs>
    <linearGradient id="stBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="100%" stop-color="{t['bg1']}"/>
    </linearGradient>
    <linearGradient id="stThread" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['ember']}"/>
      <stop offset="50%" stop-color="{t['cyan']}"/>
      <stop offset="100%" stop-color="{t['gold']}"/>
    </linearGradient>
    <clipPath id="stClip">
      <rect x="0.5" y="0.5" width="899" height="161" rx="16"/>
    </clipPath>
  </defs>
  <style>
    .st-flow {{ stroke-dasharray: 180 820; animation: stGlide 6.5s linear infinite; }}
    .st-dot {{ animation: stPulse 3.2s ease-in-out infinite; }}
    @keyframes stGlide {{ from {{ stroke-dashoffset: 1000; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes stPulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.45; }} }}
    {REDUCED_MOTION_CSS}
  </style>

  <g clip-path="url(#stClip)">
    <rect width="900" height="162" fill="url(#stBg)"/>
    <line x1="24" y1="1.2" x2="876" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>
    <!-- Subtle Flowing River Current Connecting the Three Pillars -->
    <path d="{st_wave}" fill="none" stroke="{t['divider_line']}" stroke-width="1.2"/>
    <path d="{st_wave}" pathLength="1000" fill="none" stroke="url(#stThread)" stroke-width="2.1" stroke-linecap="round" class="st-flow"/>
    {''.join(cols_svg)}
  </g>
  <rect x="0.5" y="0.5" width="899" height="161" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_footer(theme: str, glyphs: dict[str, Any]) -> str:
    t = THEMES[theme]
    hl = glyphs["footer_headline"]
    sig = glyphs["footer_sig"]

    wave1 = "M -10 144 C 180 128, 340 156, 520 140 C 680 126, 790 150, 910 136"
    wave2 = "M -10 152 C 190 138, 355 162, 530 148 C 690 136, 800 156, 910 146"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 164" width="900" height="164" role="img" aria-label="Need a custom website, desktop app, or AI automation? Work with me at zaidhossain.com">
  <defs>
    <linearGradient id="ftBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg0']}"/>
      <stop offset="100%" stop-color="{t['bg1']}"/>
    </linearGradient>
    <radialGradient id="ftGlow" cx="84%" cy="38%" r="48%">
      <stop offset="0%" stop-color="{t['gold']}" stop-opacity="{'0.14' if theme == 'dark' else '0.11'}"/>
      <stop offset="100%" stop-color="{t['gold']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ftWave" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['violet']}" stop-opacity="0.32"/>
      <stop offset="48%" stop-color="{t['cyan']}" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="{t['gold']}" stop-opacity="0.85"/>
    </linearGradient>
    <clipPath id="ftClip">
      <rect x="0.5" y="0.5" width="899" height="163" rx="16"/>
    </clipPath>
  </defs>

  <style>
    .ft-flow {{ stroke-dasharray: 200 800; animation: ftGlide 8.5s linear infinite; }}
    .ft-cta-gleam {{ stroke-dasharray: 90 510; animation: ftGleam 5.2s linear infinite; }}
    @keyframes ftGlide {{ from {{ stroke-dashoffset: 1000; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes ftGleam {{ from {{ stroke-dashoffset: 600; }} to {{ stroke-dashoffset: 0; }} }}
    {REDUCED_MOTION_CSS}
  </style>

  <g clip-path="url(#ftClip)">
    <rect width="900" height="164" fill="url(#ftBg)"/>
    <rect width="900" height="164" fill="url(#ftGlow)"/>
    <line x1="24" y1="1.2" x2="876" y2="1.2" stroke="{t['specular']}" stroke-width="1"/>

    <!-- Quiet River Ripples Along Footer Harbor -->
    <path d="{wave1}" fill="none" stroke="{t['divider_line']}" stroke-width="1.3"/>
    <path d="{wave2}" fill="none" stroke="{t['divider_line']}" stroke-width="1" opacity="0.7"/>
    <path d="{wave1}" pathLength="1000" fill="none" stroke="url(#ftWave)" stroke-width="2" stroke-linecap="round" class="ft-flow"/>

    <!-- Left Editorial Offer -->
    <circle cx="42" cy="34" r="3" fill="{t['gold']}"/>
    <text x="53" y="37.5" font-family="{FONT_MONO}" font-size="10.2" font-weight="600" letter-spacing="1.5" fill="{t['muted']}">WORK WITH ME</text>

    <path d="{hl['d']}" transform="translate(38, 52)" fill="{t['ink']}"/>

    <text x="38" y="103" font-family="{FONT_SANS}" font-size="13.2" fill="{t['muted']}">Plain words, fixed price agreed upfront, handed over working. You keep the code.</text>

    <!-- Right Gold-Framed CTA Pill (pathLength=600 prevents corner loop seam jump) -->
    <rect x="614" y="42" width="250" height="44" rx="22" fill="{t['cta_bg']}" stroke="{t['gold_bd']}" stroke-width="1.2"/>
    <rect x="614" y="42" width="250" height="44" rx="22" pathLength="600" fill="none" stroke="{t['gold']}" stroke-width="1.8" class="ft-cta-gleam"/>
    <text x="739" y="68.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="12.2" font-weight="600" fill="{t['cta_txt']}">Work with me at zaidhossain.com →</text>

    <!-- Quiet Outlined Brush Signature -->
    <g transform="translate(706, 98) scale(0.92)" opacity="0.82">
      <path d="{sig['d']}" fill="{t['gold']}"/>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="899" height="163" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def generate_all(stats: dict[str, Any], glyphs: dict[str, Any], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    def write_svg(filename: str, content: str) -> None:
        p = out_dir / filename
        p.write_text(content.strip() + "\n", encoding="utf-8")
        written.append(p)

    for theme in ("dark", "light"):
        write_svg(f"hero-{theme}.svg", render_hero(theme, stats, glyphs))

        for name, svg in render_all_docks(theme).items():
            write_svg(f"{name}-{theme}.svg", svg)

        write_svg(
            f"divider-flagship-{theme}.svg",
            render_divider(theme, "sec_flagship", "01 · SHIPPED CROSS-PLATFORM", "ember", "gold", glyphs),
        )
        write_svg(f"card-silent-voice-{theme}.svg", render_silent_voice(theme, stats))
        write_svg(f"card-skyshot-{theme}.svg", render_skyshot(theme, stats))

        write_svg(
            f"divider-studio-{theme}.svg",
            render_divider(theme, "sec_studio", "02 · TOOLS & EXPERIMENTS", "violet", "cyan", glyphs),
        )
        for name, svg in render_studio_cards(theme, stats).items():
            write_svg(f"{name}-{theme}.svg", svg)

        write_svg(
            f"divider-river-{theme}.svg",
            render_divider(theme, "sec_river", "03 · LIVE GITHUB FLOW", "cyan", "gold", glyphs),
        )
        write_svg(f"river-{theme}.svg", render_river(theme, stats))

        write_svg(
            f"divider-stack-{theme}.svg",
            render_divider(theme, "sec_stack", "04 · DAILY CRAFT", "gold", "sage", glyphs),
        )
        write_svg(f"stack-{theme}.svg", render_stack(theme))

        write_svg(f"footer-{theme}.svg", render_footer(theme, glyphs))

    return written


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate all GitHub profile SVGs.")
    parser.add_argument("--stats", type=Path, default=repo_root / "scripts" / "stats.json")
    parser.add_argument("--glyphs", type=Path, default=repo_root / "scripts" / "glyphs.json")
    parser.add_argument("--out-dir", type=Path, default=repo_root / "assets")
    args = parser.parse_args()

    stats = json.loads(args.stats.read_text(encoding="utf-8"))
    glyphs = json.loads(args.glyphs.read_text(encoding="utf-8"))
    files = generate_all(stats, glyphs, args.out_dir)
    total_kb = sum(p.stat().st_size for p in files) / 1024.0
    print(f"Generated {len(files)} SVGs in {args.out_dir} ({total_kb:.1f} KB total).")


if __name__ == "__main__":
    main()
