# Record metadata

Each profile has **profile.yaml**, a **records/** directory, and one
**records/<id>/** directory per work. Put YAML in **record.yaml** and the
significance narrative in **index.md**. The [versioned schemas](../schemas/v0.1/)
are packaged with the CLI. Record IDs are lowercase ASCII slugs and global
record references use **profile-id:record-id**. Related local works use a
record slug from the same profile.

## Work and dissemination

- **record_state** is **draft**, **listed**, or **withdrawn**. It describes
  editorial inclusion. **lifecycle** is **active**, **completed**,
  **dormant**, **archived**, or **unknown** and describes the work. **visibility**
  controls disclosure. A listed active inquiry can have no dated release.
- Resource type and optional subtype describe the work's form. Supply one
  or more activities or **activity_labels** mapped by the profile to
  research, teaching, service, or outreach.
- Add a **dissemination** event for a public release, preprint, journal
  publication, archived version, or other documented distribution. Give it a
  stable record-local ID, kind, **work** or **version** scope, and visibility.
  Optional event fields include version identifier, container title, volume,
  issue, pages, publisher, DOI, URL, and an evidence URL or reference.
  A preprint and a journal version can have independent metadata.
- Use **first_public: true** at most once for a work-level public release,
  preprint, or journal event with an evidence URL or reference establishing
  first dissemination. An absent flag leaves first-public status unspecified.
  **first_public: false** can identify a known subsequent dissemination.
  An undated assertion stays undated. Earlier observed work-level releases
  contradict a later first-public assertion when the known dates establish
  that order. Version and archive events do not establish first availability.
- Full dates are ISO **YYYY-MM-DD**. Inception, dissemination and milestones
  can use a quoted year such as **"2026"**. Omit unknown optional dates.
  Milestones have a date and a description. When dates are comparable, a
  dissemination event or milestone cannot precede inception.

## Attribution and evidence

Each contributor needs a stable record-local **id**, display **name**, and
explicit **roles**. Use CRediT where applicable or a plain-language role.
Optional bare ORCIDs must pass their checksum. **bibliographic_authors**
is an ordered list of contributor IDs. Omission leaves authorship
unspecified and an empty list explicitly specifies no bibliographic authors.
An event-level list replaces the work-level list for that event, including
an explicit empty list. Give personal authors structured **personal_name**
with **given**, **family**, and optional **particle** and **suffix** for
machine citations. Identify a literal organization with **kind: organization**.
Display names remain authoritative for human-facing attribution.

Classify milestones as **discovery**, **substantive-development**,
**explanatory-development**, **verification**, **external-adoption**,
**archival**, **administrative**, or **other**. Use a release event for
distribution. Describe a genuine development as a milestone and use optional
**dissemination_id** to link it to the release. An administrative milestone can
include **reporting_reference** when earlier reporting is documented.
Validation assertions and engagement observations can appear independently.
A verified assertion requires an evidence URL or reference, and the scope
and status remain visible. A profile's record or assertion alone conveys
no independent scholarly validation. Keep unknown engagement unquantified,
and preserve separate observation dates and sources.

Work and version identifiers are distinguished by scope. Preserve known
persistent identifiers as typed values. Use optional evidence URLs or
references and keep planned milestones out of completed event history.

## Visibility and source control

The public site and default exports select listed public works, discard
private evidence, and remove relationships to excluded local works or
dissemination events. Records, profile links, and evidence items require
explicit visibility. An event's visibility covers its bibliographic context
and author override. Draft and withdrawn records remain excluded from
reports, including the explicitly private annual report.

A public record's top-level fields, contributor details, and Markdown are
public. Keep private prose and identifiers out of those fields and use
private evidence or a separate private record. A private marker filters
outputs. Repository and filesystem permissions determine who can read the
source. Avoid committing sensitive material to a shared checkout. Raw HTML
and embedded images in narratives are disabled. The tool uses a restricted
PyYAML SafeLoader and rejects aliases and duplicate mapping keys.

## Migration from the original PR #1 draft

The unreleased **0.1** schema changed in place. Migrate each draft source
explicitly.

1. Replace **status** with **record_state** and choose **lifecycle** from
   known evidence. Replace **ongoing** with **lifecycle: active** only
   when the work is active. Keep visibility explicit.
2. Move **publication_date** and bibliographic context to the appropriate
   dissemination event. Establish event kind, scope, date precision, and
   provenance separately. Evidence for a snapshot or recovery belongs in
   an archival milestone.
3. Add stable contributor IDs and describe known bibliographic authorship
   explicitly. Add a kind to each milestone. Preserve existing record
   and milestone IDs and supporting evidence.

Validation points to obsolete fields and explains the corresponding new
fields. Both bundled profiles were migrated in this revision. After a
published release or external adoption, create a new schema version for
breaking changes and document an explicit migration preserving provenance
and identifiers.
