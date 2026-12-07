"""Annual event accounting and conservative institutional candidate bundles."""

from dataclasses import dataclass
from datetime import date
from html import escape
import re

from .exports import citation_export, citation_type, single_line
from .metadata import work_doi, work_url
from .model import ACTIVITIES, InputError, formats
from .output import generated_directory, json_text, write_text

ADAPTERS = {
    "elements": ("Symplectic Elements", "ris", "ris"),
    "faculty-success": ("Watermark Faculty Success", "bibtex", "bib"),
}
CHECK_STATUS = "unverified-institutional-import"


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

    def publication(self, value):
        if value is None:
            return "unknown"
        if len(value) == 4:
            first, last = date(int(value), 1, 1), date(int(value), 12, 31)
        else:
            first = last = date.fromisoformat(value)
        if self.start <= first and last <= self.end:
            return "in-period"
        if first <= self.end and last >= self.start:
            return "ambiguous"
        return "outside-period"

    def includes(self, value):
        return self.start <= date.fromisoformat(value) <= self.end


def md(value):
    """Render source strings as Markdown text without introducing formatting."""
    return re.sub(r"([\\\x60*_\[\]#!|~])", r"\\\1", escape(single_line(str(value)), quote=False))


def md_link(label, url):
    return f"[{md(label)}](<{url.replace('<', '%3C').replace('>', '%3E')}>)"


def annual_report(profile, window, *, include_private=False):
    by_activity = {activity: [] for activity in ACTIVITIES}
    review = []
    first_count = updated_count = 0
    for record in profile.records:
        data = record.metadata
        publication = window.publication(data.get("publication_date"))
        milestones = sorted((item for item in data.get("milestones", []) if window.includes(item["date"])),
                            key=lambda item: (item["date"], item["id"]))
        if publication == "in-period":
            first_count += 1
            label = "First published in period"
        elif milestones:
            updated_count += 1
            label = "Updated in period (documented milestone)"
        elif publication in {"unknown", "ambiguous"}:
            review.append((record, publication))
            continue
        else:
            continue
        by_activity[data["activities"][0]].append((record, label, milestones))

    lines = [
        f'# {md(profile.metadata["name"])} — scholarly activity',
        "",
        f"Reporting window: {window.start.isoformat()} through {window.end.isoformat()} (inclusive).",
        "",
    ]
    if include_private:
        lines.extend(["> **Private report.** Contains local evidence. Keep this file out of published artifacts.", ""])
    lines.extend([
        f"- First published in period: {first_count}",
        f"- Updated in period: {updated_count}",
        f"- Total works with dated activity: {first_count + updated_count}",
        "",
        "Each work appears once under its primary activity. Additional activities are listed on the work.",
        "",
    ])
    for activity, entries in by_activity.items():
        if not entries:
            continue
        lines.extend([f"## {activity.title()}", ""])
        for record, label, milestones in entries:
            data = record.metadata
            creators = ", ".join(person["name"] for person in data["contributors"])
            lines.extend([
                f'### {md(data["title"])}', "",
                f"- Record: {md(profile.identifier(record))}",
                f"- Activity: {label}",
                f'- Classifications: {md(", ".join(data["activities"]))}',
                f"- Contributors: {md(creators)}",
                f'- First publication: {data.get("publication_date", "unknown")}',
                "",
                md(data["summary"]),
                "",
            ])
            for link in data.get("links", []):
                lines.append(f'- {md_link(link["label"], link["url"])}')
            for item in data.get("validation", []):
                text = f'{item["kind"]} ({item["status"]}): {item["scope"]}'
                if item.get("reference"):
                    text += f' ({item["reference"]})'
                lines.append(f'- Validation: {md(text)}' + (
                    f' — {md_link("evidence", item["evidence_url"])}' if "evidence_url" in item else ""
                ))
            for milestone in milestones:
                text = f'- {milestone["date"]}: {md(milestone["description"])}'
                if "version_identifier" in milestone:
                    text += f' (version {md(milestone["version_identifier"])})'
                if "roles" in milestone:
                    text += f' · {md(", ".join(milestone["roles"]))}'
                if "evidence_url" in milestone:
                    text += f' — {md_link("milestone evidence", milestone["evidence_url"])}'
                lines.append(text)
            lines.append("")
    if review:
        lines.extend(["## Publication date needs review", "", "These works have no dated activity in the period.", ""])
        for record, publication in review:
            reason = "publication date unknown" if publication == "unknown" else "year-only date overlaps the window"
            validation = ", ".join(f'{item["kind"]} ({item["status"]})'
                                   for item in record.metadata.get("validation", []))
            suffix = f' · Validation: {md(validation)}' if validation else ""
            lines.append(f'- {md(record.metadata["title"])} ({md(profile.identifier(record))}) · {reason}{suffix}')
    return "\n".join(lines).rstrip() + "\n"


RIS_FIELDS = {
    "title": "TI", "contributors.name": "AU", "publication_date": "PY/DA",
    "container_title": "JO", "volume": "VL", "issue": "IS", "pages": "SP/EP",
    "publisher": "PB", "summary": "AB", "tags": "KW",
}
BIB_FIELDS = {
    "title": "title", "contributors.name": "author", "publication_date": "year/date",
    "container_title": "journal", "volume": "volume", "issue": "number",
    "pages": "pages", "publisher": "publisher", "summary": "abstract",
}


def manifest_entry(profile, record, window, target):
    data = record.metadata
    publication = window.publication(data.get("publication_date"))
    warnings = []
    reasons = []
    if publication != "in-period":
        reasons.append({
            "unknown": "Publication date unknown; review for manual entry.",
            "ambiguous": "Year-only publication date overlaps the reporting window.",
            "outside-period": "First publication outside this reporting window.",
        }[publication])
    if (data["resource_type"] != "paper" or data.get("subtype") != "journal-article"
            or not data.get("container_title")):
        reasons.append("No conservative institutional type mapping for this record.")
    mapped = {}
    unmapped = sorted(field for field in data if field != "schema_version") + ["narrative"]
    if not reasons:
        fields = RIS_FIELDS if target == "ris" else BIB_FIELDS
        mapped = {key: tag for key, tag in fields.items()
                  if key.startswith("contributors.") or data.get(key)}
        mapped.update({
            "id (namespaced)": "ID" if target == "ris" else "citation key",
            "resource_type + subtype": "TY" if target == "ris" else "entry type",
        })
        unmapped = sorted(set(unmapped) - fields.keys() - {"id", "resource_type", "subtype", "contributors"})
        unmapped.extend(["contributors.affiliation", "contributors.orcid", "contributors.roles"])
        if work_doi(data):
            mapped["first work DOI"] = "DO" if target == "ris" else "doi"
        if work_url(data):
            mapped["first work URL or link"] = "UR" if target == "ris" else "url"
        if data.get("identifiers") or data.get("links"):
            warnings.append("Only the first work DOI and the preferred work URL are projected.")
        if target == "bibtex" and len(data["publication_date"]) == 10:
            warnings.append("Classic BibTeX importers may ignore the full date field.")
        warnings.append("Confirm type, author parsing, date precision, and deduplication in a sandbox.")
    return {
        "source_id": profile.identifier(record),
        "source_type": data["resource_type"],
        "target_type": None if reasons else citation_type(data, target),
        "result": "excluded" if reasons else "candidate",
        "mapped_fields": mapped,
        "unmapped_fields": sorted(unmapped),
        "exclusion_reasons": reasons,
        "warnings": warnings,
        "verification_status": CHECK_STATUS,
    }


def institutional_bundle(profile, window, adapter, out):
    system, target, extension = ADAPTERS[adapter]
    entries = [manifest_entry(profile, record, window, target) for record in profile.records]
    candidates = [record for record, entry in zip(profile.records, entries) if entry["result"] == "candidate"]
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
        f"{len(candidates)} candidate(s). Format: {target}.",
        "Verify the import format, permissions, field mapping and duplicates in a local institutional sandbox.",
        "The candidate file represents only first publications. Milestones are recorded below.", "",
    ]
    for entry in entries:
        detail = " ".join(entry["exclusion_reasons"] or entry["warnings"])
        intro.append(f'- {md(entry["source_id"])} · {entry["result"]}. {md(detail)}')
    with generated_directory(out, adapter) as root:
        write_text(root / f"candidates.{extension}", citation_export(profile, target, candidates))
        write_text(root / "manifest.json", json_text(manifest))
        write_text(root / "report.md", "\n".join(intro) + "\n\n" + annual_report(profile, window))
