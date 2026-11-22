"""Integration tests for persistent Project Nessie state.

The test assumes the manually created branch and namespace from the LAB-01
persistence experiment already exist. It checks the Nessie API state; it does
not stop/restart the container itself. Container restart is a separate
operational experiment documented in the lab guide.
"""

from __future__ import annotations

import json
import re
from urllib.request import urlopen

import pytest

# Host-published API endpoint: pytest runs on the host, outside Docker.
NESSIE_API_URL = "http://localhost:19120/api/v2"

# These identifiers are deliberately stable so the persistence experiment
# can be repeated and asserted across container restarts.
PERSISTENCE_BRANCH = "lab-persistence-test"
PERSISTENCE_NAMESPACE = "persistence_probe"


def get_nessie_api_response(path: str) -> dict:
    """Retrieve and decode a JSON response from the Nessie REST API.

    A finite timeout prevents an unavailable service from hanging the test
    process indefinitely. HTTP and JSON errors intentionally propagate so
    pytest reports the underlying failure.
    """

    url = f"{NESSIE_API_URL}{path}"

    with urlopen(url, timeout=10) as response:
        return json.load(response)


@pytest.mark.integration
def test_nessie_persisted_reference_and_namespace_are_available():
    """Verify that the branch and namespace from the restart experiment exist.

    A Nessie branch points to a commit hash. Checking the reference and then
    querying entries at that same hash verifies both the branch identity and
    the namespace visible from its current HEAD.
    """

    reference_response = get_nessie_api_response(
        f"/trees/{PERSISTENCE_BRANCH}"
    )

    reference = reference_response["reference"]

    assert reference["type"] == "BRANCH"
    assert reference["name"] == PERSISTENCE_BRANCH

    # Nessie commit hashes in this configured API are expected to be 64
    # lowercase hexadecimal characters. This validates shape, not semantics.
    assert re.fullmatch(r"[0-9a-f]{64}", reference["hash"]), (
        f"Invalid Nessie branch HEAD hash: {reference['hash']}"
    )

    # Query entries using the named branch, then verify the API resolved the
    # same branch and HEAD hash observed in the reference response.
    entries_response = get_nessie_api_response(
        f"/trees/{PERSISTENCE_BRANCH}/entries"
    )

    effective_reference = entries_response["effectiveReference"]

    assert effective_reference["type"] == "BRANCH"
    assert effective_reference["name"] == PERSISTENCE_BRANCH
    assert effective_reference["hash"] == reference["hash"]

    # Nessie namespace entries encode their hierarchical name as elements.
    namespaces = [
        entry["name"]["elements"]
        for entry in entries_response["entries"]
        if entry["type"] == "NAMESPACE"
    ]

    assert [PERSISTENCE_NAMESPACE] in namespaces, (
        f"Namespace '{PERSISTENCE_NAMESPACE}' was not found "
        f"in branch '{PERSISTENCE_BRANCH}'."
    )

    # This lab expects a small result set. A paginated response would require
    # explicit pagination rather than silently assuming all entries were read.
    assert entries_response["hasMore"] is False
