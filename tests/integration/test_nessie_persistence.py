
"""Integration tests for persistent Project Nessie state."""

from __future__ import annotations

import json
import re
from urllib.request import urlopen

import pytest

NESSIE_API_URL = "http://localhost:19120/api/v2"

PERSISTENCE_BRANCH = "lab-persistence-test"
PERSISTENCE_NAMESPACE = "persistence_probe"


def get_nessie_api_response(path: str) -> dict:
    """Retrieve and decode a response from the Nessie REST API."""

    url = f"{NESSIE_API_URL}{path}"

    with urlopen(url, timeout=10) as response:
        return json.load(response)


@pytest.mark.integration
def test_nessie_persisted_reference_and_namespace_are_available():
    """Verify that the branch and namespace from the restart experiment exist.

    The container restart itself is performed separately as an operational
    validation. This test verifies that the resulting state is still available.
    """

    reference_response = get_nessie_api_response(
        f"/trees/{PERSISTENCE_BRANCH}"
    )

    reference = reference_response["reference"]

    assert reference["type"] == "BRANCH"
    assert reference["name"] == PERSISTENCE_BRANCH
    assert re.fullmatch(r"[0-9a-f]{64}", reference["hash"]), (
        f"Invalid Nessie branch HEAD hash: {reference['hash']}"
    )

    entries_response = get_nessie_api_response(
        f"/trees/{PERSISTENCE_BRANCH}/entries"
    )

    effective_reference = entries_response["effectiveReference"]

    assert effective_reference["type"] == "BRANCH"
    assert effective_reference["name"] == PERSISTENCE_BRANCH
    assert effective_reference["hash"] == reference["hash"]

    namespaces = [
        entry["name"]["elements"]
        for entry in entries_response["entries"]
        if entry["type"] == "NAMESPACE"
    ]

    assert [PERSISTENCE_NAMESPACE] in namespaces, (
        f"Namespace '{PERSISTENCE_NAMESPACE}' was not found "
        f"in branch '{PERSISTENCE_BRANCH}'."
    )

    assert entries_response["hasMore"] is False
