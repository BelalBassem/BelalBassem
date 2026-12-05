"""Render contribution metrics and a monthly bar chart from GitHub's calendar."""

import argparse
import json
from calendar import month_abbr, month_name
from datetime import date
from html import escape
from pathlib import Path

from contribution_stats import summarize
from svg import MONO, frame, header

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 438, 416
MUTED = "#a4b3c1"
GREEN = "#75df9f"
CARD_WIDTH, CARD_HEIGHT = 198, 71
BAR_BASE = 378


def day_label(iso_date: str) -> str:
    day = date.fromisoformat(iso_date)
    return f"{month_abbr[day.month]} {day.day}"


def streak_label(dates: list[str] | None) -> str:
    if dates is None:
        return "No streak"
    start, end = map(day_label, dates)
    return start if start == end else f"{start} – {end}"


def stat_tile(index: int, label: str, value: str, suffix: str, detail: str) -> str:
    row, column = divmod(index, 2)
    x, y = 16 + column * (CARD_WIDTH + 10), 50 + row * 79
    color = GREEN if index == 0 else "#f0f5fa"
    return f"""    <g class="tile" transform="translate({x} {y})" style="--delay: {100 + index * 76}ms">
      <rect width="{CARD_WIDTH}" height="{CARD_HEIGHT}" rx="7" fill="#151e28" stroke="#293747"/>
      <text x="12" y="19" fill="{MUTED}" font-size="12">{escape(label)}</text>
      <text x="12" y="45" fill="{color}" font-size="25" font-weight="700">{escape(value)}<tspan dx="6" fill="{MUTED}" font-size="12" font-weight="400">{escape(suffix)}</tspan></text>
      <text x="12" y="61" fill="{MUTED}" font-size="11">{escape(detail)}</text>
    </g>"""


def monthly_chart(monthly: dict[str, int]) -> list[str]:
    peak_month, peak = max(monthly.items(), key=lambda item: item[1])
    peak_date = date.fromisoformat(f"{peak_month}-01")
    peak_text = f"Peak {month_abbr[peak_date.month]} {peak_date.year} · {peak:,}" if peak else "0 contributions"
    parts = [
        '    <rect x="16" y="292" width="406" height="110" rx="7" fill="#151e28" stroke="#293747"/>',
        f'    <text x="28" y="311" fill="{MUTED}" font-size="12">Contributions per month</text>',
        f'    <text x="410" y="311" text-anchor="end" fill="{GREEN}" font-size="10">{peak_text}</text>',
        f'    <path d="M28 {BAR_BASE + .5}H410" stroke="#334353"/>',
    ]
    pitch = 382 / len(monthly)
    for index, (month, count) in enumerate(monthly.items()):
        month_date = date.fromisoformat(f"{month}-01")
        x = 28 + (index + 0.5) * pitch
        height = max(3, round(54 * count / max(peak, 1))) if count else 1
        color = GREEN if count and month == peak_month else "#389e70" if count else "#4b6171"
        parts.extend([
            f'    <rect class="bar" x="{x - 7:.2f}" y="{BAR_BASE - height}" width="14" height="{height}" rx="1.5"'
            f' fill="{color}" style="--delay: {510 + index * 34}ms"><title>{month_name[month_date.month]}'
            f' {month_date.year} · {count:,}</title></rect>',
            f'    <text x="{x:.2f}" y="393" fill="{MUTED}" font-size="9" text-anchor="middle">{month_abbr[month_date.month]}</text>',
        ])
    return parts


def render(data: dict) -> str:
    days = data["days"]
    stats = summarize(days)
    active = stats["active_days"]
    total = stats["total"]
    current = stats["current_streak"]
    longest = stats["longest_streak"]
    best = stats["best_day"]
    average = total / active if active else 0
    tiles = [
        ("Current streak", str(current), "day" if current == 1 else "days", streak_label(stats["current_streak_dates"])),
        ("Longest streak", str(longest), "day" if longest == 1 else "days", streak_label(stats["longest_streak_dates"])),
        ("Contributions", f"{total:,}", "", "Visible in the last year"),
        ("Active days", str(active), f"/ {len(days)}", f"{active / len(days):.0%} of days shown"),
        ("Best day", f'{best["count"]:,}' if best else "0", "", day_label(best["date"]) if best else "No active days"),
        ("Average per active day", f"{average:,.1f}", "", "Contributions"),
    ]
    description = ". ".join(f"{label} {value} {suffix}".strip() for label, value, suffix, _ in tiles)
    parts = [
        header(WIDTH, HEIGHT, f'Contribution stats for {data["username"]}', f"{description}. Includes a monthly bar chart."),
        f"""  <style>
    @keyframes reveal {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @keyframes grow {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
    @media (prefers-reduced-motion: no-preference) {{
      .tile {{ animation: reveal 240ms ease-out backwards; animation-delay: var(--delay); }}
      .bar {{ transform-origin: 0 {BAR_BASE}px; animation: grow 360ms ease-out backwards; animation-delay: var(--delay); }}
    }}
  </style>""",
        frame(WIDTH, HEIGHT, "stats.sh"),
        f'  <g font-family="{MONO}">',
        *(stat_tile(index, *tile) for index, tile in enumerate(tiles)),
        *monthly_chart(stats["monthly_totals"]),
        "  </g>",
        "</svg>",
        "",
    ]
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "contributions.json")
    parser.add_argument("--output", type=Path, default=ROOT / "stats-card.svg")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    args.output.write_text(render(data), encoding="utf-8")


if __name__ == "__main__":
    main()
