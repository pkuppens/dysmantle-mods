"""Draw the preview icons: my-mods/weak-monsters/preview.jpg and my-mods/level-up-faster/preview.jpg.

Usage: uv run --with pillow python tools/make_preview_icons.py

Spec (same as the .github issue template): JPEG, 400x400 px, square, one simple pictogram, no personal data,
original work. weak-monsters = a monster shrinking inside its old outline; level-up-faster = a figure
growing with "XP+" and an up arrow.
"""

from PIL import Image, ImageDraw, ImageFont

from modlib import MODS

SIZE = 400
FONT = "C:/Windows/Fonts/arialbd.ttf"


def font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default(size)


def gradient(top: tuple, bottom: tuple) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE))
    d = ImageDraw.Draw(img)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        d.line(
            [(0, y), (SIZE, y)],
            fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)),
        )
    return img


def monster(
    d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, body, outline, dashed=False
) -> None:
    """Blob monster with horns, two eyes and fangs, centre (cx, cy), scale s (1 = 200 px wide)."""

    def p(x, y):
        return (cx + x * s, cy + y * s)

    def box(x0, y0, x1, y1):
        return [p(x0, y0), p(x1, y1)]

    if dashed:  # ghost of the vanilla size: dashed ellipse outline
        import math

        for a in range(0, 360, 12):
            r0, r1 = math.radians(a), math.radians(a + 6)
            pts = [p(100 * math.cos(r), 90 * math.sin(r) + 10) for r in (r0, r1)]
            d.line(pts, fill=outline, width=4)
        return
    d.polygon([p(-70, -55), p(-45, -110), p(-25, -60)], fill=outline)  # horns
    d.polygon([p(70, -55), p(45, -110), p(25, -60)], fill=outline)
    d.ellipse(
        box(-100, -80, 100, 100), fill=body, outline=outline, width=max(2, round(5 * s))
    )
    for ex in (-38, 38):  # eyes
        d.ellipse(
            box(ex - 22, -35, ex + 22, 9),
            fill="white",
            outline=outline,
            width=max(2, round(3 * s)),
        )
        d.ellipse(box(ex - 8, -20, ex + 8, -4), fill=outline)
    d.polygon([p(-45, 45), p(45, 45), p(0, 78)], fill="white", outline=outline)  # mouth
    for fx in (-22, 22):  # fangs
        d.polygon([p(fx - 9, 45), p(fx + 9, 45), p(fx, 66)], fill=outline)


def arrow(d, start, end, color, width=10) -> None:
    import math

    d.line([start, end], fill=color, width=width)
    ang = math.atan2(end[1] - start[1], end[0] - start[0])
    for da in (math.radians(150), math.radians(-150)):
        d.line(
            [end, (end[0] + 30 * math.cos(ang + da), end[1] + 30 * math.sin(ang + da))],
            fill=color,
            width=width,
        )


def weak_monsters() -> Image.Image:
    img = gradient((170, 205, 160), (225, 240, 215))
    d = ImageDraw.Draw(img)
    monster(d, 200, 210, 1.5, None, (70, 100, 70), dashed=True)  # old size, ghost
    monster(d, 200, 235, 0.8, (120, 190, 110), (40, 70, 40))  # new, smaller
    for sx, sy, ex, ey in (
        (55, 70, 105, 120),
        (345, 70, 295, 120),
        (55, 345, 105, 295),
        (345, 345, 295, 295),
    ):
        arrow(
            d, (sx, sy), (ex, ey), (200, 40, 40)
        )  # arrows pointing inward = shrinking
    return img


def figure(d: ImageDraw.ImageDraw, x: int, base: int, s: float, color) -> None:
    """Simple person: head + rounded body, feet at y=base, centre x, scale s (1 = 100 px tall)."""
    d.ellipse([x - 14 * s, base - 100 * s, x + 14 * s, base - 72 * s], fill=color)
    d.rounded_rectangle(
        [x - 24 * s, base - 66 * s, x + 24 * s, base], radius=14 * s, fill=color
    )


def level_up_faster() -> Image.Image:
    img = gradient((240, 210, 130), (250, 240, 200))
    d = ImageDraw.Draw(img)
    figure(d, 95, 340, 1.0, (190, 170, 120))  # small = before (pale)
    figure(d, 215, 340, 2.2, (60, 60, 90))  # big = after
    arrow(d, (335, 330), (335, 215), (40, 150, 60), width=16)  # up arrow
    d.text((250, 70), "XP+", font=font(100), fill=(40, 120, 50), anchor="mm")
    return img


if __name__ == "__main__":
    for mod, img in (
        ("weak-monsters", weak_monsters()),
        ("level-up-faster", level_up_faster()),
    ):
        assert img.size == (SIZE, SIZE)
        img.save(MODS / mod / "preview.jpg", "JPEG", quality=90)
        print(f"{mod}/preview.jpg written")
