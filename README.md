# Scholium Records

Scholium describes scholarly contributions in editable YAML and Markdown.
A record can describe a paper, a playable mathematical puzzle, a dataset,
an experimental system, or another kind of work. Record readiness, the work's
lifecycle, visibility, and dissemination are separate. Scholium generates a
public workshop site and administrative reports from the same source files.

The Python package, schemas, and default templates work with any conforming
profile. [Thomas Sinclair's pilot](profiles/thomas-sinclair/) includes
**Ladybugs & Fireflies**, Origami Lab, and a link to the existing Purdue
site. The [fictional Rivermere profile](profiles/example/) illustrates
preprint and journal versions, multiple authors and contributors, and non-paper
research. A listing or evidence assertion records a claim within the profile.
Independent scholarly validation requires its own evidence.

## Quickstart

Use Python 3.11 or newer. Create and activate a virtual environment as
described in the [quickstart](docs/quickstart.md), then run these commands
from the checkout.

~~~sh
python -m pip install -e ".[test]"
python -m pytest
scholium validate --profile profiles/thomas-sinclair
scholium build --profile profiles/thomas-sinclair --out build/site
scholium export --profile profiles/thomas-sinclair --format annual-report --year 2026 --out build/report.md
scholium export --profile profiles/thomas-sinclair --format elements --year 2026 --out build/elements
~~~

The Elements bundle includes a human-readable **manual-entry.md**, a
mapping and loss manifest, and a generic candidate file. Ladybugs appears in
the manual-entry packet as research with an archival source snapshot and an
unknown first-release date. Its activity is excluded from new-work and
substantive-development counts. Institutional mappings and imports remain
unverified.

After installation, validation, builds, and exports run offline. Add one work
by creating a directory under a profile's **records/** with **record.yaml**
and **index.md**. Profiles can live outside the checkout. Public output
visibility controls generated data, while repository and filesystem access
control who can read the source.

## Documentation

- [Setup, copyable example, and manual deployment](docs/quickstart.md)
- [Data model, visibility, and migration from the original PR](docs/metadata.md)
- [Annual reporting, institutional bundles, and limits](docs/reporting.md)
- [Architecture and presentation boundary](docs/design.md)

MIT is proposed for the reusable engine, schemas, and generic templates,
pending maintainer approval. Scholarly narratives, personal profile material,
and linked artifacts retain their own rights and terms.
