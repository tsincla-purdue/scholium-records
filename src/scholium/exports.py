"""Deterministic public citation and machine-readable projections."""

import csv
from io import StringIO
import re
from urllib.parse import quote

from .metadata import BIBLIOGRAPHIC_CONTEXT, bibliographic_authors, citation_event, work_doi, work_url
from .output import json_text

RIS_TYPES = {
    "dataset": "DATA",
    "interactive-resource": "ELEC",
    "living-exposition": "ELEC",
    "software": "COMP",
}
TEX_ESCAPES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#",
    "$": r"\$", "%": r"\%", "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
CSV_FIELDS = (
    "id", "title", "resource_type", "subtype", "record_state", "lifecycle", "activities",
    "contributors", "bibliographic_authors", "summary", "inception_date", "dissemination",
    "doi", "url", "tags",
)


def single_line(value):
    return " ".join(value.split())


def tex(value):
    return "".join(TEX_ESCAPES.get(char, char) for char in single_line(value))


def citation_type(data, target, event):
    journal = (
        data["resource_type"] == "paper" and event.get("kind") == "journal-publication"
        and event.get("container_title")
    )
    if target == "ris":
        return "JOUR" if journal else RIS_TYPES.get(data["resource_type"], "GEN")
    return "article" if journal else "misc"


def author_encoding_issues(authors, target):
    if authors is None:
        return ["Bibliographic authors are unspecified. Confirm the author list and order."]
    if not authors:
        return ["The record explicitly has no bibliographic authors."]
    issues = []
    for person in authors:
        if person.get("kind") == "organization":
            if target == "ris" and "," in person["name"]:
                issues.append(f'RIS cannot reliably distinguish the commas in organization {person["name"]!r}.')
        elif not person.get("personal_name") or any("," in value for value in person["personal_name"].values()):
            issues.append(f'Provide unambiguous structured personal names for author {person["name"]!r}.')
    return issues


def author_name(person, target):
    if person.get("kind") == "organization":
        return "{" + tex(person["name"]) + "}" if target == "bibtex" else single_line(person["name"])
    name = person["personal_name"]
    family = " ".join(name[key] for key in ("particle", "family") if key in name)
    given = name["given"]
    suffix = name.get("suffix")
    if target == "ris":
        return ", ".join(part for part in (family, given, suffix) if part)

    def component(value):
        # BibTeX treats an ungrouped 'and' as a name separator.
        return re.sub(r"\band\b", r"{\g<0>}", tex(value), flags=re.IGNORECASE)

    return ", ".join(component(part) for part in (family, suffix, given) if part)


def encoded_authors(data, event, target):
    authors = bibliographic_authors(data, event)
    return [] if author_encoding_issues(authors, target) else [author_name(person, target) for person in authors]


def ris_entry(identifier, data, event):
    rows = [("TY", citation_type(data, "ris", event)), ("ID", identifier), ("TI", data["title"])]
    rows.extend(("AU", name) for name in encoded_authors(data, event, "ris"))
    if publication := event.get("date"):
        rows.append(("PY", publication[:4]))
        if len(publication) == 10:
            rows.append(("DA", publication.replace("-", "/")))
    for tag, field in zip(("JO", "VL", "IS", "SP", "PB"), BIBLIOGRAPHIC_CONTEXT):
        if value := event.get(field):
            if field == "pages":
                start, _, end = re.sub(r"\s*[-–—]+\s*", "-", value).partition("-")
                rows.append((tag, start))
                if end:
                    rows.append(("EP", end))
            else:
                rows.append((tag, value))
    if doi := event.get("doi") or work_doi(data):
        rows.append(("DO", doi))
    if url := event.get("url") or work_url(data):
        rows.append(("UR", url))
    rows.append(("AB", data["summary"]))
    rows.extend(("KW", tag) for tag in data.get("tags", []))
    return "\n".join(f"{tag}  - {single_line(value)}" for tag, value in rows) + "\nER  - \n"


def bibtex_entry(identifier, data, event):
    entry_type = citation_type(data, "bibtex", event)
    fields = [("title", "{" + tex(data["title"]) + "}")]
    if names := encoded_authors(data, event, "bibtex"):
        fields.append(("author", " and ".join(names)))
    if published := event.get("date"):
        fields.append(("year", published[:4]))
        if len(published) == 10:
            fields.append(("date", published))
    for key, source in zip(("journal", "volume", "number", "pages", "publisher"), BIBLIOGRAPHIC_CONTEXT):
        if value := event.get(source):
            if source == "pages":
                value = re.sub(r"\s*[-–—]+\s*", "--", value)
            fields.append((key, tex(value)))
    if doi := event.get("doi") or work_doi(data):
        fields.append(("doi", tex(doi)))
    if url := event.get("url") or work_url(data):
        # Literal braces and backslashes would change the BibTeX field structure.
        fields.append(("url", quote(url, safe=":/?#[]@!$&'()*+,;=%~._-")))
    fields.append(("abstract", tex(data["summary"])))
    body = ",\n".join(f"  {key} = {{{value}}}" for key, value in fields)
    return f"@{entry_type}{{{identifier},\n{body}\n}}\n"


def citation_entry(identifier, data, target, event):
    writer = {"ris": ris_entry, "bibtex": bibtex_entry}[target]
    return writer(identifier, data, event)


def citation_export(profile, target):
    return "\n".join(
        citation_entry(profile.identifier(record), record.metadata, target, citation_event(record.metadata) or {})
        for record in profile.records
    )


def json_export(profile):
    return json_text({
        "profile": profile.metadata,
        "records": [
            {"identifier": profile.identifier(record), **record.metadata, "narrative": record.narrative}
            for record in profile.records
        ],
    })


def spreadsheet_text(value):
    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def csv_export(profile):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for record in profile.records:
        data = record.metadata
        row = {field: data.get(field, "") for field in CSV_FIELDS}
        row.update(
            id=profile.identifier(record),
            activities="; ".join(data["activities"]),
            doi=work_doi(data) or "",
            url=work_url(data) or "",
            tags="; ".join(data.get("tags", [])),
        )
        for field in ("contributors", "bibliographic_authors", "dissemination"):
            if field in data:
                row[field] = json_text(data[field]).strip().replace("\n", "")
        writer.writerow({field: spreadsheet_text(value) for field, value in row.items()})
    return stream.getvalue()
