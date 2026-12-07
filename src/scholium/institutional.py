"""Institutional candidate files, manual-entry packets, and mapping diagnostics."""

from .exports import author_encoding_issues, citation_entry, citation_type
from .metadata import BIBLIOGRAPHIC_CONTEXT, bibliographic_authors, journal_events, work_doi, work_url
from .output import generated_directory, json_text, write_text
from .reporting import assess_profile, annual_report, md, work_details

ADAPTERS = {
    "elements": ("Symplectic Elements", "ris", "ris"),
    "faculty-success": ("Watermark Faculty Success", "bibtex", "bib"),
}
CHECK_STATUS = "unverified-institutional-import"
TARGET_FIELDS = {
    "ris": {"title": "TI", "summary": "AB", "tags": "KW", "authors": "AU", "type": "TY", "id": "ID",
            "doi": "DO", "url": "UR", "dates": ("PY", "PY/DA"), "context": ("JO", "VL", "IS", "SP/EP", "PB")},
    "bibtex": {"title": "title", "summary": "abstract", "authors": "author", "type": "entry type", "id": "citation key",
               "doi": "doi", "url": "url", "dates": ("year", "year/date"),
               "context": ("journal", "volume", "number", "pages", "publisher")},
}


def mapping(data, event, target):
    fields = TARGET_FIELDS[target]
    mapped = {
        "title": fields["title"], "summary": fields["summary"],
        "source_id + dissemination.id": fields["id"],
        "resource_type + dissemination.kind": fields["type"],
        "dissemination.date": fields["dates"][len(event["date"]) == 10],
    }
    author_path = "dissemination.bibliographic_authors" if "bibliographic_authors" in event else "bibliographic_authors"
    mapped[author_path + " + contributor names"] = fields["authors"]
    if data.get("tags") and "tags" in fields:
        mapped["tags"] = fields["tags"]
    for field, tag in zip(BIBLIOGRAPHIC_CONTEXT, fields["context"]):
        if field in event:
            mapped[f"dissemination.{field}"] = tag
    if event.get("doi") or work_doi(data):
        mapped["dissemination.doi" if event.get("doi") else "work DOI"] = fields["doi"]
    if event.get("url") or work_url(data):
        mapped["dissemination.url" if event.get("url") else "preferred work URL"] = fields["url"]
    return mapped


def event_manifest(work_id, data, event, target, window, ambiguous_multiple):
    when = window.timing(event.get("date"))
    reasons = []
    if when != "in-period":
        reasons.append({
            "unknown": "The journal-publication date is unknown.",
            "ambiguous": "The year-only journal-publication date overlaps the window; provide a more precise date.",
            "before": "The journal publication predates this window.",
            "after": "The journal publication is after this window.",
        }[when])
    if ambiguous_multiple and when in {"in-period", "ambiguous", "unknown"}:
        reasons.append("Multiple journal events may qualify for this window. Confirm which event to import.")
    if data["resource_type"] != "paper":
        reasons.append("The record is not a paper. No conservative institutional type mapping is available.")
    if not event.get("container_title"):
        reasons.append("The journal or container name is missing.")
    authors = bibliographic_authors(data, event)
    reasons.extend(author_encoding_issues(authors, target))
    date_value = event.get("date")
    mapped = mapping(data, event, target) if not reasons else {}
    warnings = []
    if mapped:
        warnings.append("Confirm type, name handling, date precision, and deduplication in a sandbox.")
        if target == "bibtex" and date_precision(date_value) == "day":
            warnings.append("Classic BibTeX importers may ignore the full date field.")
        if not event.get("url") or not event.get("doi"):
            warnings.append("An absent event DOI or URL may fall back to the corresponding work-level metadata.")
    return {
        "source_id": work_id,
        "event_id": event["id"],
        "candidate_id": f'{work_id}:{event["id"]}',
        "event_scope": event["scope"],
        "date": date_value,
        "date_precision": date_precision(date_value),
        "window_status": when,
        "authorship": "unspecified" if authors is None else "specified" if authors else "explicitly-none",
        "target_type": citation_type(data, target, event) if mapped else None,
        "result": "candidate" if mapped else "excluded",
        "mapped_fields": mapped,
        "unmapped_fields": unmapped_fields(data, event, mapped),
        "exclusion_reasons": reasons,
        "warnings": warnings,
        "verification_status": CHECK_STATUS,
    }


def date_precision(value):
    return {4: "year", 10: "day"}.get(len(value or ""), "unknown")


def unmapped_fields(data, event, mapped):
    fields = set(data) - {"schema_version", "dissemination"}
    if mapped:
        fields -= {"id", "resource_type", "contributors", "bibliographic_authors"}
        fields -= mapped.keys()
        fields.update({"contributors.affiliation", "contributors.orcid", "contributors.roles",
                       "contributors not encoded as bibliographic authors"})
    projected_event_fields = {key.removeprefix("dissemination.").split(" + ")[0]
                              for key in mapped if key.startswith("dissemination.")}
    if mapped:
        projected_event_fields.update({"id", "kind"})
    fields.update(f"dissemination.{field}" for field in event.keys() - projected_event_fields)
    fields.add("narrative")
    return sorted(fields)


def record_manifest(profile, record, window, target, work):
    data = record.metadata
    work_id = profile.identifier(record)
    events = sorted(journal_events(data), key=lambda event: (event.get("date", ""), event["id"]))
    ambiguous = sum(window.timing(event.get("date")) in {"in-period", "ambiguous", "unknown"} for event in events) > 1
    diagnostics = [event_manifest(work_id, data, event, target, window, ambiguous) for event in events]
    candidates = {result["event_id"]: result["candidate_id"]
                  for result in diagnostics if result["result"] == "candidate"}
    relevant = [item for item in diagnostics if item["window_status"] not in {"before", "after"}]
    if candidates:
        reasons = ["A journal candidate exists. Use this packet to review omitted evidence and avoid duplicate entry."]
    elif relevant:
        reasons = [
            f'{item["event_id"]}: {reason}' for item in relevant for reason in item["exclusion_reasons"]
        ]
    elif events:
        reasons = ["No journal-publication event falls within the reporting window."]
    else:
        reasons = ["No journal-publication event is recorded. Use the manual workflow for this resource type."]
    return {
        "source_id": work_id,
        "source_type": data["resource_type"],
        "result": "candidate" if candidates else "excluded",
        "verification_status": CHECK_STATUS,
        "manual_entry": {"included": work is not None, "reason": reasons},
        "exclusion_reasons": [] if candidates else reasons,
        "dissemination_events": [
            {"event_id": event["id"], "kind": event["kind"], "scope": event["scope"],
             "date": event.get("date"), "date_precision": date_precision(event.get("date")),
             "window_status": window.timing(event.get("date")),
             "projection": "see journal diagnostics" if event["kind"] == "journal-publication" else "manual only"}
            for event in sorted(data.get("dissemination", []), key=lambda item: item["id"])
        ],
        "journal_events": diagnostics,
        "manual_only_fields": sorted({
            "narrative", "lifecycle", "activities", "activity_labels", "contributors.roles",
            "contributors.affiliation", "contributors.orcid", "milestones", "validation", "engagement",
            "non-journal dissemination and event evidence",
        }),
    }, [
        citation_entry(candidates[event["id"]], data, target, event)
        for event in events if event["id"] in candidates
    ]


def manual_section(work):
    if work.record_keeping_only:
        return "Archival or administrative activity only"
    if work.prior_reporting:
        return "Prior institutional reporting documented"
    if work.category == "review":
        return "Date or classification review"
    if work.previously_available:
        return "Previously available works"
    return "Current-window contributions"


MANUAL_SECTIONS = (
    "Current-window contributions", "Previously available works", "Prior institutional reporting documented",
    "Archival or administrative activity only", "Date or classification review",
)


def manual_entry(profile, system, window, works, entries):
    decisions = {entry["source_id"]: entry["manual_entry"]["reason"] for entry in entries}
    lines = [
        f"# {system} manual-entry packet", "", window.description(), "",
        "Use these records to prepare or review institutional entries. Activity classifications are Scholium "
        "suggestions for broad reporting categories. Confirm local fields, permissions, and any existing entry.",
        "",
    ]
    for section in MANUAL_SECTIONS:
        matching = [work for work in works if manual_section(work) == section]
        if matching:
            lines.extend([f"## {section}", ""])
        for work in matching:
            work_id = profile.identifier(work.record)
            lines.extend(work_details(profile, work, decisions[work_id]))
    if not works:
        lines.append("No public works have reportable activity or unresolved date or classification issues for this period.")
    return "\n".join(lines).rstrip() + "\n"


def institutional_bundle(profile, window, adapter, out):
    system, target, extension = ADAPTERS[adapter]
    works = assess_profile(profile, window)
    work_index = {work.record.id: work for work in works}
    entries = []
    candidates = []
    for record in profile.records:
        entry, projected = record_manifest(profile, record, window, target, work_index.get(record.id))
        entries.append(entry)
        candidates.extend(projected)
    manifest = {
        "adapter": adapter,
        "system": system,
        "format": target,
        "window": {"start": window.start.isoformat(), "end": window.end.isoformat()},
        "verification_status": CHECK_STATUS,
        "entries": entries,
    }
    intro = [
        f"# {system} import candidates", "",
        f"{len(candidates)} journal candidate(s). Format: {target}.",
        "Verify the import format, permissions, field mapping and duplicates in a local institutional sandbox.",
        "See [manual-entry.md](manual-entry.md) for full work summaries and evidence, "
        "and [manifest.json](manifest.json) for per-event decisions.", "",
    ]
    with generated_directory(out, adapter) as root:
        write_text(root / f"candidates.{extension}", "\n".join(candidates))
        write_text(root / "manifest.json", json_text(manifest))
        write_text(root / "manual-entry.md", manual_entry(profile, system, window, works, entries))
        write_text(root / "report.md", "\n".join(intro) + "\n" + annual_report(profile, window, assessments=works))
