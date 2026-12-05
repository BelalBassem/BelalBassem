"""Summarize an ordered, contiguous GitHub contribution calendar."""

from collections import defaultdict


def summarize(days: list[dict]) -> dict:
    monthly = defaultdict(int)
    active_days = longest = streak = longest_end = 0
    for index, day in enumerate(days):
        count = day["count"]
        monthly[day["date"][:7]] += count
        if count:
            active_days += 1
            streak += 1
        else:
            streak = 0
        if streak > longest:
            longest, longest_end = streak, index

    # The latest UTC day can still become active, so count back from yesterday if needed.
    current_end = len(days) - 1
    if not days[-1]["count"]:
        current_end -= 1
    current = 0
    for day in reversed(days[:current_end + 1]):
        if not day["count"]:
            break
        current += 1

    def date_range(length: int, end: int) -> list[str] | None:
        if length:
            return [days[end - length + 1]["date"], days[end]["date"]]
        return None

    best = max(days, key=lambda day: day["count"])
    return {
        "total": sum(monthly.values()),
        "active_days": active_days,
        "current_streak": current,
        "current_streak_dates": date_range(current, current_end),
        "longest_streak": longest,
        "longest_streak_dates": date_range(longest, longest_end),
        "best_day": {"date": best["date"], "count": best["count"]} if best["count"] else None,
        "monthly_totals": dict(monthly),
    }
