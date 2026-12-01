# Reference Index

This index routes a Python distribution question to one of the three answer pages in this
workspace: [Metadata And Declared Surface](metadata-and-declared-surface.md) for the
declarations a consumer receives, [Artifact Contents And
Selection](artifact-contents-and-selection.md) for what a build emits and what an archive
contains, and [Installed State And Consumer
Evidence](installed-state-and-consumer-evidence.md) for what an installation leaves behind
and which observation counts as consumer evidence. The pages carry the rules, bounds,
worked cases, and evidence limits; this index only routes.

## Route By Consumer Question

- **Which declaration reaches a consumer, and where is each one recorded?** If the question
  is about the `pyproject.toml` tables, static or dynamic metadata, build-system keys, or
  the entry-point record rather than about an archive, start at [the four specified
  tables](metadata-and-declared-surface.md#the-four-specified-tables-and-the-absent-project-table).
- **What does a build configuration emit, and what is inside each artifact?** If the
  question is about build roles, required wheel or sdist membership, extraction, or
  package-data selection rather than about installed state, start at [wheel members and
  the install scheme](artifact-contents-and-selection.md#wheel-members-install-scheme-and-record).
- **What has an installation left in an environment, and what does a clean install prove?**
  If the question is about the installed `.dist-info` record, editable exposure, the
  ordered consumer diagnosis, or the clean-install chain rather than about archive
  membership, start at [the installed
  record](installed-state-and-consumer-evidence.md#the-installed-dist-info-record).

## Keep Evidence At The Right Boundary

Every statement in these pages applies only to the tool, version, mode, and evidence type
named beside it. The pages report documented mechanism: no build, install, or publication
was performed for them, and none of their statements is a measured result.

Declared metadata, wheel members, sdist members, installed state, and published state are
separate evidence layers. A result in one does not combine with another into a single pass:
a declared field is not an artifact member, a member listing is not an installation, and
an installation is not a publication.

## Keep Index Ownership Explicit

This index routes; it does not answer, and a route grants no operation, tool, edit,
permission, sequence, approval, or completion authority. This workspace owns authorized
distribution metadata, build, artifact-content, and installability work only. Uploading
artifacts, administering an index, deploying an application, and release-policy decisions
sit outside it, and no route here establishes publication, deployment, or broader
compatibility.
