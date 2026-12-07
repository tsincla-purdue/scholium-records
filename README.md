# Scholium Records

Scholium describes scholarly contributions in editable YAML and Markdown.
A record can describe a paper, a playable mathematical puzzle, a dataset,
an experimental system, or another kind of work. It can name each person's
role and preserve evidence of work over time. Scholium generates a public
workshop site and portable reporting exports from those same files.

The Python package, schemas, and templates work with any conforming profile.
[Thomas Sinclair's workshop](profiles/thomas-sinclair/) is the first pilot.
It includes the playable **Ladybugs & Fireflies** record and links to the
existing Purdue site. The [Rivermere example](profiles/example/) is fictional
and illustrates a cross-linked dataset and paper with multiple contributors.

## Quickstart

Use Python 3.11 or newer. Create and activate a virtual environment as described
in the [quickstart](docs/quickstart.md), then run these commands from the checkout.

```sh
python -m pip install -e ".[test]"
python -m pytest
scholium validate --profile profiles/thomas-sinclair
scholium build --profile profiles/thomas-sinclair --out build/site
scholium export --profile profiles/thomas-sinclair --format annual-report --year 2026 --out build/report.md
```

The one-command rebuild writes static HTML and CSS into `build/site`.
Validation, builds, and exports run offline after installation. A profile can
live outside the checkout. To add a work, add a directory with `record.yaml`
and `index.md` under that profile's `records/`.

## Documentation

- [Setup and manual deployment](docs/quickstart.md)
- [Data model, examples, and visibility](docs/metadata.md)
- [Reporting, mappings, and limitations](docs/reporting.md)
- [Architecture and scope](docs/design.md)

Version 0.1 generates import **candidates** for institutional review. The
Ladybugs source recovery is a dated milestone and its first publication date
is unknown, so it appears in the 2026 report and is excluded from new-work
imports. Institutional sandbox imports remain unverified. There are no live
service integrations, DOI registration, or automatic deployments.

An MIT license for project code awaits maintainer approval. External software,
artifacts and profile records retain their own rights and terms.
