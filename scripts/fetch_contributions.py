"""Save GitHub's public contribution calendar and derived statistics."""

import argparse
import json
import re
from datetime import date, datetime, timedelta, timezone
from itertools import pairwise
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from contribution_stats import summarize

ROOT = Path(__file__).resolve().parents[1]
DAY = timedelta(days=1)
COUNT = re.compile(r"^(No|[0-9][0-9,]*) contributions?\b", re.IGNORECASE)


def fetch_calendar(username: str) -> str:
    url = f"https://github.com/users/{username}/contributions"
    retries = Retry(total=3, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retries))
        response = session.get(url, headers={"Accept-Language": "en-US"}, timeout=(10, 20))
        response.raise_for_status()
        return response.text


def parse_calendar(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    calendar = soup.select_one(".js-calendar-graph[data-from][data-to]")
    if calendar is None:
        raise ValueError("GitHub returned no dated contribution calendar")

    start = date.fromisoformat(calendar["data-from"][:10])
    end = date.fromisoformat(calendar["data-to"][:10])
    tooltips = {tip["for"]: tip.get_text(" ", strip=True) for tip in calendar.select("tool-tip[for]")}
    days = {}
    for cell in calendar.select(".ContributionCalendar-day[data-date][data-level]"):
        day = date.fromisoformat(cell["data-date"])
        level = int(cell["data-level"])
        label = tooltips.get(cell.get("id"), cell.get("aria-label", cell.get_text(" ", strip=True)))
        match = COUNT.match(label)
        if not match or not 0 <= level <= 4 or day in days:
            raise ValueError(f"Invalid contribution calendar cell for {day}")
        value = match[1]
        count = 0 if value.lower() == "no" else int(value.replace(",", ""))
        if (count == 0) != (level == 0):
            raise ValueError(f"Contribution count and intensity disagree for {day}")
        days[day] = {"date": day.isoformat(), "count": count, "level": level}

    dates = sorted(days)
    if (
        not 365 <= len(dates) <= 373
        or dates[0] != start
        or dates[-1] != end
        or any(later - earlier != DAY for earlier, later in pairwise(dates))
    ):
        raise ValueError("GitHub returned an incomplete contribution calendar")
    return [days[day] for day in dates]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", default="BelalBassem")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "contributions.json")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", args.username):
        parser.error("--username must be a GitHub username")

    try:
        days = parse_calendar(fetch_calendar(args.username))
        today = datetime.now(timezone.utc).date()
        if date.fromisoformat(days[-1]["date"]) not in (today, today - DAY):
            raise ValueError(f"GitHub returned a stale calendar ending {days[-1]['date']}")
    except (requests.RequestException, ValueError) as error:
        parser.exit(1, f"Could not fetch contributions: {error}\n")

    data = {"username": args.username, "days": days, "stats": summarize(days)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(days)} days and {data['stats']['total']:,} contributions to {args.output}")


if __name__ == "__main__":
    main()
