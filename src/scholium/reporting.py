"""Annual event accounting and human-readable evidence for a reporting window."""

from collections import Counter
from dataclasses import dataclass
from datetime import date
from html import escape
import re

from .exports import single_line
from .metadata import (
    BIBLIOGRAPHIC_CONTEXT, bibliographic_authors, first_public_event, work_dissemination, work_url,
)
from .model import ACTIVITIES, InputError, Record, date_bounds, formats
from .narrative import narrative_html

SUBSTANTIVE = frozenset({"discovery", "substantive-development", "explanatory-development"})
RECORD_KEEPING = frozenset({"archival", "administrative"})
ACTIVITY_LABELS = {
    "new": "Newly made public",
    "development": "Substantively developed",
    "other": "Other documented activity",
    "review": "Needs date or classification review",
}
DATE_LABELS = {
    "in-period": "In period",
    "before": "Historical context",
    "after": "After the reporting window",
    "unknown": "Date unknown",
    "ambiguous": "Date precision does not resolve the reporting window",
}


@dataclass(frozen=True)
class Window:
    start: date
    end: date

    @classmethod
    def from_options(cls, year, start, end):
        if year is not None:
            if start or end or not 1 <= year <= 9999:
                raise InputError("--year must be between 1 and 9999 and used without date bounds")
            return cls(date(year, 1, 1), date(year, 12, 31))
        if (not start or not end or not formats.conforms(start, "scholium-date")
                or not formats.conforms(end, "scholium-date") or start > end):
            raise InputError("provide --year or an ordered --start-date and --end-date in YYYY-MM-DD format")
        return cls(date.fromisoformat(start), date.fromisoformat(end))

    def timing(self, value):
        if value is None:
            return "unknown"
        first, last = date_bounds(value)
        if last < self.start:
            return "before"
        if first > self.end:
            return "after"
        if self.start <= first and last <= self.end:
            return "in-period"
        return "ambiguous"

    def description(self):
        return f"Reporting window: {self.start.isoformat()} through {self.end.isoformat()} (inclusive)."


@dataclass(frozen=True)
class Activity:
    field: str
    data: dict
    date: str | None
    timing: str


@dataclass(frozen=True)
class WorkActivity:
    record: Record
    category: str
    events: tuple[Activity, ...]
    review: tuple[str, ...]
    previously_available: bool
    prior_reporting: bool
    record_keeping_only: bool


def assess_work(record, window):
    data = record.metadata
    events = []
    for field in ("dissemination", "milestones", "validation", "engagement"):
        for item in data.get(field, []):
            value = item.get("observed_date" if field == "engagement" else "date")
            events.append(Activity(field, item, value, window.timing(value)))
    events.sort(key=lambda event: (event.date is None, event.date or "", event.field, event.data.get("id", "")))
    dated = [event for event in events if event.timing == "in-period"]
    first = first_public_event(data)
    first_timing = window.timing(first.get("date")) if first else None
    public = work_dissemination(data)
    previous = any(window.timing(event.get("date")) == "before" for event in public)
    review = []
    if not first and (not public or any(window.timing(event.get("date")) in {"in-period", "unknown", "ambiguous"}
                                          for event in public)):
        review.append("First public dissemination is unconfirmed. Establish its date and provenance if available.")
    for event in events:
        item = event.data
        if event.timing == "ambiguous":
            review.append(f'{event_label(event)} [{item.get("id", event.date)}] needs a more precise date.')
        if event.field == "dissemination" and event.timing == "unknown":
            review.append(f'Dissemination event {item["id"]} needs a date.')
        if event.field == "milestones" and item["kind"] == "other" and event.timing in {"in-period", "ambiguous"}:
            review.append(f'Milestone {item["id"]} needs classification.')

    if first_timing == "in-period":
        category = "new"
    elif any(event.field == "milestones" and event.data["kind"] in SUBSTANTIVE for event in dated):
        category = "development"
    elif any(event.field != "milestones" or event.data["kind"] != "other" for event in dated):
        category = "other"
    elif review:
        category = "review"
    else:
        return None

    classified = [event for event in dated if event.field != "milestones" or event.data["kind"] != "other"]
    record_keeping_only = bool(classified) and all(
        event.field == "milestones" and event.data["kind"] in RECORD_KEEPING for event in classified
    )
    prior_reporting = any(
        event.field == "milestones" and event.timing == "before" and event.data.get("reporting_reference")
        for event in events
    )
    return WorkActivity(record, category, tuple(events), tuple(review), previous, prior_reporting, record_keeping_only)


def assess_profile(profile, window):
    return [work for record in profile.records if (work := assess_work(record, window))]


def md(value):
    """Render source strings as Markdown text without introducing formatting."""
    return re.sub(r"([\\\x60*_\[\]#!|~])", r"\\\1", escape(single_line(str(value)), quote=False))


def md_link(label, url):
    return f"[{md(label)}](<{url.replace('<', '%3C').replace('>', '%3E')}>)"


def labeled(value):
    return value.replace("-", " ")


def date_text(value):
    if value is None:
        return "unknown"
    precision = "year precision" if len(value) == 4 else "day precision"
    return f"{value} ({precision})"


def author_text(authors):
    if authors is None:
        return "unspecified"
    if not authors:
        return "explicitly none"
    return md("; ".join(
        f'{person["name"]} ({person["id"]}, organization)' if person.get("kind") == "organization"
        else f'{person["name"]} ({person["id"]})'
        for person in authors
    ))


def event_label(event):
    if event.field == "engagement":
        return f'Engagement observation · {event.data["metric"]}'
    section = {"milestones": "Milestone", "validation": "Validation", "dissemination": "Dissemination"}
    return f'{section[event.field]} · {labeled(event.data["kind"])}'


def event_line(event, data):
    item = event.data
    details = [DATE_LABELS[event.timing], date_text(event.date)]
    if "id" in item:
        details.append(f'ID {item["id"]}')
    if event.field == "dissemination":
        details.append(f'{item["scope"]} scope')
        if item.get("first_public"):
            details.append("asserted first public dissemination")
        elif item.get("first_public") is False:
            details.append("documented as a subsequent dissemination")
        details.extend(f'{field.replace("_", " ")} {item[field]}' for field in BIBLIOGRAPHIC_CONTEXT if field in item)
        if "doi" in item:
            details.append(f'DOI {item["doi"]}')
    elif event.field == "milestones":
        details.append(item["description"])
        if "roles" in item:
            details.append(f'roles {", ".join(item["roles"])}')
        if "dissemination_id" in item:
            details.append(f'related dissemination {item["dissemination_id"]}')
        if "reporting_reference" in item:
            details.append(f'prior reporting reference {item["reporting_reference"]}')
    elif event.field == "validation":
        details.extend([item["status"], f'scope {item["scope"]}'])
        if "assessor" in item:
            details.append(f'assessor {item["assessor"]}')
    else:
        details.extend([f'value {item["value"]}', f'source {item["source"]}'])
    for field, name in (("version_identifier", "version"), ("reference", "reference")):
        if field in item:
            details.append(f"{name} {item[field]}")

    rendered = [md(detail) for detail in details]
    if event.field == "dissemination":
        rendered.append("Bibliographic authors: " + author_text(bibliographic_authors(data, item)))
    for field, label in (("evidence_url", "evidence"), ("url", "artifact")):
        if field in item:
            rendered.append(md_link(label, item[field]))
    return f"- **{md(event_label(event))}** · " + " · ".join(rendered)


def work_details(profile, work, manual_reasons=()):
    record = work.record
    data = record.metadata
    labels = ", ".join(data.get("activity_labels", [])) or "none assigned"
    first = first_public_event(data)
    first_date = date_text(first.get("date")) if first else "unknown or unconfirmed"
    lines = [
        f'### {md(data["title"])}', "",
        f"- Record: {md(profile.identifier(record))}",
        f'- Resource type: {md(data["resource_type"])}' + (f' · {md(data["subtype"])}' if "subtype" in data else ""),
        f'- Lifecycle: {md(data["lifecycle"])}',
        f'- Activities: {md(", ".join(data["activities"]))}',
        f"- Profile activity labels: {md(labels)}",
        f"- Reporting-window rationale: {ACTIVITY_LABELS[work.category]}"
        + (" · archival or administrative activity only" if work.record_keeping_only else ""),
        f'- Inception: {date_text(data.get("inception_date"))}',
        f"- First public dissemination: {first_date}",
        f"- Work-level bibliographic authors: {author_text(bibliographic_authors(data))}",
    ]
    if work.previously_available:
        lines.append("- A work-level dissemination predates this window. Check prior institutional records before entering again.")
    if manual_reasons:
        lines.extend(["", "**Manual-entry rationale**", ""])
        lines.extend(f"- {md(reason)}" for reason in manual_reasons)
    if work.review:
        lines.extend(["", "**Needs review**", ""])
        lines.extend(f"- {md(reason)}" for reason in work.review)

    lines.extend(["", "**Summary**", "", md(data["summary"]), "", "**Significance**", "",
                  narrative_html(record.narrative, heading_offset=2), "", "**Contributors and roles**", ""])
    for person in data["contributors"]:
        details = [f'{person["name"]} ({person["id"]})', ", ".join(person["roles"])]
        if affiliation := person.get("affiliation"):
            details.append(affiliation)
        if person.get("kind") == "organization":
            details.append("organization")
        if name := person.get("personal_name"):
            details.append("structured name " + " ".join(
                name[key] for key in ("given", "particle", "family", "suffix") if key in name
            ))
        row = "- " + " · ".join(md(detail) for detail in details)
        if orcid := person.get("orcid"):
            row += " · " + md_link(f"ORCID {orcid}", f"https://orcid.org/{orcid}")
        lines.append(row)

    lines.extend(["", "**Identifiers and links**", ""])
    preferred = work_url(data)
    lines.append("- Preferred work URL: " + (md_link(preferred, preferred) if preferred else "unspecified"))
    for item in data.get("identifiers", []):
        value = md_link(item["value"], item["value"]) if item["type"] == "url" else md(item["value"])
        lines.append(f'- {labeled(item["scope"]).title()} {md(item["type"].upper())}: {value}')
    lines.extend(f'- {md_link(link["label"], link["url"])}' for link in data.get("links", []))

    lines.extend(["", "**Event and evidence history**", ""])
    lines.extend(event_line(event, data) for event in work.events)
    if not work.events:
        lines.append("- No events or evidence are recorded.")
    if not data.get("engagement"):
        lines.append("- Engagement observations: unknown. No observations are recorded.")
    lines.append("")
    return lines


def annual_report(profile, window, *, include_private=False, assessments=None):
    works = assess_profile(profile, window) if assessments is None else assessments
    count = Counter(work.category for work in works)
    journal_count = sum(
        event.field == "dissemination" and event.data["kind"] == "journal-publication" and event.timing == "in-period"
        for work in works for event in work.events
    )
    lines = [f'# {md(profile.metadata["name"])} — scholarly activity', "", window.description(), ""]
    if include_private:
        lines.extend(["> **Private report.** Contains local evidence. Keep this file out of published artifacts.", ""])
    lines.extend([
        f"- Newly made public: {count['new']}",
        f"- Substantively developed: {count['development']}",
        f"- Other documented activity: {count['other']}",
        f"- Unique works with dated activity: {count['new'] + count['development'] + count['other']}",
        f"- Date or classification review only: {count['review']}",
        f"- Journal-publication events: {journal_count} (separate event count)",
        "",
        "A work appears once under its primary activity. New public works take precedence over substantive "
        "development, and journal events do not add to the unique-work total. Dates that overlap the window "
        "only at year precision are flagged for review. Engagement snapshots are shown individually.",
        "",
    ])
    for activity in ACTIVITIES:
        matching = [work for work in works if work.record.metadata["activities"][0] == activity]
        if matching:
            lines.extend([f"## {activity.title()}", ""])
        for work in matching:
            lines.extend(work_details(profile, work))
    return "\n".join(lines).rstrip() + "\n"
