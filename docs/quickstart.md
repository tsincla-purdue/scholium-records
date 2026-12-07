# Quickstart

Install Python 3.11 or newer. From the repository root, create a virtual
environment and install the package in editable mode with its test tools.

On POSIX shells:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[test]"
python -m pytest
```

On Windows PowerShell, invoke the virtual environment directly. This works
without changing PowerShell script execution policy.

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[test]"
.venv\Scripts\python.exe -m pytest
.venv\Scripts\scholium.exe validate --profile profiles/thomas-sinclair
```

## Build and browse

With the environment activated, build the pilot in one command.

```sh
scholium build --profile profiles/thomas-sinclair --out build/site
python -m http.server 3000 --bind 127.0.0.1 --directory build/site
```

Visit `http://127.0.0.1:3000/` for the workshop. Replace the profile and
output paths with `profiles/example` and `build/example` to see the
fictional profile. You can point `--profile` to any directory with a
`profile.yaml` and `records/`. Copy an example record and change the
directory name and YAML ID together.

Scholium owns the contents of generated site and institutional bundle
directories. Pick a dedicated output directory for each workflow. On a
successful rebuild Scholium replaces the previous tree, including any pages
for works whose visibility changed.

## Add a non-paper work outside the checkout

Copy **profiles/example/** to a directory outside the checkout, such as
**../my-profile**. Update the profile ID and display text if it will become
a separate collection. Replace the fictional records with your own before
publishing. In **../my-profile/records/tide-observations/**, save this
minimal **record.yaml**.

~~~yaml
schema_version: "0.1"
id: tide-observations
title: Tide observations field notebook
resource_type: living-exposition
record_state: listed
lifecycle: active
visibility: public
activities: [research]
contributors:
  - id: example-contributor
    name: Example Contributor
    roles: [Investigation]
summary: An exploratory field notebook for documenting tide observations.
~~~

Save **index.md** in the same directory. Replace the fictional example text
with a sourced account of your contribution.

~~~markdown
## Why document the observations?

The notebook compares shoreline observations made on different days and
describes which changes are visible from a fixed vantage point.
~~~

Run the following from the repository root with the virtual environment
activated. On PowerShell you can invoke **.venv/Scripts/scholium.exe** for
each command.

~~~sh
scholium validate --profile ../my-profile
scholium build --profile ../my-profile --out build/my-profile
scholium export --profile ../my-profile --format annual-report --year 2026 --out build/my-profile-2026.md
scholium export --profile ../my-profile --format elements --year 2026 --out build/my-profile-elements
~~~

Open **build/my-profile-elements/manual-entry.md** for the full narrative and
roles. This active work has no recorded dissemination date and appears in
the review section. When you have evidence of a dated release or
development, add the corresponding event to its YAML.

## Manual GitHub Pages publishing

When the owner chooses to publish, generate a site with the Pages project
prefix. For a domain-root deployment, omit the prefix.

```sh
scholium build --profile profiles/thomas-sinclair --out build/site --base-path /scholium-records
```

Check the whole site at that prefix before uploading. For example, build into
`build/preview/scholium-records` with the same prefix and serve
`build/preview` locally. Optional `site_url` in the profile specifies the
full public profile root, including its prefix, for canonical links. Set it
only when there is a known publishing URL. Review the generated HTML, then
publish the **site contents** through the maintainer's chosen Pages source or
deployment workflow. Keep the generated `.nojekyll` file for branch-based
hosting. Repository CI builds and uploads review artifacts only.
