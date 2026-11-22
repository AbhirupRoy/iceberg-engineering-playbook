# Documentation Index

This repository is a reproducible engineering curriculum, not merely a collection of commands.

## Start here

1. Read the [root README](../README.md).
2. Review the [learning roadmap](learning-roadmap.md).
3. Check the [progress tracker](progress-tracker.md) before each session.
4. Read [version matrix and architecture decisions](architecture/version-matrix-and-decisions.md) before changing infrastructure or dependencies.
5. For a new Ubuntu VM, follow the [fresh Linux development environment bootstrap](setup/linux-development-environment.md) first.
6. Follow the [LAB-01 complete guide](labs/lab-01-complete-guide.md).

## Documentation map

| Document | Purpose |
|---|---|
| [Learning roadmap](learning-roadmap.md) | Phases 0–14, objectives, exit criteria, lab mapping |
| [Progress tracker](progress-tracker.md) | Status, evidence, decisions, unresolved items, next steps |
| [Version matrix and decisions](architecture/version-matrix-and-decisions.md) | Pins, architecture decisions, persistence, version-change process |
| [Linux environment bootstrap](setup/linux-development-environment.md) | Fresh Ubuntu VM prerequisites, installations, rationale, project setup, and validation |
| [LAB-01 guide](labs/lab-01-complete-guide.md) | Lab infrastructure operation, table creation, inspection, troubleshooting, shutdown |
| [LAB-01 code walkthrough](labs/lab-01-code-walkthrough.md) | File-by-file responsibilities, execution flow, design boundaries |
| [LAB-01 session log](../labs/lab-01/SESSION-2026-11-22.md) | Dated execution evidence and troubleshooting |
| [Engineering notes](engineering-notes/README.md) | Cross-cutting engineering lessons |

## Repository file and script criteria

Keep the repository focused on the Iceberg learning and engineering objectives. Add a file only when it has a clear responsibility and a maintained role in the project.

Before adding a script or other implementation file, confirm:

1. **Distinct purpose:** It provides a capability that is not already implemented by an existing Make target, Python module, SQL file, test, or Docker Compose service.
2. **Clear owner and caller:** Its intended user and invocation path are known (developer, test suite, CI, container entrypoint, or operator).
3. **Single source of configuration:** It reuses the project's pinned versions, configuration, credentials, and environment conventions instead of duplicating them.
4. **Safe lifecycle:** Its effects are explicit. Destructive actions require an unambiguous name, explicit confirmation, and documentation of exactly what is deleted or changed.
5. **Repeatability:** It is safe to rerun where practical, handles failures clearly, and does not leave unexplained partial state.
6. **Validation:** It has an appropriate test, assertion, or documented verification procedure.
7. **Learner documentation:** Non-obvious commands and decisions explain what they do, why they are needed, expected effects, and relevant failure modes.

Prefer the existing project interfaces:
- **Makefile** for developer-facing orchestration and common workflows.
- **Python modules/scripts** for reusable logic, validation, and operations that need structured error handling or testability.
- **SQL files** for versioned, reviewable SQL examples and table operations.
- **Docker Compose** for containerized infrastructure and service lifecycle.
- **Tests** for repeatable assertions of expected behaviour.

Do not add a shell script that only wraps an existing Make target, a second dependency installation path, or a duplicate start/stop/reset interface. A shell script is appropriate when it performs a genuinely distinct operation that is clearer and safer as a script than as a Make recipe or Python module.

Apply the same purpose test to documentation: keep durable concepts, architecture decisions, operating instructions, and reusable troubleshooting guidance. Do not retain one-off retrospective documents when their lasting lesson can be expressed more clearly as a concise project standard or incorporated into the relevant guide. Keep session-specific evidence in dated session logs and current status in the progress tracker.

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
