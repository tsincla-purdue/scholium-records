from copy import deepcopy
import csv
import json
from pathlib import Path
import re
import shutil

import bibtexparser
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


def change_record(profile, **changes):
    source = profile / "records" / "river-temperature-notebook" / "record.yaml"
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
    assert "2026-11-17" in record and "first public release date is unknown" in record
    assert "purdue.edu/~tsincla/ladybugs/" in record
    jsonld = json.loads(re.search(r'type="application/ld\+json">(.*?)</script>', record).group(1))
    assert jsonld["@type"] == "CreativeWork" and "datePublished" not in jsonld
    assert jsonld["identifier"] == "thomas-sinclair:ladybugs"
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
    change_record(profile, title="Amélie & ζ {vectors} #1\nER  - injected", identifiers=[
        {"type": "doi", "value": "10.9999/example", "scope": "work", "visibility": "public"},
        {"type": "doi", "value": "10.9999/version", "scope": "version", "visibility": "public"},
        {"type": "url", "value": "https://example.org/a?x=y&z=q%23", "scope": "work", "visibility": "public"},
    ])
    ris = rispy.loads(read(export(profile, "ris", tmp_path / "sample.ris")))
    bib = bibtexparser.loads(read(export(profile, "bibtex", tmp_path / "sample.bib"))).entries
    assert len(ris) == len(bib) == 2
    journal = next(item for item in ris if item["type_of_reference"] == "JOUR")
    article = next(item for item in bib if item["ENTRYTYPE"] == "article")
    assert journal["authors"] == ["Amélie Rivera", "Kai Okafor"]
    assert "Amélie Rivera" in article["author"] and "Kai Okafor" in article["author"]
    assert "Amélie & ζ {vectors}" in journal["title"]
    assert r"Amélie \& ζ \{vectors\} \#1" in article["title"]
    assert journal["doi"] == article["doi"] == "10.9999/example"
    assert journal["urls"] == [article["url"]] and article["url"] == "https://example.org/a?x=y&z=q%23"
    assert article["ID"] == "example:river-temperature-notebook"
    assert journal["year"] == article["year"] == "2026"


@pytest.mark.parametrize(("changes", "message"), [
    ({"id": "river-sensor-data"}, "record directory name"),
    ({"id": "../outside"}, "$.id"),
    ({"publication_date": "2026-02-30"}, "$.publication_date"),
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
    data.update(title=secret, visibility="private", publication_date="2026")
    data_source.write_text(yaml.safe_dump(data), encoding="utf-8")

    draft_dir = profile / "records" / "draft-test"
    draft_dir.mkdir()
    draft_data = deepcopy(data)
    draft_data.update(id="draft-test", title="DRAFT-DO-NOT-LEAK", status="draft", visibility="public")
    (draft_dir / "record.yaml").write_text(yaml.safe_dump(draft_data), encoding="utf-8")
    (draft_dir / "index.md").write_text("Draft test only.", encoding="utf-8")

    change_record(
        profile,
        links=[{"label": secret, "url": "https://example.org/private", "visibility": "private"}],
        identifiers=[{"type": "other", "value": secret, "scope": "work", "visibility": "private"}],
        related=[
            {"id": "river-sensor-data", "relation": "uses", "visibility": "public"},
            {"id": "draft-test", "relation": "draft", "visibility": "public"},
            {"url": "https://example.org/private", "relation": secret, "visibility": "private"},
        ],
        milestones=[{"id": "secret-event", "date": "2026-02-01", "description": secret, "visibility": "private"}],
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
            assert all(token not in read(path) for token in (secret, "DRAFT-DO-NOT-LEAK", "river-sensor-data", "draft-test")), path
    private_report = export(profile, "annual-report", tmp_path / "private.md", "--year", "2026", "--include-private")
    assert secret in read(private_report) and "DRAFT-DO-NOT-LEAK" not in read(private_report)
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
    change_record(profile, visibility="private")
    build(profile, out)
    assert not page.exists()
    assert "alert(1)" not in read(out / "index.html")


def test_reporting_boundaries_and_accounting(tmp_path):
    report = read(export(EXAMPLE, "annual-report", tmp_path / "report.md", "--year", "2026"))
    assert "First published in period: 1" in report and "Updated in period: 0" in report
    assert report.count("- 2026-06-20:") == report.count("- 2026-12-31:") == 1
    assert report.count("example:river-temperature-notebook") == 1
    assert "research, teaching, outreach" in report
    assert "reproducibility (claimed)" in report
    narrower = read(export(EXAMPLE, "annual-report", tmp_path / "short.md",
                           "--start-date", "2026-06-20", "--end-date", "2026-06-20"))
    assert "First published in period: 0" in narrower and "Updated in period: 1" in narrower
    assert "2026-12-31" not in narrower


def test_ambiguous_year_and_institutional_loss_manifest(tmp_path, profile):
    change_record(profile, publication_date="2026")
    out = export(profile, "elements", tmp_path / "narrow", "--start-date", "2026-04-01", "--end-date", "2026-05-01")
    manifest = json.loads(read(out / "manifest.json"))
    assert "year-only date" in read(out / "report.md")
    assert read(out / "candidates.ris") == ""
    assert any("overlaps" in reason for entry in manifest["entries"] for reason in entry["exclusion_reasons"])
    for adapter, filename in (("elements", "candidates.ris"), ("faculty-success", "candidates.bib")):
        out = export(profile, adapter, tmp_path / adapter, "--year", "2026")
        manifest = json.loads(read(out / "manifest.json"))
        journal = next(entry for entry in manifest["entries"] if entry["source_type"] == "paper")
        unsupported = next(entry for entry in manifest["entries"] if entry["source_type"] == "dataset")
        assert journal["result"] == "candidate" and journal["verification_status"].startswith("unverified")
        assert "contributors.roles" in journal["unmapped_fields"]
        assert unsupported["result"] == "excluded" and unsupported["target_type"] is None
        assert "No conservative institutional type mapping" in " ".join(unsupported["exclusion_reasons"])
        assert "example:river-temperature-notebook" in read(out / filename)
    pilot = export(PILOT, "elements", tmp_path / "pilot", "--year", "2026")
    assert read(pilot / "candidates.ris") == ""
    assert "Publication date unknown; review for manual entry" in read(pilot / "manifest.json")
    assert "Updated in period: 1" in read(pilot / "report.md")


def test_new_content_appears_without_template_changes_and_output_is_deterministic(tmp_path, profile):
    source = profile / "records" / "new-exposition"
    source.mkdir()
    (source / "record.yaml").write_text(
        'schema_version: "0.1"\nid: new-exposition\ntitle: Exposure notes\nsummary: A new work\n'
        'resource_type: living-exposition\nstatus: published\nvisibility: public\n'
        'activities: [teaching]\ncontributors:\n  - name: A and B\n    roles: [Writing]\n'
        'publication_date: "2026"\ntags: [field-methods]\n',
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
