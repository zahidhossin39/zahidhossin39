#!/usr/bin/env python3
"""Extract native SVG <path> outlines from verified local .ttf fonts using fontTools.

Outputs scripts/glyphs.json so generate_assets.py runs with Python 3 stdlib only
(zero external font fetches or pip installs required in GitHub Actions).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont


def get_kern_pair(font: TTFont, left: str, right: str) -> int:
    """Return kerning adjustment in font units from kern or GPOS PairPos tables."""
    if "kern" in font:
        for table in font["kern"].kernTables:
            if hasattr(table, "kernTable"):
                val = table.kernTable.get((left, right))
                if val is not None:
                    return int(val)

    if "GPOS" in font:
        gpos = font["GPOS"].table
        if gpos and gpos.LookupList:
            for lookup in gpos.LookupList.Lookup:
                if lookup.LookupType != 2:  # PairPos
                    continue
                for sub in lookup.SubTable:
                    cov = sub.Coverage.glyphs
                    if left not in cov:
                        continue
                    if sub.Format == 1:
                        idx = cov.index(left)
                        pair_set = sub.PairSet[idx]
                        for pvr in pair_set.PairValueRecord:
                            if pvr.SecondGlyph == right:
                                if pvr.Value1 and getattr(pvr.Value1, "XAdvance", None):
                                    return int(pvr.Value1.XAdvance)
                    elif sub.Format == 2:
                        c1 = sub.ClassDef1.classDefs.get(left, 0)
                        c2 = sub.ClassDef2.classDefs.get(right, 0)
                        try:
                            rec = sub.Class1Record[c1].Class2Record[c2]
                            if rec.Value1 and getattr(rec.Value1, "XAdvance", None):
                                return int(rec.Value1.XAdvance)
                        except (IndexError, AttributeError):
                            pass
    return 0


def round_path_decimals(path_str: str, precision: int = 2) -> str:
    """Compact floating point numbers inside an SVG path string."""

    def repl(match: re.Match[str]) -> str:
        val = float(match.group(0))
        if abs(val) < 1e-9:
            return "0"
        s = f"{val:.{precision}f}".rstrip("0").rstrip(".")
        return "0" if s == "-0" else s

    return re.sub(r"-?\d+\.\d+", repl, path_str)


def outline_text(
    font_path: Path,
    text: str,
    font_size: float,
    letter_spacing: float = 0.0,
) -> dict[str, object]:
    """Convert a string into a single normalized SVG path (origin at visual top-left)."""
    font = TTFont(str(font_path))
    upem = font["head"].unitsPerEm
    scale = font_size / float(upem)
    cmap = font.getBestCmap()
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"].metrics

    glyphs: list[str] = []
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None:
            raise ValueError(f"Missing glyph for {ch!r} (U+{ord(ch):04X}) in {font_path.name}")
        glyphs.append(gname)

    positions: list[tuple[str, float]] = []
    cursor_x = 0.0
    extra_units = letter_spacing / scale if scale else 0.0
    for i, gname in enumerate(glyphs):
        if i > 0:
            cursor_x += get_kern_pair(font, glyphs[i - 1], gname)
        positions.append((gname, cursor_x))
        adv_width, _lsb = hmtx[gname]
        cursor_x += adv_width + extra_units

    bpen = BoundsPen(glyph_set)
    for gname, gx in positions:
        tpen = TransformPen(bpen, (scale, 0, 0, -scale, gx * scale, 0))
        glyph_set[gname].draw(tpen)

    if bpen.bounds is None:
        return {"text": text, "d": "", "width": 0.0, "height": 0.0, "baseline": 0.0}

    xmin, ymin, xmax, ymax = bpen.bounds
    width = round(xmax - xmin, 2)
    height = round(ymax - ymin, 2)
    baseline = round(-ymin, 2)

    spen = SVGPathPen(glyph_set)
    for gname, gx in positions:
        tpen = TransformPen(spen, (scale, 0, 0, -scale, gx * scale - xmin, -ymin))
        glyph_set[gname].draw(tpen)

    d = round_path_decimals(spen.getCommands(), precision=2)
    return {
        "text": text,
        "font": font_path.stem,
        "size": font_size,
        "d": d,
        "width": width,
        "height": height,
        "baseline": baseline,
    }


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    fonts_dir = Path(
        os.environ.get(
            "PROFILE_FONTS_DIR",
            str(repo_root.parent / "fonts"),
        )
    )
    out_path = repo_root / "scripts" / "glyphs.json"

    serif_reg = fonts_dir / "InstrumentSerif-Regular.ttf"
    serif_ita = fonts_dir / "InstrumentSerif-Italic.ttf"
    brush_reg = fonts_dir / "NanumBrushScript-Regular.ttf"

    for p in (serif_reg, serif_ita, brush_reg):
        if not p.exists():
            print(f"ERROR: Missing font file: {p}", file=sys.stderr)
            sys.exit(1)

    specs = {
        "hero_name": (serif_reg, "Zaid Hossain", 62.0, -0.4),
        "hero_sig": (brush_reg, "1% better, every day.", 33.0, 0.2),
        "hero_site_sig": (brush_reg, "zaidhossain.com", 21.0, 0.3),
        "sec_flagship": (serif_reg, "Flagship Products", 27.0, 0.0),
        "sec_studio": (serif_reg, "Studio Builds", 27.0, 0.0),
        "sec_river": (serif_reg, "Contribution River", 27.0, 0.0),
        "sec_stack": (serif_reg, "Core Stack", 27.0, 0.0),
        "footer_headline": (serif_reg, "Need a custom website, desktop app, or AI automation?", 29.0, -0.15),
        "footer_sig": (brush_reg, "1% better, every day.", 24.0, 0.2),
    }

    result: dict[str, object] = {}
    for key, (fpath, text, size, tracking) in specs.items():
        entry = outline_text(fpath, text, size, tracking)
        result[key] = entry
        print(
            f"{key:18s} -> {entry['width']:6.1f} x {entry['height']:5.1f}  "
            f"(baseline {entry['baseline']:4.1f}, path {len(str(entry['d'])):5d} chars)"
        )

    out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
