# Design

Scholium separates the reusable package from profile content. The Python
package ships versioned schemas and generic Jinja templates. The Sinclair
pilot and fictional Rivermere collection are ordinary profile data.
Validation, builds, and exports run offline.

The data model separates the editor's decision to list a record, the work's
lifecycle, visibility, and typed dissemination. A journal publication is
one possible event in the work's history. A milestone describes development,
verification, adoption, record keeping, or unclassified activity.
Dissemination events and milestones retain provenance and stable IDs.
Explicit ordered authorship can differ by event. Other contributor roles
remain visible.

The loader validates the source tree and local references before projecting
output. Projections remove private evidence and references to excluded
targets. Static HTML uses autoescaped templates, a renderer that disables
raw HTML and embedded images, and JSON-safe serialization for structured
data. Scholium reports use the same safe renderer for full narratives.
Statistics are scoped to a reporting window. Institutional bundles keep
a sparse machine projection alongside a human-readable evidence packet.

## Presentation boundary

The current templates provide generic indexes and record pages. A separate
presentation follow-up can add optional, trusted profile-local templates,
assets, and presentation-only content without changing canonical records.
Only the filtered public projection may enter those templates. Template and
asset paths should be safe relative paths, with explicit file selection and
offline deterministic rendering. Templates and scripts authored by the
maintainer are trusted code. A template directory provides no sandbox.
Personal material and curated questions live outside **records/**.
The workshop prototype and personal Experimental Kitchen integration belong
to that follow-up, independent of scholarly exports.

The proposed MIT scope covers reusable code, schemas and generic templates
pending approval. Profile materials and external artifacts have separate
rights. Future publication is a maintainer action. CI only builds and
uploads review artifacts.
