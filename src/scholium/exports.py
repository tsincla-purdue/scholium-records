"""Deterministic public citation and machine-readable projections."""

import csv
from io import StringIO
import re
from urllib.parse import quote

from .metadata import work_doi, work_url
from .output import json_text

RIS_TYPES = {
    "dataset": "DATA",
    "interactive-resource": "ELEC",
    "living-exposition": "ELEC",
    "software": "COMP",
}
BIBTEX_TYPES = {"journal-article": "article"}
TEX_ESCAPES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#",
    "$": r"\$", "%": r"\%", "&": r"\&", "_": r"\_", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
CSV_FIELDS = (
    "id", "title", "resource_type", "subtype", "status", "activities",
    "contributors", "summary", "inception_date", "publication_date", "doi", "url", "tags",
)


def single_line(value):
    return " ".join(value.split())


def tex(value):
    return "".join(TEX_ESCAPES.get(char, char) for char in single_line(value))


def citation_type(data, target):
    journal = data["resource_type"] == "paper" and data.get("subtype") == "journal-article" and data.get("container_title")
    if target == "ris":
        return "JOUR" if journal else RIS_TYPES.get(data["resource_type"], "GEN")
    return BIBTEX_TYPES.get(data["subtype"], "misc") if journal else "misc"


def ris_entry(identifier, data):
    rows = [("TY", citation_type(data, "ris")), ("ID", identifier), ("TI", data["title"])]
    rows.extend(("AU", person["name"]) for person in data["contributors"])
    if publication := data.get("publication_date"):
        rows.append(("PY", publication[:4]))
        if len(publication) == 10:
            rows.append(("DA", publication.replace("-", "/")))
    for tag, field in (("JO", "container_title"), ("VL", "volume"), ("IS", "issue"), ("PB", "publisher")):
        if value := data.get(field):
            rows.append((tag, value))
    if pages := data.get("pages"):
        start, _, end = re.sub(r"\s*[-–—]+\s*", "-", pages).partition("-")
        rows.append(("SP", start))
        if end:
            rows.append(("EP", end))
    if doi := work_doi(data):
        rows.append(("DO", doi))
    if url := work_url(data):
        rows.append(("UR", url))
    rows.append(("AB", data["summary"]))
    rows.extend(("KW", tag) for tag in data.get("tags", []))
    return "\n".join(f"{tag}  - {single_line(value)}" for tag, value in rows) + "\nER  - \n"


def bibtex_entry(identifier, data):
    entry_type = citation_type(data, "bibtex")
    names = " and ".join("{" + tex(person["name"]) + "}" for person in data["contributors"])
    fields = [("title", "{" + tex(data["title"]) + "}"), ("author", names)]
    if published := data.get("publication_date"):
        fields.append(("year", published[:4]))
        if len(published) == 10:
            fields.append(("date", published))
    for key, source in (
        ("journal", "container_title"), ("volume", "volume"), ("number", "issue"),
        ("publisher", "publisher"), ("pages", "pages"),
    ):
        if value := data.get(source):
            fields.append((key, tex(value)))
    if doi := work_doi(data):
        fields.append(("doi", tex(doi)))
    if url := work_url(data):
        # Literal braces and backslashes would change the BibTeX field structure.
        fields.append(("url", quote(url, safe=":/?#[]@!$&'()*+,;=%~._-")))
    fields.append(("abstract", tex(data["summary"])))
    body = ",\n".join(f"  {key} = {{{value}}}" for key, value in fields)
    return f"@{entry_type}{{{identifier},\n{body}\n}}\n"


def citation_export(profile, target, records=None):
    writer = {"ris": ris_entry, "bibtex": bibtex_entry}[target]
    selected = profile.records if records is None else records
    return "\n".join(writer(profile.identifier(record), record.metadata) for record in selected)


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
            contributors=json_text(data["contributors"]).strip().replace("\n", ""),
            doi=work_doi(data) or "",
            url=work_url(data) or "",
            tags="; ".join(data.get("tags", [])),
        )
        writer.writerow({field: spreadsheet_text(value) for field, value in row.items()})
    return stream.getvalue()
