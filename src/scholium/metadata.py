"""Common, explicit projections for citations and web metadata."""

from urllib.parse import quote

PUBLICATION_TYPES = frozenset({"paper", "essay"})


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
    authors = "; ".join(person["name"] for person in data["contributors"])
    date = data.get("publication_date", "")[:4]
    doi = work_doi(data)
    url = doi_url(doi) if doi else work_url(data)
    return " ".join(part for part in (f"{authors}.", f"({date})." if date else "",
                                      f'{data["title"]}.', url) if part)


def structured_data(profile, record, canonical=None):
    data = record.metadata
    schema_type = {"paper": "ScholarlyArticle", "software": "SoftwareSourceCode"}
    result = {
        "@context": "https://schema.org",
        "@type": schema_type.get(data["resource_type"], "CreativeWork"),
        "name": data["title"],
        "description": data["summary"],
        "identifier": profile.identifier(record),
        "contributor": [
            {"@type": "Person", "name": person["name"],
             **({"sameAs": f'https://orcid.org/{person["orcid"]}'} if "orcid" in person else {}),
             **({"affiliation": {"@type": "Organization", "name": person["affiliation"]}}
                if "affiliation" in person else {})}
            for person in data["contributors"]
        ],
    }
    for field, key in [("publication_date", "datePublished"), ("inception_date", "dateCreated")]:
        if field in data:
            result[key] = data[field]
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
