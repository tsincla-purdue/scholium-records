"""Load and validate local data and select the records a reader may see."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import date
from importlib.resources import files
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
import yaml

SCHEMA_VERSION = "0.1"
ACTIVITIES = ("research", "teaching", "service", "outreach")
EVIDENCE_FIELDS = (
    "links", "identifiers", "related", "dissemination", "milestones", "validation", "engagement",
)
PUBLIC_DISSEMINATION = frozenset({"public-release", "preprint", "journal-publication"})
OBSOLETE_FIELDS = {
    "status": "use record_state (draft, listed, withdrawn) and choose lifecycle independently",
    "ongoing": "choose an explicit lifecycle such as active",
    "publication_date": "add a typed dissemination event with an evidenced date or omit its date",
    **{key: f"move {key} to the relevant dissemination event"
       for key in ("container_title", "publisher", "volume", "issue", "pages")},
}
DOI = re.compile(r"10\.[0-9]{4,}/[^\s<>]+", re.ASCII)
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
WINDOWS_RESERVED = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{index}" for prefix in ("com", "lpt") for index in range(1, 10)
}
formats = FormatChecker()


class InputError(ValueError):
    """A problem with project data or command options."""


class RecordLoader(yaml.SafeLoader):
    """Keep ISO dates as strings and reject aliases and duplicate mapping keys."""

    yaml_implicit_resolvers = {
        initial: [
            (tag, pattern) for tag, pattern in resolvers
            if tag != "tag:yaml.org,2002:timestamp"
        ]
        for initial, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            event = self.get_event()
            raise yaml.YAMLError(f"YAML aliases are unsupported at {event.start_mark}")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise yaml.YAMLError(f"Expected a string key at {key_node.start_mark}")
            if key in mapping:
                raise yaml.YAMLError(f"Duplicate key {key!r} at {key_node.start_mark}")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


@formats.checks("http-url", raises=ValueError)
def is_http_url(value):
    if not isinstance(value, str):
        return True
    if re.search(r"[\s\\\x00-\x1f\x7f]", value):
        return False
    parsed = urlsplit(value)
    return (
        parsed.scheme in {"http", "https"} and bool(parsed.hostname)
        and parsed.username is None and parsed.password is None
        and (parsed.port is None or parsed.port > 0)
    )


@formats.checks("scholium-date", raises=ValueError)
def is_date(value):
    if not isinstance(value, str):
        return True
    return bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)) and bool(date.fromisoformat(value))


@formats.checks("scholium-year", raises=ValueError)
def is_date_or_year(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}", value):
        return int(value) > 0
    return is_date(value)


@formats.checks("scholium-doi")
def is_doi(value):
    return not isinstance(value, str) or bool(DOI.fullmatch(value))


def date_bounds(value):
    """Return the inclusive range described by a validated ISO date or year."""
    if len(value) == 4:
        return date(int(value), 1, 1), date(int(value), 12, 31)
    day = date.fromisoformat(value)
    return day, day


@formats.checks("orcid")
def is_orcid(value):
    if not isinstance(value, str):
        return True
    if not re.fullmatch(r"[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]", value):
        return False
    digits = value.replace("-", "")
    total = 0
    for digit in digits[:-1]:
        total = (total + int(digit)) * 2
    return digits[-1] == "0123456789X"[(12 - total % 11) % 11]


@dataclass(frozen=True)
class Record:
    metadata: dict
    narrative: str

    @property
    def id(self):
        return self.metadata["id"]


@dataclass(frozen=True)
class Profile:
    metadata: dict
    records: tuple[Record, ...]

    def identifier(self, record):
        return f'{self.metadata["id"]}:{record.id}'

    def select(self, *, include_private=False):
        visible = {
            record.id for record in self.records
            if record.metadata["record_state"] == "listed"
            and (include_private or record.metadata["visibility"] == "public")
        }
        records = []
        for record in self.records:
            if record.id not in visible:
                continue
            data = deepcopy(record.metadata)
            for field in EVIDENCE_FIELDS:
                if field in data:
                    data[field] = [
                        item for item in data[field]
                        if item["visibility"] == "public" or include_private
                    ]
            if "related" in data:
                data["related"] = [
                    relation for relation in data["related"]
                    if "id" not in relation or relation["id"] in visible
                ]
            events = {event["id"] for event in data.get("dissemination", [])}
            for milestone in data.get("milestones", []):
                if "dissemination_id" in milestone and milestone["dissemination_id"] not in events:
                    del milestone["dissemination_id"]
            records.append(Record(data, record.narrative))
        metadata = deepcopy(self.metadata)
        if "links" in metadata:
            metadata["links"] = [
                link for link in metadata["links"]
                if link["visibility"] == "public" or include_private
            ]
        return Profile(metadata, tuple(records))


def validator(name):
    source = files("scholium._schemas").joinpath(f"v{SCHEMA_VERSION}", f"{name}.schema.json")
    schema = json.loads(source.read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=formats)


def read_source(path):
    if path.is_symlink() or not path.is_file():
        raise InputError(f"{path}: expected a regular file within the profile")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeError as exc:
        raise InputError(f"{path}: expected valid UTF-8") from exc


def load_yaml(path, schema, *, obsolete_fields=None):
    try:
        data = yaml.load(read_source(path), Loader=RecordLoader)
    except (yaml.YAMLError, RecursionError) as exc:
        raise InputError(f"{path}: invalid YAML\n{exc}") from exc
    problems = []
    if obsolete_fields and isinstance(data, dict):
        for field, guidance in obsolete_fields.items():
            if field in data:
                problems.append(f"{path}:$.{field}: obsolete field; {guidance}")
    if problems:
        raise InputError("\n".join(problems))
    for error in sorted(schema.iter_errors(data), key=lambda error: error.json_path):
        problems.append(f"{path}:{error.json_path}: {error.message}")
    if problems:
        raise InputError("\n".join(problems))
    return data


def validate_record(path, data, activity_mapping):
    if data["id"] != path.parent.name or not SLUG.fullmatch(data["id"]):
        raise InputError(f"{path}:$.id: expected the record directory name as a lowercase slug")
    if data["id"] in WINDOWS_RESERVED:
        raise InputError(f"{path}:$.id: reserved filename on Windows")

    activities = set(data.get("activities", []))
    for label in data.get("activity_labels", []):
        if label not in activity_mapping:
            raise InputError(f"{path}:$.activity_labels: no profile mapping for {label!r}")
        activities.update(activity_mapping[label])
    data["activities"] = [activity for activity in ACTIVITIES if activity in activities]

    validate_events_and_authors(path, data)
    for index, identifier in enumerate(data.get("identifiers", [])):
        kind, value = identifier["type"], identifier["value"]
        if (kind == "doi" and not is_doi(value)) or (kind == "url" and not formats.conforms(value, "http-url")):
            raise InputError(f"{path}:$.identifiers[{index}].value: invalid {kind}")
    for index, observation in enumerate(data.get("engagement", [])):
        value = observation["value"]
        if isinstance(value, float) and not math.isfinite(value):
            raise InputError(f"{path}:$.engagement[{index}].value: expected a finite number")


def validate_events_and_authors(path, data):
    contributor_ids = validate_unique_ids(path, data, "contributors")
    event_ids = validate_unique_ids(path, data, "dissemination")
    validate_unique_ids(path, data, "milestones")
    events = data.get("dissemination", [])
    milestones = data.get("milestones", [])
    validate_author_references(path, "$", data, contributor_ids)
    inception = data.get("inception_date")
    first_public = None
    for index, event in enumerate(events):
        location = f"$.dissemination[{index}]"
        validate_author_references(path, location, event, contributor_ids)
        if event.get("first_public"):
            if first_public is not None:
                raise InputError(f"{path}:{location}.first_public: only one supported first-public event is allowed")
            first_public = event
    if first_public and "date" in first_public:
        first_date, _ = date_bounds(first_public["date"])
        for index, event in enumerate(events):
            if (event["scope"] == "work" and event["kind"] in PUBLIC_DISSEMINATION
                    and "date" in event and date_bounds(event["date"])[1] < first_date):
                raise InputError(
                    f"{path}:$.dissemination[{index}].date: precedes the asserted first-public event"
                )
    for field, items in (("dissemination", events), ("milestones", milestones)):
        for index, item in enumerate(items):
            if inception and "date" in item and date_bounds(item["date"])[1] < date_bounds(inception)[0]:
                raise InputError(f"{path}:$.{field}[{index}].date: precedes inception")
    for index, milestone in enumerate(milestones):
        event_id = milestone.get("dissemination_id")
        if event_id is not None and event_id not in event_ids:
            raise InputError(f"{path}:$.milestones[{index}].dissemination_id: unknown event {event_id!r}")


def validate_unique_ids(path, data, field):
    seen = set()
    for index, item in enumerate(data.get(field, [])):
        item_id = item["id"]
        if item_id in seen:
            raise InputError(f"{path}:$.{field}[{index}].id: duplicate ID {item_id!r}")
        seen.add(item_id)
    return seen


def validate_author_references(path, location, data, contributor_ids):
    for index, author_id in enumerate(data.get("bibliographic_authors", [])):
        if author_id not in contributor_ids:
            raise InputError(f"{path}:{location}.bibliographic_authors[{index}]: unknown contributor {author_id!r}")


def load_profile(root: Path):
    metadata = load_yaml(root / "profile.yaml", validator("profile"))
    site_url = metadata.get("site_url")
    if site_url and (urlsplit(site_url).query or urlsplit(site_url).fragment):
        raise InputError(f"{root / 'profile.yaml'}:$.site_url: expected a site root without a query or fragment")
    activity_mapping = metadata.get("activity_mapping", {})
    records_dir = root / "records"
    if records_dir.is_symlink() or not records_dir.is_dir():
        raise InputError(f"{records_dir}: expected a records directory within the profile")

    schema = validator("record")
    records = {}
    errors = []
    for folder in sorted(records_dir.iterdir()):
        if folder.is_symlink():
            errors.append(f"{folder}: symlinks are unsupported within records")
            continue
        if not folder.is_dir():
            continue
        source = folder / "record.yaml"
        try:
            data = load_yaml(source, schema, obsolete_fields=OBSOLETE_FIELDS)
            validate_record(source, data, activity_mapping)
            narrative = read_source(folder / "index.md")
            if not narrative.strip():
                raise InputError(f"{folder / 'index.md'}: expected a significance narrative")
            records[data["id"]] = Record(data, narrative)
        except InputError as exc:
            errors.append(str(exc))

    for record in records.values():
        for index, relation in enumerate(record.metadata.get("related", [])):
            if "id" in relation and (relation["id"] not in records or relation["id"] == record.id):
                source = records_dir / record.id / "record.yaml"
                errors.append(f"{source}:$.related[{index}].id: invalid local reference {relation['id']!r}")
    if errors:
        raise InputError("\n".join(errors))
    return Profile(metadata, tuple(records.values()))
