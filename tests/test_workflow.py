from copy import deepcopy
import csv
import json
from pathlib import Path
import re
import shutil

import bibtexparser
from bibtexparser.customization import splitname
from jsonschema import Draft202012Validator
import pytest
import rispy
import yaml

from scholium.cli import main
from scholium.model import InputError, load_profile, validator

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "profiles" / "thomas-sinclair"
EXAMPLE = ROOT / "profiles" / "example"


@pytest.fixture
def profile(tmp_path):
    return Path(shutil.copytree(EXAMPLE, tmp_path / "external-profile"))


def read(path):
    return path.read_text(encoding="utf-8")


def export(profile, format, out, *options):
    argv = ["export", "--profile", str(profile), "--format", format, "--out", str(out), *options]
    assert main(argv) == 0
    return out


def build(profile, out, *options):
    assert main(["build", "--profile", str(profile), "--out", str(out), *options]) == 0
    return out


def record_yaml(profile, record_id="river-temperature-notebook"):
    return profile / "records" / record_id / "record.yaml"


def change_record(profile, record_id="river-temperature-notebook", **changes):
    source = record_yaml(profile, record_id)
    data = yaml.safe_load(read(source))
    data.update(changes)
    source.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return source


def test_published_schemas_are_valid_and_packaged():
    for name in ("record", "profile"):
        actual = validator(name).schema
        Draft202012Validator.check_schema(actual)
        assert actual == json.loads(read(ROOT / "schemas" / "v0.1" / f"{name}.schema.json"))


def test_pilot_renders_navigable_subpath_and_provenance(tmp_path):
    out = build(PILOT, tmp_path / "site", "--base-path", "/scholium-records/")
    record = read(out / "records" / "ladybugs" / "index.html")
    home = read(out / "index.html")
    assert "Ladybugs &amp; Fireflies" in home
    assert "Ongoing investigations" in home and "Origami Lab" in home
    assert '<code>vvᵀ</code>' in record
    assert "2026-11-17" in record and "first public release date remain unknown" in record
    assert "purdue.edu/~tsincla/ladybugs/" in record
    jsonld = json.loads(re.search(r'type="application/ld\+json">(.*?)</script>', record).group(1))
    assert jsonld["@type"] == "CreativeWork" and "datePublished" not in jsonld
    assert jsonld["identifier"] == "thomas-sinclair:ladybugs"
    assert "author" not in jsonld and jsonld["contributor"][0]["name"] == "Thomas Sinclair"
    origami = read(out / "records" / "origami-lab" / "index.html")
    assert "active" in origami and "datePublished" not in origami
    assert "Ladybugs" not in read(out / "publications" / "index.html")
    assert not (out / "records" / "polymath-club").exists()

    for file in out.rglob("*.html"):
        for href in re.findall(r'href="([^"]+)"', read(file)):
            if href.startswith("/"):
                assert href.startswith("/scholium-records/")
                local, _, anchor = href.removeprefix("/scholium-records/").partition("#")
                dest = out / local
                dest = dest / "index.html" if dest.is_dir() else dest
                assert dest.is_file(), href
                if anchor:
                    assert f'id="{anchor}"' in read(dest), href


def test_export_parsers_unicode_multiple_authors_and_escaping(tmp_path, profile):
    source = yaml.safe_load(read(record_yaml(profile)))
    events = source["dissemination"]
    events[1].update(doi="10.9999/journal", url="https://example.org/a?x=y&z=q%23")
    source["contributors"][0]["personal_name"].update(family="Cruz", particle="de la", suffix="Jr.")
    change_record(profile, title="Amélie & ζ {vectors} #1\nER  - injected", dissemination=events,
                  contributors=list(reversed(source["contributors"])), identifiers=[
        {"type": "doi", "value": "10.9999/example", "scope": "work", "visibility": "public"},
        {"type": "doi", "value": "10.9999/version", "scope": "version", "visibility": "public"},
        {"type": "url", "value": "https://example.org/a?x=y&z=q%23", "scope": "work", "visibility": "public"},
    ])
    ris = rispy.loads(read(export(profile, "ris", tmp_path / "sample.ris")))
    bib = bibtexparser.loads(read(export(profile, "bibtex", tmp_path / "sample.bib"))).entries
    assert len(ris) == len(bib) == 3
    journal = next(item for item in ris if item["type_of_reference"] == "JOUR")
    article = next(item for item in bib if item["ENTRYTYPE"] == "article")
    assert journal["authors"] == ["de la Cruz, Amélie, Jr.", "Rivermere Field and Monitoring Group"]
    encoded_person, encoded_org = article["author"].split(" and {", 1)
    assert splitname(encoded_person) == {"first": ["Amélie"], "last": ["Cruz"], "von": ["de", "la"], "jr": ["Jr."]}
    assert splitname("{" + encoded_org) == {
        "first": [], "last": ["{Rivermere Field and Monitoring Group}"], "von": [], "jr": [],
    }
    assert "Kai Okafor" not in article["author"]
    assert "Amélie & ζ {vectors}" in journal["title"]
    assert r"Amélie \& ζ \{vectors\} \#1" in article["title"]
    assert journal["doi"] == article["doi"] == "10.9999/journal"
    assert journal["urls"] == [article["url"]] and article["url"] == "https://example.org/a?x=y&z=q%23"
    assert article["ID"] == "example:river-temperature-notebook"
    assert journal["year"] == article["year"] == "2026"


@pytest.mark.parametrize(("changes", "message"), [
    ({"id": "river-sensor-data"}, "record directory name"),
    ({"id": "../outside"}, "$.id"),
    ({"publication_date": "2026-02-30"}, "add a typed dissemination event"),
    ({"status": "published"}, "use record_state"),
    ({"ongoing": True}, "choose an explicit lifecycle"),
    ({"lifecycle": "published"}, "$.lifecycle"),
    ({"bibliographic_authors": ["missing"]}, "$.bibliographic_authors[0]: unknown contributor"),
    ({"bibliographic_authors": ["kai-okafor", "kai-okafor"]}, "$.bibliographic_authors"),
    ({"dissemination": [{"id": "bad-date", "kind": "preprint", "scope": "work",
                       "date": "2026-02-30", "visibility": "public"}]}, "$.dissemination[0].date"),
    ({"dissemination": [{"id": "bad-scope", "kind": "public-release", "scope": "issue",
                       "visibility": "public"}]}, "$.dissemination[0].scope"),
    ({"inception_date": "2027"}, "precedes inception"),
    ({"resource_type": "patent"}, "$.resource_type"),
    ({"visibility": "secret"}, "$.visibility"),
    ({"related": [{"id": "missing", "relation": "uses", "visibility": "public"}]}, "invalid local reference"),
    ({"links": [{"label": "bad", "url": "javascript:alert(1)", "visibility": "public"}]}, "$.links[0].url"),
    ({"links": [{"label": "missing visibility", "url": "https://example.org"}]}, "'visibility' is a required property"),
    ({"activity_labels": ["missing"]}, "no profile mapping"),
    ({"engagement": [{"metric": "views", "source": "example", "observed_date": "2026-01-01",
                      "value": float("inf"), "visibility": "public"}]}, "finite number"),
])
def test_bad_records_have_a_location(profile, changes, message):
    source = change_record(profile, **changes)
    with pytest.raises(InputError) as error:
        load_profile(profile)
    assert str(source) in str(error.value)
    assert message in str(error.value)


def test_duplicate_event_id_and_safe_yaml(profile):
    source = profile / "records" / "river-temperature-notebook" / "record.yaml"
    existing = yaml.safe_load(read(source))
    change_record(profile, milestones=existing["milestones"] + [deepcopy(existing["milestones"][0])])
    with pytest.raises(InputError, match="duplicate ID"):
        load_profile(profile)
    source.write_text("visibility: private\nvisibility: public\n", encoding="utf-8")
    with pytest.raises(InputError, match="Duplicate key"):
        load_profile(profile)
    source.write_text("!!python/object/apply:builtins.print [unsafe]\n", encoding="utf-8")
    with pytest.raises(InputError, match="invalid YAML"):
        load_profile(profile)


def test_no_symlink_reads_and_no_profile_overwrite(profile, tmp_path, capsys):
    source = profile / "records" / "river-temperature-notebook" / "index.md"
    assert main(["build", "--profile", str(profile), "--out", str(profile / "site")]) == 1
    assert "must be outside the profile" in capsys.readouterr().err
    target = tmp_path / "outside.md"
    target.write_text("outside content", encoding="utf-8")
    source.unlink()
    try:
        source.symlink_to(target)
    except OSError:
        pytest.skip("creating symlinks requires a Windows privilege")
    with pytest.raises(InputError, match="expected a regular file"):
        load_profile(profile)


def test_public_outputs_filter_all_private_evidence_and_nonpublic_records(tmp_path, profile, capsys):
    secret = "PRIVATE-DO-NOT-LEAK"
    data_source = profile / "records" / "river-sensor-data" / "record.yaml"
    data = yaml.safe_load(read(data_source))
    data.update(title=secret, visibility="private")
    data_source.write_text(yaml.safe_dump(data), encoding="utf-8")

    draft_dir = profile / "records" / "draft-test"
    draft_dir.mkdir()
    draft_data = deepcopy(data)
    draft_data.update(id="draft-test", title="DRAFT-DO-NOT-LEAK", record_state="draft", visibility="public")
    (draft_dir / "record.yaml").write_text(yaml.safe_dump(draft_data), encoding="utf-8")
    (draft_dir / "index.md").write_text("Draft test only.", encoding="utf-8")

    withdrawn = profile / "records" / "withdrawn-test"
    withdrawn.mkdir()
    withdrawn_data = {**draft_data, "id": "withdrawn-test", "record_state": "withdrawn"}
    (withdrawn / "record.yaml").write_text(yaml.safe_dump(withdrawn_data), encoding="utf-8")
    (withdrawn / "index.md").write_text("Withdrawn test only.", encoding="utf-8")
    events = yaml.safe_load(read(record_yaml(profile)))["dissemination"]
    events.append({
        "id": "secret-event-link", "date": "2026-02-01", "kind": "other", "scope": "version",
        "visibility": "private", "version_identifier": secret, "reference": secret,
        "bibliographic_authors": ["kai-okafor"], "url": "https://example.org/private",
    })
    change_record(
        profile,
        dissemination=events,
        links=[{"label": secret, "url": "https://example.org/private", "visibility": "private"}],
        identifiers=[{"type": "other", "value": secret, "scope": "work", "visibility": "private"}],
        related=[
            {"id": "river-sensor-data", "relation": "uses", "visibility": "public"},
            {"id": "draft-test", "relation": "draft", "visibility": "public"},
            {"url": "https://example.org/private", "relation": secret, "visibility": "private"},
        ],
        milestones=[
            {"id": "secret-event", "date": "2026-02-01", "kind": "discovery",
             "description": secret, "visibility": "private"},
            {"id": "public-development", "date": "2026-02-04", "kind": "discovery",
             "description": "Public result", "dissemination_id": "secret-event-link", "visibility": "public"},
        ],
        validation=[{"kind": "other", "status": "claimed", "scope": secret, "visibility": "private"}],
        engagement=[{"metric": secret, "source": "sample", "observed_date": "2026-01-01",
                     "value": 2, "visibility": "private"}],
    )
    outputs = [
        build(profile, tmp_path / "site"),
        *[export(profile, format, tmp_path / format) for format in ("ris", "bibtex", "json", "csv")],
        *[export(profile, format, tmp_path / format, "--year", "2026")
          for format in ("annual-report", "elements", "faculty-success")],
    ]
    for output in outputs:
        paths = [output] if output.is_file() else [file for file in output.rglob("*") if file.is_file()]
        for path in paths:
            assert all(token not in read(path) for token in (secret, "DRAFT-DO-NOT-LEAK", "river-sensor-data", "draft-test", "withdrawn-test", "secret-event-link")), path
    private_report = export(profile, "annual-report", tmp_path / "private.md", "--year", "2026", "--include-private")
    assert "secret-event-link" in read(private_report)
    assert secret in read(private_report) and "DRAFT-DO-NOT-LEAK" not in read(private_report)
    assert "withdrawn-test" not in read(private_report)
    assert "Warning" in capsys.readouterr().err


def test_site_escapes_yaml_markdown_and_jsonld_and_removes_stale_pages(tmp_path, profile):
    out = tmp_path / "site"
    source = change_record(profile, title="</script><script>alert(1)</script>", summary="<iframe>bad</iframe>")
    source.with_name("index.md").write_text(
        "<script>window.evil = 1</script>\n\n[unsafe](javascript:alert%281%29)\n\n"
        "![remote tracker](https://example.org/track.png)\n",
        encoding="utf-8",
    )
    build(profile, out)
    page = out / "records" / "river-temperature-notebook" / "index.html"
    html = read(page)
    assert html.count("</script>") == 1
    assert "&lt;script&gt;" in html and "&lt;iframe&gt;" in html
    assert 'href="javascript:' not in html and '<img' not in html
    report = read(export(profile, "annual-report", tmp_path / "safe.md", "--year", "2026"))
    packet = export(profile, "elements", tmp_path / "safe-packet", "--year", "2026")
    for rendered in (report, read(packet / "manual-entry.md")):
        assert "&lt;script&gt;" in rendered and "<script>" not in rendered
        assert 'href="javascript:' not in rendered and "<img" not in rendered
    change_record(profile, visibility="private")
    build(profile, out)
    assert not page.exists()
    assert "alert(1)" not in read(out / "index.html")


def test_new_content_appears_without_template_changes_and_output_is_deterministic(tmp_path, profile):
    source = profile / "records" / "new-exposition"
    source.mkdir()
    (source / "record.yaml").write_text(
        'schema_version: "0.1"\nid: new-exposition\ntitle: Exposure notes\nsummary: A new work\n'
        'resource_type: living-exposition\nrecord_state: listed\nlifecycle: active\nvisibility: public\n'
        'activities: [teaching]\ncontributors:\n  - id: notes-team\n    name: A and B\n    roles: [Writing]\n'
        'tags: [field-methods]\n',
        encoding="utf-8",
    )
    (source / "index.md").write_text("Added a new narrative.", encoding="utf-8")
    out = build(profile, tmp_path / "site")
    files = {file.relative_to(out): file.read_bytes() for file in out.rglob("*") if file.is_file()}
    build(profile, out)
    assert files == {file.relative_to(out): file.read_bytes() for file in out.rglob("*") if file.is_file()}
    for path in ("index.html", "types/index.html", "tags/index.html", "years/index.html"):
        assert "Exposure notes" in read(out / path)
    for format in ("json", "csv", "ris", "bibtex", "annual-report"):
        opts = ("--year", "2026") if format == "annual-report" else ()
        path = export(profile, format, tmp_path / format, *opts)
        before = path.read_bytes()
        assert "Exposure notes" in read(path)
        export(profile, format, path, *opts)
        assert before == path.read_bytes()
    with (tmp_path / "csv").open(newline="", encoding="utf-8") as stream:
        entries = list(csv.DictReader(stream))
    row = next(item for item in entries if item["id"] == "example:new-exposition")
    assert json.loads(row["contributors"])[0]["name"] == "A and B"


def test_unsafe_base_path_and_existing_non_generated_output(profile, tmp_path, capsys):
    dest = tmp_path / "foreign"
    dest.mkdir()
    file = dest / "keep.txt"
    file.write_text("existing", encoding="utf-8")
    assert main(["build", "--profile", str(profile), "--out", str(dest)]) == 1
    assert "nonempty directory" in capsys.readouterr().err
    assert read(file) == "existing"
    assert main(["build", "--profile", str(profile), "--out", str(dest), "--base-path", "/../bad"]) == 1
    assert "root-relative path" in capsys.readouterr().err


def test_distinct_dissemination_and_jsonld_author_roles(tmp_path):
    export_path = export(EXAMPLE, "json", tmp_path / "works.json")
    records = json.loads(read(export_path))["records"]
    record = next(item for item in records if item["id"] == "river-temperature-notebook")
    preprint, journal = record["dissemination"]
    assert (preprint["date"], preprint["scope"], preprint["version_identifier"]) == (
        "2025-12-15", "work", "preprint-1",
    )
    assert (journal["date"], journal["scope"], journal["version_identifier"]) == (
        "2026-01-01", "version", "field-notes-2-1",
    )
    assert "publication_date" not in record
    site = build(EXAMPLE, tmp_path / "site")
    html = read(site / "records" / record["id"] / "index.html")
    jsonld = json.loads(re.search(r'type="application/ld\+json">(.*?)</script>', html).group(1))
    assert jsonld["datePublished"] == "2025-12-15"
    assert [person["name"] for person in jsonld["author"]] == [
        "Rivermere Field and Monitoring Group", "Amélie Rivera",
    ]
    assert jsonld["author"][0]["@type"] == "Organization"
    assert [person["name"] for person in jsonld["contributor"]] == ["Kai Okafor"]


def test_active_undated_and_unknown_authors_in_exports(tmp_path):
    ris = rispy.loads(read(export(PILOT, "ris", tmp_path / "pilot.ris")))
    bib = bibtexparser.loads(read(export(PILOT, "bibtex", tmp_path / "pilot.bib"))).entries
    assert {item["title"] for item in ris} == {"Ladybugs & Fireflies", "Origami Lab"}
    assert all("authors" not in item and "year" not in item for item in ris)
    assert all("author" not in item and "date" not in item and "year" not in item for item in bib)


def test_inclusive_windows_separate_new_work_development_and_other(tmp_path, profile):
    source = yaml.safe_load(read(record_yaml(profile)))
    source["milestones"].append({
        "id": "preprint-discovery", "kind": "discovery", "date": "2025-12-15",
        "description": "Fictional observation.", "visibility": "public",
    })
    change_record(profile, milestones=source["milestones"])
    preprint = read(export(profile, "annual-report", tmp_path / "preprint.md",
                           "--start-date", "2025-12-15", "--end-date", "2025-12-15"))
    assert "Newly made public: 1" in preprint and "Substantively developed: 0" in preprint
    assert preprint.count("example:river-temperature-notebook") == 1
    assert "Date precision does not resolve" in preprint
    report = read(export(profile, "annual-report", tmp_path / "annual.md", "--year", "2026"))
    assert "Newly made public: 0" in report and "Substantively developed: 2" in report
    assert "Other documented activity: 1" in report and "Unique works with dated activity: 3" in report
    assert "Journal-publication events: 1 (separate event count)" in report
    assert "Historical context · 2025-12-15" in report
    assert "In period · 2026-01-01" in report and "In period · 2026-12-31" in report
    assert report.count("example:river-temperature-notebook") == 1
    assert "research, teaching, outreach" in report
    assert "reproducibility** · Date unknown · unknown · claimed" in report
    assert "value 12" in report and "value 19" in report and "value 31" not in report


def test_journal_candidates_are_event_dated_and_loss_is_explicit(tmp_path):
    before = export(EXAMPLE, "elements", tmp_path / "early", "--year", "2025")
    assert read(before / "candidates.ris") == ""
    assert "Newly made public: 2" in read(before / "report.md")
    for adapter, filename in (("elements", "candidates.ris"), ("faculty-success", "candidates.bib")):
        out = export(EXAMPLE, adapter, tmp_path / adapter, "--year", "2026")
        manifest = json.loads(read(out / "manifest.json"))
        article = next(entry for entry in manifest["entries"] if entry["source_type"] == "paper")
        journal = article["journal_events"][0]
        assert journal["result"] == "candidate" and journal["verification_status"].startswith("unverified")
        assert "contributors.roles" in journal["unmapped_fields"]
        assert journal["candidate_id"] == "example:river-temperature-notebook:field-notes-journal"
        assert journal["date_precision"] == "day" and journal["date"] == "2026-01-01"
        assert journal["candidate_id"] in read(out / filename)
        parsed = (rispy.loads(read(out / filename)) if adapter == "elements"
                  else bibtexparser.loads(read(out / filename)).entries)
        assert len(parsed) == 1
        report = read(out / "manual-entry.md")
        assert "## Previously available works" in report and "## Archival or administrative activity only" in report
        assert journal["authorship"] == "specified"
        assert "Research" in read(out / "report.md")


def test_ladybugs_manual_packet_preserves_math_and_unknowns(tmp_path):
    for target, extension in (("elements", "ris"), ("faculty-success", "bib")):
        out = export(PILOT, target, tmp_path / target, "--year", "2026")
        manual = read(out / "manual-entry.md")
        for expected in (
            "thomas-sinclair:ladybugs", "interactive-resource", "rank-one square", "Night mode restricts", "clique",
            "Conceptualization, Software", "Activities: research, teaching, outreach", "2026-11-17 (day precision)",
            "pinned game source", "peer review", "Date unknown", "unknown or unconfirmed", "manual workflow",
        ):
            assert expected in manual
        assert "## Archival or administrative activity only" in manual
        assert "## Date or classification review" in manual
        assert "Origami Lab" in manual
        assert read(out / f"candidates.{extension}") == ""
        assert "Newly made public: 0" in read(out / "report.md")
        assert "Substantively developed: 0" in read(out / "report.md")
        assert "Other documented activity: 1" in read(out / "report.md")
        files = {path.name: path.read_bytes() for path in out.iterdir()}
        export(PILOT, target, out, "--year", "2026")
        assert files == {path.name: path.read_bytes() for path in out.iterdir()}


def test_candidate_reviews_ambiguous_timing_and_unknown_author_names(tmp_path, profile):
    data = yaml.safe_load(read(record_yaml(profile)))
    events = data["dissemination"]
    events[1]["date"] = "2026"
    change_record(profile, dissemination=events)
    out = export(profile, "elements", tmp_path / "narrow", "--start-date", "2026-01-01", "--end-date", "2026-08-01")
    assert read(out / "candidates.ris") == ""
    assert "more precise date" in read(out / "manifest.json")
    assert "more precise date" in read(out / "manual-entry.md")
    # Another possibly in-window journal event prevents a duplicate candidate.
    events.append({"id": "other-journal", "kind": "journal-publication", "scope": "version", "visibility": "public"})
    change_record(profile, dissemination=events)
    out = export(profile, "faculty-success", tmp_path / "multiple", "--year", "2026")
    assert read(out / "candidates.bib") == ""
    assert "Multiple journal events may qualify" in read(out / "manifest.json")
    events.pop()
    events[1]["bibliographic_authors"] = ["kai-okafor"]
    change_record(profile, dissemination=events)
    out = export(profile, "faculty-success", tmp_path / "names", "--year", "2026")
    assert read(out / "candidates.bib") == ""
    assert "structured personal names" in read(out / "manual-entry.md")

    events[1].pop("bibliographic_authors")
    data = yaml.safe_load(read(record_yaml(profile)))
    data.pop("bibliographic_authors")
    data["dissemination"] = events
    record_yaml(profile).write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    out = export(profile, "elements", tmp_path / "missing", "--year", "2026")
    assert read(out / "candidates.ris") == ""
    assert "Bibliographic authors are unspecified" in read(out / "manifest.json")


def test_invalid_event_references_and_unproven_first_public(profile):
    data = yaml.safe_load(read(record_yaml(profile)))
    events = data["dissemination"]
    events[1]["bibliographic_authors"] = ["absent"]
    change_record(profile, dissemination=events)
    with pytest.raises(InputError, match=r"dissemination\[1\].bibliographic_authors\[0\]"):
        load_profile(profile)
    events[1].pop("bibliographic_authors")
    events[0].pop("reference")
    change_record(profile, dissemination=events)
    with pytest.raises(InputError, match=r"dissemination\[0\]"):
        load_profile(profile)
    events[0]["reference"] = "Fictional release log"
    milestones = data["milestones"]
    milestones[0]["dissemination_id"] = "absent"
    change_record(profile, dissemination=events, milestones=milestones)
    with pytest.raises(InputError, match=r"milestones\[0\].dissemination_id"):
        load_profile(profile)


def test_historical_prior_reporting_and_record_keeping_do_not_inflate_counts(tmp_path, profile):
    source = yaml.safe_load(read(record_yaml(profile, "river-sensor-data")))
    prior = {
        "id": "submitted-prior", "kind": "administrative", "date": "2025-12-30",
        "reporting_reference": "Fictional 2025 activity report", "visibility": "public",
        "description": "Fictional record of earlier reporting.",
    }
    change_record(profile, "river-sensor-data", milestones=[prior, *source["milestones"]])
    change_record(profile, "trail-notes-archive", milestones=[
        {"id": "admin", "kind": "administrative", "date": "2026-04-06",
         "description": "Updated fictional metadata", "visibility": "public"},
        {"id": "manual-review", "kind": "other", "date": "2026-04-06",
         "description": "Fictional event needs classification.", "visibility": "public"},
    ])
    out = export(profile, "elements", tmp_path / "manual", "--year", "2026")
    manual = read(out / "manual-entry.md")
    report = read(out / "report.md")
    assert "## Prior institutional reporting documented" in manual
    assert "Fictional 2025 activity report" in manual
    assert "needs classification" in manual
    assert "Substantively developed: 2" in report and "Other documented activity: 1" in report


def test_dated_release_without_first_public_evidence_needs_review(tmp_path, profile):
    data = yaml.safe_load(read(record_yaml(profile)))
    events = data["dissemination"]
    events[0] = {**events[0], "date": "2026-02-15"}
    events[0].pop("first_public")
    events[0].pop("reference")
    change_record(profile, dissemination=events, milestones=[])
    report = read(export(profile, "annual-report", tmp_path / "partial.md",
                         "--start-date", "2026-02-15", "--end-date", "2026-02-15"))
    assert "Newly made public: 0" in report and "Other documented activity: 1" in report
    assert "First public dissemination is unconfirmed" in report


def test_later_first_public_claim_and_duplicate_event_ids_are_rejected(profile):
    events = yaml.safe_load(read(record_yaml(profile)))["dissemination"]
    early_release = {
        "id": "earlier-release", "kind": "public-release", "scope": "work",
        "visibility": "public", "date": "2025-10-10",
    }
    change_record(profile, dissemination=events + [early_release])
    with pytest.raises(InputError, match="precedes the asserted first-public event"):
        load_profile(profile)
    change_record(profile, dissemination=events + [deepcopy(events[0])])
    with pytest.raises(InputError, match=r"dissemination\[2\].id: duplicate ID"):
        load_profile(profile)
