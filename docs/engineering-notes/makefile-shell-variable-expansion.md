# GNU Make Recipe Variables Versus Shell Variables

## Symptom

The first make lab-01-start run printed:

```text
Waiting for :
: READY
```

The HTTP readiness checks succeeded. The service label and URL were missing.

## Root cause: two interpreters

A Makefile recipe is processed by GNU Make before it is passed to the shell.

1. GNU Make expands Make variables.
2. The shell expands shell variables after Make processing.

The original recipe used one dollar sign for shell variables. Make treated those references as its own variables. Since they were undefined, they expanded to empty strings before the shell received the command.

## Correct rule

| Desired variable | Syntax in Makefile recipe | Expanded by |
|---|---|---|
| Make variable | $(READY_TIMEOUT_SECONDS) | GNU Make |
| Shell variable | Two dollar signs followed by a braced name | Shell |
| Shell positional parameter | Two dollar signs followed by the positional number | Shell |

The doubled dollar sign tells Make to pass one literal dollar sign to the shell. For example, the Makefile source uses two dollar signs before each shell variable name, whereas the shell receives one.

## Safe inspection

Preview the expanded recipe:

```bash
make -n lab-01-start READY_TIMEOUT_SECONDS=240 READY_POLL_INTERVAL_SECONDS=5
```

-n prints commands instead of executing them. Inspect service labels, URLs, timeout, and polling values. Then run the actual target and validate behavior. Dry-run cannot prove endpoint readiness or script success.

## Related shell concepts

- set -e: stop after a failing command (subject to shell semantics).
- set -u: treat unset variables as errors.
- set -a: automatically export variables assigned afterward.
- dot followed by a path: POSIX shell syntax to source a file; more portable for Make's default /bin/sh than Bash's source.
- command -v curl: check whether a required executable is on PATH.
- curl --fail --silent: treat HTTP error responses as failures and suppress routine output.
- sleep and elapsed-time arithmetic: bounded polling rather than an infinite wait.

## Why this matters

Build tools often combine multiple interpreters: Make, shell, YAML, Docker Compose interpolation, Python, SQL, and Spark configuration. A value can be valid in one layer and interpreted differently in another. Identify which component owns each variable and escape it for that layer.

The failure also illustrates observability: readiness worked, but misleading diagnostics hid which service was checked.

## Evidence in this project

The Makefile was corrected. The subsequent make lab-01-start displayed all three service names and URLs and completed storage, table, and metadata checks successfully.
