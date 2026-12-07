"""Render a browsable static site from the public projection."""

from collections import defaultdict
from importlib.resources import files
import re

from jinja2 import Environment, PackageLoader, select_autoescape
from markupsafe import Markup

from .metadata import PUBLICATION_TYPES, citation, citation_event, structured_data
from .model import InputError
from .narrative import narrative_html
from .output import generated_directory, write_text

BASE_PATH = re.compile(r"(?:/[A-Za-z0-9_-][A-Za-z0-9_.-]*)+/?")


def label(slug):
    return slug.replace("-", " ")


def validate_base_path(value):
    if value in ("", "/"):
        return ""
    if not BASE_PATH.fullmatch(value):
        raise InputError("--base-path must be a root-relative path such as /scholium-records")
    return value.rstrip("/")


def build_site(profile, out, base_path=""):
    profile = profile.select()
    base_path = validate_base_path(base_path)
    records = sorted(profile.records, key=lambda item: (item.metadata["title"].casefold(), item.id))
    record_urls = {record.id: f"/records/{record.id}/" for record in records}
    record_titles = {record.id: record.metadata["title"] for record in records}
    environment = Environment(
        loader=PackageLoader("scholium", "templates"),
        autoescape=select_autoescape(("html",)),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    environment.filters["label"] = label
    environment.filters["citation_event"] = citation_event
    environment.globals.update(
        profile=profile.metadata,
        href=lambda path: base_path + path,
        record_urls=record_urls,
        record_titles=record_titles,
    )
    with generated_directory(out, "site") as root:
        def render(filename, template, **data):
            html = environment.get_template(template).render(**data)
            write_text(root / filename, html.rstrip() + "\n")

        ongoing = [record for record in records if record.metadata["lifecycle"] == "active"]
        render("index.html", "home.html", title=profile.metadata["title"],
               records=[record for record in records if record not in ongoing], ongoing=ongoing)
        publications = [record for record in records if record.metadata["resource_type"] in PUBLICATION_TYPES]
        publications.sort(key=lambda record: (citation_event(record.metadata) or {}).get("date", ""), reverse=True)
        render("publications/index.html", "publications.html", title="Publications", records=publications)

        by_type, by_tag, by_year = (defaultdict(list) for _ in range(3))
        for record in records:
            data = record.metadata
            by_type[data["resource_type"]].append(record)
            for tag in sorted(data.get("tags", [])):
                by_tag[tag].append(record)
            years = {event["date"][:4] for event in data.get("dissemination", []) if "date" in event}
            for year in sorted(years) or ["Unknown"]:
                by_year[year].append(record)
            site_url = profile.metadata.get("site_url")
            canonical = site_url.rstrip("/") + record_urls[record.id] if site_url else None
            render(f"records/{record.id}/index.html", "record.html",
                   title=data["title"], data=data, identifier=profile.identifier(record),
                   narrative=Markup(narrative_html(record.narrative)),
                   citation=citation(data), jsonld=structured_data(profile, record, canonical),
                   canonical=canonical,
                   events=sorted(data.get("dissemination", []),
                                 key=lambda event: (event.get("date", "9999-12-31"), event["id"])),
                   milestones=sorted(data.get("milestones", []), key=lambda item: (item["date"], item["id"])))
        for route, name, groups, index in (
            ("types", "Resource types", sorted(by_type.items()), "type"),
            ("tags", "Tags", sorted(by_tag.items()), "tag"),
            ("years", "Dissemination years", sorted(by_year.items(), reverse=True), "year"),
        ):
            render(f"{route}/index.html", "index.html", title=name, groups=groups, index=index)
        css = files("scholium").joinpath("templates", "style.css").read_text(encoding="utf-8")
        write_text(root / "style.css", css)
        write_text(root / ".nojekyll", "")
