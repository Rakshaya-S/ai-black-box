"""Strict, data-only release policy. Revision selection is a separate input."""

from dataclasses import dataclass
from hashlib import sha256
import json
import os
import stat


MAX_BYTES = 8192
_REQUIRED = frozenset({
    "clean_worktree", "clean_index", "block_untracked",
    "repository_regression", "human_approval",
})


@dataclass(frozen=True)
class ReleasePolicy:
    schema_version: int
    requirements: frozenset[str]
    fingerprint: str


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate_policy_key")
    return result


def load_policy(path):
    """Require an explicit regular file. Never create a policy or supply defaults."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("invalid_policy_file")
            raw = stream.read(MAX_BYTES + 1)
    except (OSError, TypeError, ValueError):
        raise ValueError("policy_unavailable") from None
    if len(raw) > MAX_BYTES:
        raise ValueError("policy_too_large")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError):
        raise ValueError("invalid_policy_json") from None
    if not isinstance(data, dict) or set(data) != {"schema_version", "requirements"}:
        raise ValueError("invalid_policy_fields")
    version = data["schema_version"]
    if type(version) is not int or version != 1:
        raise ValueError("unsupported_policy_version")
    rules = data["requirements"]
    if (not isinstance(rules, dict) or set(rules) != _REQUIRED | {"linked_interactive_run"}
            or any(rules[key] is not True for key in _REQUIRED)
            or type(rules["linked_interactive_run"]) is not bool):
        raise ValueError("invalid_policy_requirements")

    # Hash the complete validated policy, independent of JSON whitespace and key order.
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    enabled = frozenset(key for key, value in rules.items() if value)
    return ReleasePolicy(version, enabled, sha256(canonical).hexdigest())
