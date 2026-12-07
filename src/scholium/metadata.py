"""Common projections for attribution, citations, and web metadata."""

from urllib.parse import quote

from .model import PUBLIC_DISSEMINATION

PUBLICATION_TYPES = frozenset({"paper", "essay"})
BIBLIOGRAPHIC_CONTEXT = ("container_title", "volume", "issue", "pages", "publisher")


def first_public_event(data):
    return next((event for event in data.get("dissemination", []) if event.get("first_public")), None)


def work_dissemination(data):
    return [
        event for event in data.get("dissemination", [])
        if event["scope"] == "work" and event["kind"] in PUBLIC_DISSEMINATION
    ]


def journal_events(data):
    return [event for event in data.get("dissemination", []) if event["kind"] == "journal-publication"]


def citation_event(data):
    journals = journal_events(data)
    if data["resource_type"] == "paper" and len(journals) == 1:
        return journals[0]
    public_events = work_dissemination(data)
    return first_public_event(data) or (public_events[0] if len(public_events) == 1 else None)


def bibliographic_authors(data, event=None):
    references = (event or {}).get("bibliographic_authors", data.get("bibliographic_authors"))
    if references is None:
        return None
    people = {person["id"]: person for person in data["contributors"]}
    return [people[reference] for reference in references]


def work_doi(data):
    return next((item["value"] for item in data.get("identifiers", [])
                 if item["type"] == "doi" and item["scope"] == "work"), None)


def doi_url(doi):
    return "https://doi.org/" + quote(doi, safe="/")


def work_url(data):
    return next(
        (item["value"] for item in data.get("identifiers", [])
         if item["type"] == "url" and item["scope"] == "work"),
        next((link["url"] for link in data.get("links", [])), None),
    )


def citation(data):
    event = citation_event(data) or {}
    authors = "; ".join(person["name"] for person in bibliographic_authors(data, event) or [])
    date = event.get("date", "")[:4]
    doi = event.get("doi") or work_doi(data)
    url = doi_url(doi) if doi else event.get("url") or work_url(data)
    return " ".join(part for part in (f"{authors}." if authors else "", f"({date})." if date else "",
                                      f'{data["title"]}.', url) if part)


def person_schema(person):
    org = person.get("kind") == "organization"
    result = {"@type": "Organization" if org else "Person", "name": person["name"]}
    if "affiliation" in person and not org:
        result["affiliation"] = {"@type": "Organization", "name": person["affiliation"]}
    if "orcid" in person and not org:
        result["sameAs"] = f'https://orcid.org/{person["orcid"]}'
    if name := person.get("personal_name"):
        result.update(givenName=name["given"], familyName=name["family"])
    return result


def structured_data(profile, record, canonical=None):
    data = record.metadata
    schema_type = {"paper": "ScholarlyArticle", "software": "SoftwareSourceCode"}
    authors = bibliographic_authors(data)
    author_ids = {person["id"] for person in authors or []}
    result = {
        "@context": "https://schema.org",
        "@type": schema_type.get(data["resource_type"], "CreativeWork"),
        "name": data["title"],
        "description": data["summary"],
        "identifier": profile.identifier(record),
        "contributor": [person_schema(person) for person in data["contributors"] if person["id"] not in author_ids],
    }
    if authors is not None:
        result["author"] = [person_schema(person) for person in authors]
    first_public = first_public_event(data) or {}
    if "date" in first_public:
        result["datePublished"] = first_public["date"]
    if "inception_date" in data:
        result["dateCreated"] = data["inception_date"]
    if url := canonical or work_url(data):
        result["url"] = url
    if doi := work_doi(data):
        result["sameAs"] = doi_url(doi)
    if data["resource_type"] == "software":
        source_link = next((link["url"] for link in data.get("links", [])
                            if link["label"].casefold() == "source repository"), None)
        if source_link:
            result["codeRepository"] = source_link
    return result
