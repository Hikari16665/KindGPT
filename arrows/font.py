"""Four fixed COLR v0 arrows. Only the cmap and family ID vary by deployment."""

from io import BytesIO

LANGUAGE = "zh"


def tr(zh, en):
    return en if LANGUAGE == "en" else zh


ARROWS = (
    ("green_up", "明显改善", "↑", "#31D87B"),
    ("blue_up", "轻微改善", "↑", "#4DA6FF"),
    ("red_down", "严重退步", "↓", "#FF5555"),
    ("yellow_down", "轻微退步", "↓", "#FACC15"),
)

# 1000 units/em, baseline at 0. Mirror about the middle of the line box.
UP = [
    (400, 755),
    (747, 405),
    (639, 297),
    (478, 461),
    (478, -45),
    (322, -45),
    (322, 461),
    (161, 297),
    (53, 405),
]


def shape(up):
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    pen = TTGlyphPen(None)
    pts = UP if up else [(x, 710 - y) for x, y in reversed(UP)]
    pen.moveTo(pts[0])
    for point in pts[1:]:
        pen.lineTo(point)
    pen.closePath()
    return pen.glyph()


def make_font(codes, family):
    from fontTools.fontBuilder import FontBuilder, buildCmapSubTable
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont

    names = [a[0] for a in ARROWS]
    layers = ["up", "down"]
    fb = FontBuilder(1000, isTTF=True)
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = 3786912000
    fb.setupGlyphOrder([".notdef"] + names + layers)
    mapping = dict(zip(codes, names))
    fb.setupCharacterMap(mapping)
    if max(codes) > 0xFFFF:
        fb.font["cmap"].tables.append(buildCmapSubTable(mapping, 12, 0, 4))
    glyphs = {
        ".notdef": TTGlyphPen(None).glyph(),
        "up": shape(True),
        "down": shape(False),
    }
    colors = {}
    for i, (name, _, direction, _) in enumerate(ARROWS):
        layer = "up" if direction == "↑" else "down"
        # Also supply a monochrome outline for readers without color support.
        pen = TTGlyphPen(glyphs)
        pen.addComponent(layer, (1, 0, 0, 1, 0, 0))
        glyphs[name] = pen.glyph()
        colors[name] = [(layer, i)]
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (800, 0 if n == ".notdef" else 53) for n in glyphs})
    fb.setupHorizontalHeader(ascent=820, descent=-180)
    fb.setupNameTable(
        {
            "familyName": family,
            "styleName": "Regular",
            "fullName": family,
            "uniqueFontIdentifier": family + "-1",
            "psName": family.replace(" ", ""),
            "version": "Version 1.0",
        },
        mac=False,
    )
    fb.setupOS2(
        sTypoAscender=820,
        sTypoDescender=-180,
        usWinAscent=820,
        usWinDescent=180,
        usWeightClass=400,
        fsSelection=64,
    )
    fb.setupPost(keepGlyphNames=False)
    fb.setupCPAL(
        [[tuple(v / 255 for v in bytes.fromhex(c[1:])) + (1.0,) for *_, c in ARROWS]]
    )
    fb.setupCOLR(colors, version=0)
    out = BytesIO()
    fb.save(out)
    with TTFont(BytesIO(out.getvalue())) as check:
        if set(check.getBestCmap()) != set(codes):
            raise ValueError(
                tr(
                    "生成的字体映射与选定编号不一致",
                    "The generated font mapping does not match the selected codes.",
                )
            )
    return out.getvalue()
