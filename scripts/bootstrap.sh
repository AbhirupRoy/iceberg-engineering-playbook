#!/usr/bin/env bash
# Legacy bootstrap helper retained for reference.
#
# The current project-standard setup uses pyenv + uv + uv.lock. Prefer
# "make bootstrap" so dependencies are installed from the committed lockfile.
# This older script creates a plain venv and installs the project with pip;
# it does not enforce the repository's uv.lock and can resolve newer versions.
#
# set -e: stop when a command fails.
# set -u: treat references to unset variables as errors.
# pipefail: propagate failures from any command in a pipeline.
set -euo pipefail

# Create an isolated environment in the repository rather than installing
# project packages into Ubuntu's system Python.
python3 -m venv .venv

# Activate the environment so subsequent pip commands target this venv.
. .venv/bin/activate

# Upgrade pip inside the venv. This is not version-pinned in this legacy
# script, another reason to prefer the locked uv bootstrap workflow.
pip install --upgrade pip

# Install the current project in editable mode so local source changes are
# immediately visible. Dependency versions are resolved by pip, not uv.lock.
pip install -e .
