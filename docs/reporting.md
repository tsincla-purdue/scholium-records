# Reporting and interoperability

Run the examples from the project root, with `scholium` on your path.

```sh
scholium export --profile profiles/thomas-sinclair --format ris --out build/works.ris
scholium export --profile profiles/thomas-sinclair --format bibtex --out build/works.bib
scholium export --profile profiles/thomas-sinclair --format json --out build/works.json
scholium export --profile profiles/thomas-sinclair --format csv --out build/works.csv
scholium export --profile profiles/thomas-sinclair --format annual-report --year 2026 --out build/report.md
scholium export --profile profiles/thomas-sinclair --format elements --year 2026 --out build/elements
scholium export --profile profiles/thomas-sinclair --format faculty-success --year 2026 --out build/faculty-success
```

## Portable projections

YAML and Markdown are canonical. JSON carries the filtered profile, complete
public record fields, stable namespaced ID, and source Markdown narrative.
CSV gives one row per visible record with columns `id`, `title`,
`resource_type`, `subtype`, `status`, `activities`, `contributors`,
`summary`, `inception_date`, `publication_date`, `doi`, `url`, and
`tags`. Activities and tags are semicolon-joined. Contributors are a JSON
array in a CSV cell. Missing scalar fields are blank. An apostrophe is added
to formula-like text for spreadsheet use. Use JSON to recover the original
value and read validation, related works, and events.

RIS and BibTeX use the namespaced ID as an ID or citation key. Both carry
multiple creators, title, supported dates, a preferred work URL, the first
work DOI, and available bibliographic context. RIS includes the year and,
when known, full date as `DA`. BibTeX includes the year and an optional
`date` field, which classic importers may ignore. Titles and names retain
UTF-8. RIS flattens line breaks. BibTeX escapes TeX punctuation and preserves
title case. Roles and affiliations remain in canonical metadata and JSON.
Version identifiers stay attached to versions or events.

RIS uses `JOUR` for a journal article with known container, `DATA` for
datasets, `COMP` for software, and `ELEC` for interactive resources and
living expositions. Other contributions use the general `GEN` record.
BibTeX uses `article` with a known journal and `misc` for other works.

## Annual reporting

Use `--year YYYY` or `--start-date YYYY-MM-DD --end-date YYYY-MM-DD`.
Endpoints are inclusive. A year-only publication date counts as first
publication when its entire year fits in the window. A partially overlapping
year goes to manual review unless a dated milestone independently qualifies
the work as updated in the period. Unknown publication dates remain unknown.
Works with no qualifying date are excluded from the totals. A work with a
qualifying milestone and unknown publication may appear as an update, as
Ladybugs does in 2026.

The report counts each work once. It lists in-period milestones and the
available validation statements with their statuses and evidence. Works with
multiple classifications are grouped under the first applicable activity in
the order research, teaching, service, outreach, and all classifications are
shown. The report uses the record's title and summary. The full significance
narrative remains in the public site and JSON. To deliberately read private
published works and private evidence in a local annual report, add
`--include-private`. Keep the resulting file out of published artifacts.

## Institutional candidates

The Elements bundle writes `candidates.ris`, and the Faculty Success bundle
writes `candidates.bib`. Each also includes `report.md` and `manifest.json`.
Only a known journal article first published within the window is eligible.
Use the Rivermere fictional data to see a populated example. The pilot's
unverified or undated works have no eligible candidates. Unknown dates call
for manual review. Unsupported types retain their metadata and milestone
narrative in the report.

The manifest records source ID and type, target type, mapped and unmapped
fields, warnings, exclusion reasons, and verification status. The stable
source ID can be used to build a deduplication ledger even if an institutional
parser drops the RIS ID or BibTeX key. Keep separate records of any imports
already made. Review each candidate's venue, names, publication date, DOI,
and target type against the original source in an institution-approved
sandbox. No institutional accounts, uploads or automatic writes are used.

Vendor format and permissions verification was attempted on December 7,
2026. The cloud environment denied HTTP access to the
[Symplectic support portal](https://support.symplectic.co.uk/) and
[Watermark Faculty Success support](https://support.watermarkinsights.com/hc/en-us/search?query=BibTeX).
These are pointers for verification. Current official support, the exact
target field mapping, and any Purdue import procedure remain unverified.
The adapters emit generic candidate files and mark that limitation in each
manifest. Local tests parse both formats with independent parsers.

## Crosswalk and future adapters

For a DataCite crosswalk, map title to `titles`, contributors with author
roles to `creators`, other contributor roles to `contributors`, work
identifiers to `identifiers` or `alternateIdentifiers`, and typed related
identifiers to `relatedIdentifiers` when evidence supports the relation.
Use the verified publisher and publication year where required. Project
software to `Software`, data to `Dataset`, papers to `Text`, and
interactive resources to `InteractiveResource` when their documented
form fits. Defer ambiguous mappings for review. Version identifiers and
milestones must remain distinguishable from the work. v0.1 documents the
crosswalk and does not emit DataCite metadata or register a DOI.

Future offline projections could prepare ORCID and Zenodo metadata, CSL-JSON,
and printable DOCX or PDF reports. Institution-specific mappings require
verified documentation, consent, and a local test before considering live
integrations.
