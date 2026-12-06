# The Scholium Project — founding implementation (v0.1)

## Mission
Open infrastructure for documenting, communicating and recognizing scholarly contributions in all their forms. Scholarship determines the form of its record, not the reverse. Thomas Sinclair’s public mathematical workshop is the first real deployment and test corpus; his Purdue CV website remains unchanged.

## Codex task
Implement an end-to-end, minimal, usable vertical slice in `tsincla-purdue/scholium-records`. Open a PR against the default branch (if the repository is empty, establish a minimal initial commit first). Do not deploy, register DOIs, submit records to Purdue, or change another repository without approval. Keep core code independent of the pilot profile. Prefer a monorepo initially, with independently usable Python package and static website generator; split later only when justified. No database, account service, telemetry, paid API or frontend framework required for v0.1. Use Python 3.11+, standard packaging, PyYAML safe_load, JSON Schema and Jinja2 with autoescaping. Static HTML/CSS, accessible and responsive; no JavaScript required for navigation. License proposal: MIT for project code, subject to maintainer approval; do not apply it to external artifacts or profile records automatically.

## Layout
```
README.md
AGENTS.md
pyproject.toml
src/scholium/           # schema loading, validation, exports, CLI, rendering
schemas/v0.1/record.schema.json
schemas/v0.1/profile.schema.json
docs/{design,metadata,reporting,quickstart}.md
profiles/thomas-sinclair/profile.yaml
profiles/thomas-sinclair/records/ladybugs/{record.yaml,index.md}
profiles/thomas-sinclair/records/... # additional verified or clearly draft records
profiles/example/      # fictional portable example, no Purdue assumptions
src/scholium/templates/
tests/
.github/workflows/ci.yml
```
Generated outputs go in ignored `build/`; package schemas and templates as resources. Document Windows PowerShell and POSIX setup, editable installation and one-command rebuild. No absolute paths. Allow profile to live outside the repository.

## Canonical model
One directory per contribution, stable local ID (namespaced by profile), schema version, title, resource type, optional subtype, lifecycle status, contributors (name, optional ORCID, affiliation, explicit roles), short summary, significance narrative, optional inception/publication dates, links and identifiers (typed DOI/URL etc.), related contributions, dated milestones, validation assertions, and engagement observations. Store rich narrative in Markdown rather than duplicate it in YAML. Distinguish resource type from activity classification (research, teaching, service, outreach; multiple possible); record type vocabulary may include paper, software, interactive resource, formalization, living exposition, experiment, dataset, infrastructure, collective inquiry, essay, mentorship, other. Map to DataCite resourceTypeGeneral only on export, not as a constraint on intellectual activity. Use CRediT roles where applicable, allow explicit other roles. Dates are ISO YYYY-MM-DD or documented year-only precision; do not invent dates. No mandatory DOI, metrics, or peer review. Identifiers have scope (work or version). Related links may be external or stable local IDs. Milestone IDs stable within a work, dates and descriptions required, optional evidence URLs/version identifiers and contribution roles. Distinguish a work from its versions and from its annual activity events. No counting releases as new works by default.

Validation assertions: kind (peer review, formal verification, reproducibility, expert assessment, other), status (claimed, verified, pending, not applicable, unknown), scope, evidence URL/reference, optional date, assessor. Do not imply independent verification or peer review from a repository or a Lean build. Engagement: metric type, source, observed date, value and optional evidence URL; no composite score, no inferred impact, no mandatory metrics. Unknown is not zero. Separate private evidence from publishable metadata: explicit visibility controls for records and nested evidence; fail closed for drafts/private data in public builds, exports public by default; opt-in local private reporting with warning, no CI publishing of private content. Do not store private student information in pilot repo.

## Pilot
Ladybugs is the first genuine record. Title: Ladybugs & Fireflies / Garden Swarms (choose canonical title after inspecting source). Existing public game: https://www.math.purdue.edu/~tsincla/ladybugs/ ; repository: https://github.com/tsincla-purdue/ladybugs . It makes graph-indexed rank-one binary matrix decomposition into a playable swarm minimization problem: day permits arbitrary subsets, night permits cliques. Distinguish mathematical design, software, and explanatory affordance; no claims of externally measured impact or peer review. Source recovered from November 17 2026 garden collection; that date is a source milestone, not necessarily a first publication date. Mark any unverified fields unknown or draft. Include links rather than copying external software. Add representative records for origami-lab (experimental system), pentagon operator system (paper), TJSM perspective (explanatory/formal artifact), quantum expanders (living exposition), Polymath Club (collective inquiry) where verifiable; otherwise clearly marked draft placeholders excluded from reports. Include fictional examples covering non-mathematical research and multiple contributors. Never assert a planned event occurred. Do not scrape Google Scholar or fabricate citations/DOIs.

## Public site
Profile-driven home page foregrounding things to explore, ongoing investigations and contributions; separate conventional publications view; link back to university CV. Generate individual stable record pages with narrative, links, contributors, optional validation, milestone timeline, citation and related records. Add browsable type/tag/year indexes, accessible semantic markup, keyboard navigation, mobile layout, reduced motion, no remote trackers, escaped YAML strings and sanitized Markdown (no arbitrary script injection), configurable base path for project GitHub Pages. Clean, warm, understated workshop aesthetic, not marketing dashboard. Make profile configuration and content independently editable. Generate JSON-LD with truthful schema.org CreativeWork/SoftwareSourceCode/ScholarlyArticle mappings. Public index only includes visible published records. No arbitrary engagement ranking.

## CLI contract
```
scholium validate --profile profiles/thomas-sinclair
scholium build --profile profiles/thomas-sinclair --out build/site
scholium export --profile profiles/thomas-sinclair --format ris --out build/works.ris
scholium export --profile profiles/thomas-sinclair --format bibtex --out build/works.bib
scholium export --profile profiles/thomas-sinclair --format annual-report --year 2026 --out build/report.md
scholium export --profile profiles/thomas-sinclair --format elements --year 2026 --out build/elements
scholium export --profile profiles/thomas-sinclair --format faculty-success --year 2026 --out build/faculty-success
```
Validate unique IDs, cross references, field constraints, visibility, dates and path safety; useful errors with filenames and paths; nonzero exit on errors; deterministic UTF-8 output and stable sorting. No network required for validation/build/export. Document schema version migration policy and examples. Preserve unknown values without fabricating required dates or identifiers; skip unsupported records with explicit diagnostics rather than silently misclassify.

## Reporting and interoperability
Canonical YAML is lossless; exports are projections. Implement RIS and BibTeX with escaping, Unicode, multiple creators, correct type/date/URL/DOI mapping and stable citation keys; generic JSON and CSV with documented columns; annual Markdown report (human-readable, grouped by activity type with contribution descriptions, evidence and reporting-year milestones). Distinguish first published in period from updated in period; list each work once and enumerate milestones; exclude unknown-date records from year-specific totals, list separately for review. Include explicit reporting window and validation statuses. Never count all commits or citations as scholarly events. Support configurable reporting year/date range and profile-local classification mapping.

Elements and Watermark Faculty Success adapters must produce import candidates plus a companion human-readable report and machine-readable mapping/loss manifest (source IDs, target types, mapped fields, unmapped fields, warnings, reason for exclusions, verification status). Verify current official documentation for RIS/BibTeX support and type mapping, cite dated documentation in docs/reporting.md; institution-specific fields and import privileges vary. Do not claim a successful Purdue import until the maintainer performs a sandbox/manual test. Default to conservative generic mapping with clear unsupported types. No automatic upload or API write. If records lacking publication dates cannot be imported, flag them for manual entry rather than invent dates. Separate import candidates for new works from annual milestone narrative to avoid duplicates. Provide stable IDs for deduplication. Include DataCite crosswalk design and optional metadata export only when required fields are available; no DOI registration. Document future ORCID, Zenodo, CSL-JSON, DOCX/PDF adapters; defer live API integrations.

## Testing and acceptance
- Fresh clone on Windows or Linux can install and run the CLI with documented commands; CI runs tests and builds both profiles on Windows and Linux.
- Schema rejects duplicates, invalid dates, broken references and malformed types; handles unknown dates and multiple roles; safe YAML parsing; draft/private nested evidence never leaks into public HTML, JSON, RIS, BibTeX or reports; path traversal and script injection tests.
- Real Ladybugs record renders into a navigable public site, and its source metadata generates an annual report and reporting bundles without inventing credentials, review, dates or metrics.
- Add a new contribution with just YAML and Markdown; it automatically appears in appropriate indexes and exports without editing templates.
- Tests cover deterministic output, Unicode/math titles, escaping, multiple authors, year boundaries, one work with many milestones, unsupported resource types and loss manifests; parse RIS/BibTeX with an independent parser in test dependencies where feasible.
- Build works at a GitHub Pages subpath. Document manual deployment steps; CI builds artifacts only unless owner opts in to deployment. No existing Purdue pages modified.
- README explains philosophy, quickstart, exact limitations and links to examples. AGENTS.md instructs future agents to preserve source provenance, avoid invented claims, and maintain human-editable records. PR includes design decisions, test commands/results, screenshots if practical, sample exports, and outstanding verification items. Do not claim completed acceptance checks that were not executed.

## Not v0.1
No universal impact score, journal replacement, automated peer review, full CMS, crawling scholar profiles, institutional login, automatic import, or distributed synchronization. Focus on a useful site plus honest, portable reporting. The project itself should eventually become a documented Scholium contribution, with actual milestones and provenance rather than circular assertions of impact.
