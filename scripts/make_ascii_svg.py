"""Generate a monochrome ASCII portrait with a row-by-row typing animation."""

import argparse
from html import escape
from itertools import groupby
from pathlib import Path

from PIL import Image, ImageOps

from svg import MONO, frame, header

ROOT = Path(__file__).resolve().parents[1]
RAMP = " .,:;iloxX#%@"
TONE_OPACITY = (0, 0.18, 0.31, 0.48, 0.66, 0.85, 1)
GLYPH_OPACITY = {glyph: TONE_OPACITY[(index + 1) // 2] for index, glyph in enumerate(RAMP)}
WIDTH, HEIGHT = 422, 416
COLUMNS, ROWS = 140, 90
CELL_WIDTH, LINE_HEIGHT = 2.5, 3.55
LEFT = (WIDTH - COLUMNS * CELL_WIDTH) / 2
TOP = 49


def ascii_rows(source: Path, crop_bottom: float) -> list[str]:
    with Image.open(source) as photo:
        # Fit at display proportions before sampling the taller character grid.
        bottom = max(1, round(photo.height * crop_bottom))
        cropped = photo.crop((0, 0, photo.width, bottom))
        gray = cropped.convert("L")
        if "A" in cropped.getbands():
            alpha = cropped.getchannel("A")
            bounds = alpha.point(lambda value: 255 if value >= 128 else 0).getbbox()
            # Lift the shadows so facial details remain visible on the dark terminal.
            tones = gray.point(lambda value: round(255 * (value / 255) ** 0.75))
            portrait = Image.composite(tones, Image.new("L", tones.size), alpha)
        else:
            # Older prepared portraits have a white background and inverted glyph density.
            bounds = gray.point(lambda value: 255 if value < 235 else 0).getbbox()
            portrait = ImageOps.invert(gray)
    if not bounds:
        raise ValueError("The portrait crop contains no visible pixels")
    portrait = ImageOps.expand(portrait.crop(bounds), border=10, fill=0)
    size = (round(COLUMNS * CELL_WIDTH * 2), round(ROWS * LINE_HEIGHT * 2))
    fitted = ImageOps.pad(portrait, size, color=0)
    pixels = fitted.resize((COLUMNS, ROWS), Image.Resampling.LANCZOS)
    return [
        "".join(RAMP[pixels.getpixel((x, y)) * len(RAMP) // 256] for x in range(COLUMNS))
        for y in range(ROWS)
    ]


def render(rows: list[str]) -> str:
    start = header(WIDTH, HEIGHT, "ASCII portrait of Belal Bassem", "A monochrome portrait made from text characters.")
    glyphs = []
    clips = []
    animated = []
    still = []
    for index, row in enumerate(rows):
        content = row.strip()
        if not content:
            continue

        leading = len(row) - len(row.lstrip())
        x = LEFT + leading * CELL_WIDTH
        y = TOP + index * LINE_HEIGHT
        width = len(content) * CELL_WIDTH
        duration = 0.21
        begin = 0.12 + index * 0.031
        end = begin + duration
        row_id = f"row-{index}"
        shades = "".join(
            f'<tspan fill-opacity="{opacity}">{escape("".join(chars))}</tspan>'
            for opacity, chars in groupby(content, GLYPH_OPACITY.__getitem__)
        )
        glyphs.append(
            f'    <text id="{row_id}" x="{x:.2f}" y="{y + LINE_HEIGHT - 0.5:.2f}"'
            f' textLength="{width:.2f}" lengthAdjust="spacingAndGlyphs">{shades}</text>'
        )
        clips.append(
            f'    <clipPath id="clip-{index}"><rect x="{x - 0.5:.2f}" y="{y - 0.6:.2f}" width="{width + 1:.2f}" height="{LINE_HEIGHT + 1.2}">'
            f'<animate attributeName="width" values="0;0;{width + 1:.2f}" keyTimes="0;{begin / end:.5f};1"'
            f' dur="{end:.3f}s" fill="freeze"/></rect></clipPath>'
        )
        animated.append(
            f'    <use href="#{row_id}" clip-path="url(#clip-{index})"/>\n'
            f'    <rect x="{x:.2f}" y="{y:.2f}" width="{CELL_WIDTH}" height="{LINE_HEIGHT}"'
            f' fill="#c9d4dd" visibility="hidden">'
            f'<set attributeName="visibility" to="visible" begin="{begin:.3f}s" dur="{duration}s"/>'
            f'<animate attributeName="x" from="{x:.2f}" to="{x + width:.2f}"'
            f' begin="{begin:.3f}s" dur="{duration}s"/></rect>'
        )
        still.append(f'    <use href="#{row_id}"/>')

    return "\n".join([
        start,
        """  <style>
    .typing { display: none; }
    @media (prefers-reduced-motion: no-preference) {
      .typing { display: inline; }
      .still { display: none; }
    }
  </style>""",
        frame(WIDTH, HEIGHT, "portrait.txt"),
        "  <defs>",
        *glyphs,
        *clips,
        "  </defs>",
        f'  <g fill="#e8e5df" font-family="{MONO}" font-size="4.2" xml:space="preserve">',
        '  <g class="typing">',
        *animated,
        "  </g>",
        '  <g class="still">',
        *still,
        "  </g>",
        "  </g>",
        '  <path d="M16 381.5H406" stroke="#27323d"/>',
        f'  <text x="17" y="402" fill="#a4b3c1" font-family="{MONO}" font-size="12">$ whoami <tspan fill="#dce4eb">Belal Bassem</tspan></text>',
        "</svg>",
        "",
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "source-prepped.png")
    parser.add_argument("--output", type=Path, default=ROOT / "belal-ascii.svg")
    parser.add_argument("--crop-bottom", type=float, default=0.47, help="fraction of the prepared image height to keep")
    args = parser.parse_args()
    if not 0 < args.crop_bottom <= 1:
        parser.error("--crop-bottom must be greater than 0 and at most 1")
    args.output.write_text(render(ascii_rows(args.input, args.crop_bottom)), encoding="utf-8")


if __name__ == "__main__":
    main()
