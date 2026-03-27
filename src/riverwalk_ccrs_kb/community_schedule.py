from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from urllib.request import urlopen


DEFAULT_SCHEDULE_URL = (
    "https://recollect-us.global.ssl.fastly.net/api/places/"
    "CACE4F62-0F0F-11EF-85B9-1EF21FCA0580/services/1538/events.en-US.ics"
    "?client_id=E43CAA90-2A31-11F1-ACAD-6CA8A27D1794"
)
DEFAULT_OUTPUT_PATH = Path("community_facts/services_schedule.md")


@dataclass(frozen=True)
class PickupEvent:
    day: date
    summary: str


def fetch_calendar(url: str) -> str:
    with urlopen(url) as resp:
        return resp.read().decode("utf-8")


def parse_calendar(ics_text: str) -> list[PickupEvent]:
    events: list[PickupEvent] = []
    current_day: date | None = None
    current_summary: str | None = None

    for raw_line in ics_text.splitlines():
        line = raw_line.strip()
        if line == "BEGIN:VEVENT":
            current_day = None
            current_summary = None
            continue
        if line.startswith("DTSTART;VALUE=DATE:"):
            current_day = datetime.strptime(line.split(":", 1)[1], "%Y%m%d").date()
            continue
        if line.startswith("SUMMARY:"):
            current_summary = line.split(":", 1)[1].strip()
            continue
        if line == "END:VEVENT" and current_day and current_summary:
            events.append(PickupEvent(day=current_day, summary=current_summary))

    return sorted(events, key=lambda e: e.day)


def summarize_schedule(events: list[PickupEvent]) -> tuple[str, str, list[PickupEvent]]:
    if not events:
        raise ValueError("No pickup events found in calendar feed.")

    weekday_counts = Counter(event.day.strftime("%A") for event in events)
    dominant_weekday = weekday_counts.most_common(1)[0][0]

    summary_counts = Counter(event.summary for event in events)
    if "Garbage and recycling" in summary_counts and "Garbage and yard waste" in summary_counts:
        pattern = (
            "Garbage is collected weekly on "
            f"{dominant_weekday}s. Recycling and yard waste alternate weekly."
        )
    else:
        common = ", ".join(f"{name} ({count})" for name, count in summary_counts.items())
        pattern = f"Observed collection pattern: {common}."

    upcoming = [event for event in events if event.day >= date.today()][:8]
    return dominant_weekday, pattern, upcoming


def render_services_markdown(
    weekday: str,
    pattern: str,
    upcoming: list[PickupEvent],
    source_url: str,
) -> str:
    upcoming_lines = "\n".join(
        f"- {event.day.isoformat()} ({event.day.strftime('%A')}): {event.summary}" for event in upcoming
    )
    return (
        "# Riverwalk Services and Collection Schedule\n\n"
        f"Last updated: {date.today().isoformat()}\n"
        "Last confirmed by: Auto-generated from official City of Raleigh ReCollect calendar feed\n\n"
        "## Trash and Recycling\n\n"
        f"- Typical collection day: {weekday}\n"
        f"- Collection pattern: {pattern}\n"
        "- Trash collection: Included every collection week\n"
        "- Recycling collection: Alternating weeks labeled `Garbage and recycling`\n"
        "- Yard waste collection: Alternating weeks labeled `Garbage and yard waste`\n"
        f"- Source calendar: {source_url}\n\n"
        "## Upcoming Pickup Dates\n\n"
        f"{upcoming_lines}\n\n"
        "## Setout Rules\n\n"
        "- Earliest time bins may be placed out: TODO\n"
        "- Latest time bins should be returned: TODO\n"
        "- Bin storage expectations: TODO\n"
        "- Overflow / missed pickup contact: City of Raleigh Solid Waste / ReCollect tools\n\n"
        "## Mail and Deliveries\n\n"
        "- Mailbox or cluster box location info: TODO\n"
        "- Package delivery notes: TODO\n"
        "- USPS issues contact: TODO\n\n"
        "## Utilities and Service Providers\n\n"
        "- Electricity provider: TODO\n"
        "- Water / sewer provider: City of Raleigh, if confirmed\n"
        "- Internet providers commonly used: TODO\n"
        "- Gas provider, if applicable: TODO\n\n"
        "## Seasonal / Recurring Community Services\n\n"
        "- Landscaping schedule notes: TODO\n"
        "- Pool opening / closing season: TODO\n"
        "- Street sweeping or community cleanup dates: TODO\n"
        "- Annual meeting month: TODO\n\n"
        "## Resident Portal and Service Requests\n\n"
        "- Management portal: https://portal.camsmgt.com\n"
        "- Management company website: https://www.camsmgt.com\n"
        "- Residents can submit service or maintenance requests through the CAMS Connects portal under `My Items`.\n\n"
        "## Source Notes\n\n"
        "- Primary source of truth for collection schedules: official City of Raleigh ReCollect calendar feed\n"
        "- Holiday shifts and service changes should be re-generated from the source calendar when needed.\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="riverwalk-community-schedule")
    parser.add_argument("--url", default=DEFAULT_SCHEDULE_URL)
    parser.add_argument("--out", default=str(DEFAULT_OUTPUT_PATH))
    args = parser.parse_args()

    ics_text = fetch_calendar(args.url)
    events = parse_calendar(ics_text)
    weekday, pattern, upcoming = summarize_schedule(events)
    markdown = render_services_markdown(weekday, pattern, upcoming, args.url)

    output_path = Path(args.out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    print(f"[Community Schedule] Wrote {output_path}")


if __name__ == "__main__":
    main()
