# Design

Scholium separates the package from profile content. The Python package
ships the versioned schemas and Jinja templates as resources and applies the
same pipeline to every profile. The Sinclair workshop and fictional Rivermere
profile are ordinary user data under `profiles/`. No package code depends
on their names, institutions, records, or paths.

The loader validates the local source tree and resolves profile-local
relationships before projecting any output. The visibility projection
runs before rendering and removes links to excluded works. Static markup
uses autoescaped templates, escaped Markdown source, centralized route
construction, and JSON-safe serialization for structured data. The site has
keyboard-accessible navigation and no JavaScript dependency or remote styles.

Resource types help a reader browse contributions. Activity classifications
support reporting across types. Milestones capture dated changes, and
validation and engagement remain scoped observations. A contribution's
identity persists across versions. Institutional candidates are deliberately
selective because source records are broader than bibliographic forms.

The pilot is a small working corpus. The Ladybugs title and rules are tied
to the pinned game source. Origami Lab's public repository documents the
experimental system. Unverified proposed works stay in draft. No external
software or Purdue site is copied, changed, or deployed.

There is no database, service account, telemetry, external API dependency at
runtime, or institutional submission. MIT is proposed for project code
pending maintainer approval. Existing profile material and linked artifacts
retain their own rights.
