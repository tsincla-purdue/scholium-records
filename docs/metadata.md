# Record metadata

Each profile has a `profile.yaml` and a `records/<id>/` directory for each
work. Put YAML in `record.yaml` and the significance narrative in `index.md`.
The versioned [schemas](../schemas/v0.1/) document field names and allowed
values. IDs are lowercase ASCII slugs. A work ID is namespaced as
`profile-id:record-id` and should stay stable when the work is revised.
Milestone IDs stay stable within the work. Local relationships use the record
slug in the same profile. External relationships use HTTP or HTTPS URLs.

- Use `schema_version: "0.1"`. The loader validates YAML types with JSON
  Schema, then checks references, date ordering, milestone IDs, and local
  file names. YAML is loaded with a restricted PyYAML SafeLoader. Aliases and
  duplicate keys are rejected. Narratives use CommonMark with raw HTML and
  images disabled. Link to external images or artifacts.
- Each record has a resource type and one or more activity classifications.
  An `activity_labels` list can use profile-specific labels that map to
  research, teaching, service, or outreach in `profile.yaml`. Add an optional
  subtype for precision. An ongoing public investigation uses
  `status: published` and `ongoing: true`.
- Contributors each have an explicit list of roles. Use CRediT labels where
  appropriate, such as `Conceptualization`, `Software`, or `Data curation`.
  For other contributions use a clear role in plain language. An ORCID is an
  optional bare, checksum-valid ID. Public output carries the contributor
  fields, so publish only names and affiliations approved for disclosure.
- Use an ISO date such as `2026-11-17`. Inception and publication can also
  use year-only precision as a quoted string, such as `"2026"`. Omit dates
  that remain unknown. Dated milestones and engagement observations require
  a full date. A planned milestone must be kept outside the completed
  milestone list until it occurs.
- A work-level URL or DOI identifies the work. A version identifier is
  marked with scope `version`. Use a milestone to describe a change with a
  date, description, and optional evidence or version identifier.
- Validation assertions describe the scope of an assessment and its status.
  Include a reference or evidence URL when claiming `verified`. A local
  certificate can establish a scoped check. Independent review requires its
  own evidence. Engagement observations describe individual measurements
  with their source and date. Omit metrics that have not been observed.
- The optional `container_title`, `publisher`, `volume`, `issue` and
  `pages` fields provide bibliographic context. A reviewed journal article
  mapping uses resource type `paper`, subtype `journal-article`, and a
  known `container_title`; use evidence to establish the subtype.

## Visibility

Every record and every evidence item has explicit `public` or `private`
visibility. Evidence items include links, identifiers, relationships,
milestones, validation assertions, and engagement observations. An unknown
or missing visibility value fails validation. Profile links follow the same
rule. Public formats select only published public records and strip private
evidence and links to excluded local records before rendering. Draft and
withdrawn records are excluded from annual reports, including private ones.

Top-level fields and Markdown in a public published record are public.
Keep private prose out of a public narrative and use separately marked
evidence or a fully private record. Source control access is independent of
generated output visibility. Store sensitive records in a protected profile
outside a public checkout.

## Versioning

Versioned JSON Schemas ship with the package. Make additive changes only
when old records retain their meaning. For a breaking change, create a new
version, document changed fields and defaults, and provide an explicit
migration that preserves IDs and provenance. This release reads 0.1;
unsupported versions must be migrated before validation.
