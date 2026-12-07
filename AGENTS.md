# Scholium repository guidance

- Keep the importable package, schemas, templates, and CLI independent of
  individual profiles. Use the existing profile layout for pilot content.
- Preserve source provenance. Record unknown dates, identifiers, roles,
  engagement, and validation honestly. A source recovery, artifact build, or
  play-session certificate does not imply public release or independent review.
- Edit the canonical YAML and Markdown or the versioned schemas. Rebuild
  outputs locally under ignored `build/`. Keep drafts and private evidence
  out of public artifacts. Never put private student information in this repo.
- Use `python -m pytest` and build both checked-in profiles before review.
  Report the checks actually run and any unresolved verification.
- Leave external projects and Purdue sites untouched. Ask the owner before
  deployment, DOI registration, or institutional import.
