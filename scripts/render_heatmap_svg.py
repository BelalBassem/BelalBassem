"""Draw the public contribution calendar as an animated SVG heatmap."""

import argparse
import json
from calendar import month_abbr
from datetime import date, timedelta
from pathlib import Path

from svg import MONO, frame, header

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 860, 250
LEFT, TOP = 69, 108
PITCH, SIZE = 14, 11
PALETTE = ("#212b36", "#0e4429", "#006d32", "#26a641", "#39d353")
MUTED = "#a4b3c1"


def plural(number: int, noun: str) -> str:
    return f"{number:,} {noun}" + ("" if number == 1 else "s")


def render(data: dict) -> str:
    days = data["days"]
    start, end = (date.fromisoformat(days[index]["date"]) for index in (0, -1))
    first_sunday = start - timedelta(days=(start.weekday() + 1) % 7)
    date_range = f"{month_abbr[start.month]} {start.day}, {start.year} – {month_abbr[end.month]} {end.day}, {end.year}"
    stats = data["stats"]
    total = f'{plural(stats["total"], "visible contribution")} in the last year'

    parts = [
        header(WIDTH, HEIGHT, f'GitHub activity for {data["username"]}', f"{total}. {date_range}."),
        """  <style>
    @keyframes enter {
      from { opacity: 0; transform: translateY(-5px); }
      to { opacity: 1; transform: translateY(0); }
    }
    @media (prefers-reduced-motion: no-preference) {
      .day { animation: enter 240ms ease-out backwards; animation-delay: var(--delay); }
    }
  </style>""",
        frame(WIDTH, HEIGHT, "contributions.sh"),
        f'  <g font-family="{MONO}">',
        '    <text x="24" y="71" fill="#f0f5fa" font-size="20" font-weight="700">GitHub activity</text>',
        f'    <text x="836" y="69" fill="{MUTED}" font-size="12" text-anchor="end">{date_range}</text>',
        f'    <g fill="{MUTED}" font-size="11">',
    ]
    for label, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        parts.append(f'      <text x="24" y="{TOP + row * PITCH + 9}">{label}</text>')

    last_label_x = -100
    cells = []
    for item in days:
        day = date.fromisoformat(item["date"])
        column, row = divmod((day - first_sunday).days, 7)
        x, y = LEFT + column * PITCH, TOP + row * PITCH
        if (day.day == 1 or (day == start and day.day <= 14)) and x - last_label_x >= 42:
            parts.append(f'      <text x="{x}" y="{TOP - 9}">{month_abbr[day.month]}</text>')
            last_label_x = x

        delay = 75 + (column + row) * 17
        fill = PALETTE[item["level"]]
        cells.append(
            f'    <rect class="day" x="{x}" y="{y}" width="{SIZE}" height="{SIZE}" rx="2.5"'
            f' fill="{fill}" style="--delay: {delay}ms"><title>{day.isoformat()} ·'
            f' {plural(item["count"], "contribution")}</title></rect>'
        )

    parts.extend([
        "    </g>",
        *cells,
        '    <path d="M24 211.5H836" stroke="#27323d"/>',
        f'    <text x="24" y="235" fill="#dce4eb" font-size="13">{total}</text>',
        f'    <text x="695" y="235" fill="{MUTED}" font-size="11">Less</text>',
    ])
    for level, fill in enumerate(PALETTE):
        parts.append(f'    <rect x="{728 + level * PITCH}" y="225" width="{SIZE}" height="{SIZE}" rx="2.5" fill="{fill}"/>')
    parts.extend([
        f'    <text x="836" y="235" fill="{MUTED}" font-size="11" text-anchor="end">More</text>',
        "  </g>",
        "</svg>",
        "",
    ])
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "contributions.json")
    parser.add_argument("--output", type=Path, default=ROOT / "contrib-heatmap.svg")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    args.output.write_text(render(data), encoding="utf-8")


if __name__ == "__main__":
    main()
