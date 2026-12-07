# Scholium repository guidance

- Keep the engine, schema, generic templates, and CLI independent of pilot
  profiles. Keep personal or presentation-only material outside
  **records/**. Treat profile data as input, with only its selected public
  projection reaching public rendering and exports.
- Preserve source provenance and record, milestone, contributor, and
  dissemination IDs. A dated snapshot or recovered file is archival evidence.
  A first-public assertion must trace to evidence for first availability.
- Preserve explicit contributor roles and ordered bibliographic authorship.
  Verify that a typed event represents either development, dissemination,
  archival activity, or another documented action before counting it.
- Edit the canonical YAML, Markdown, or versioned schemas. Rebuild under
  ignored **build/**. Keep private student information and private reports
  out of the repository and CI artifacts.
- Run the tests and build both profiles. Report actual checks and unresolved
  institutional verification. Leave the affected PR open for maintainer
  review and preserve the university-hosted site and other repositories.
