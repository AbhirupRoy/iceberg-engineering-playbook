# Documentation Index

This repository is a reproducible engineering curriculum, not merely a collection of commands.

## Start here

1. Read the [root README](../README.md).
2. Review the [learning roadmap](learning-roadmap.md).
3. Check the [progress tracker](progress-tracker.md) before each session.
4. Read [version matrix and architecture decisions](architecture/version-matrix-and-decisions.md) before changing infrastructure or dependencies.
5. For a new Ubuntu VM, follow the [fresh Linux development environment bootstrap](setup/linux-development-environment.md) first.\n6. Follow the [LAB-01 complete guide](labs/lab-01-complete-guide.md).

## Documentation map

| Document | Purpose |
|---|---|
| [Learning roadmap](learning-roadmap.md) | Phases 0–14, objectives, exit criteria, lab mapping |
| [Progress tracker](progress-tracker.md) | Status, evidence, decisions, unresolved items, next steps |
| [Version matrix and decisions](architecture/version-matrix-and-decisions.md) | Pins, architecture decisions, persistence, version-change process |
| [Linux environment bootstrap](setup/linux-development-environment.md) | Fresh Ubuntu VM prerequisites, installations, rationale, project setup, and validation |\n| [LAB-01 guide](labs/lab-01-complete-guide.md) | Lab infrastructure operation, table creation, inspection, troubleshooting, shutdown |
| [LAB-01 code walkthrough](labs/lab-01-code-walkthrough.md) | File-by-file responsibilities, execution flow, design boundaries |
| [LAB-01 session log](../labs/lab-01/SESSION-2026-11-22.md) | Dated execution evidence and troubleshooting |
| [Engineering notes](engineering-notes/README.md) | Cross-cutting engineering lessons |

## Learning workflow

**Understand → Design → Implement → Observe → Validate → Document → Review**

Every substantial topic should explain the business problem, Iceberg concepts and guarantees, internal metadata/file representation, engine/catalog behavior and versions, complete runnable code, expected assertions, physical object-store inspection, failure scenarios, troubleshooting, production relevance, and next topic.

## Source-of-truth rules

- Version pins and architecture decisions: architecture/version-matrix-and-decisions.md plus versions/lab-01-versions.yaml.
- Curriculum scope: learning-roadmap.md.
- Current completion evidence: progress-tracker.md and dated session logs.
- Lab instructions: individual lab guides.
- Reconcile status across documents after every session.
- A phase is not complete because one lab command succeeded.

Prefer official Apache Iceberg docs/spec/source, then official Spark, Nessie, Trino, Flink, and PyIceberg docs. Blogs/community sources are supplemental. Version-sensitive statements must name their version scope.
