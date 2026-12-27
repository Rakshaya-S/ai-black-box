"""Portable snapshots and local verification of their file fingerprints."""

from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from . import dashboard, store

VERSION = 1
FILES = ("README.md", "dashboard.html", "evidence.json")
MANIFEST = "manifest.json"
EXPECTED = frozenset((*FILES, MANIFEST))
README = """# AI Black Box · Portable Evidence Pack

Open dashboard.html in a browser and use the development timeline to select a run.
evidence.json contains the same run evidence and summarizes lifecycle records.
A stage marked missing has no recorded run in this snapshot. Run states describe
recorded evidence and do not establish completion of a lifecycle stage.

Synthetic runs, imported interactive turns, developer-confirmed requests and human review decisions are
labeled. Git associations identify revisions and do not establish AI authorship.
Imported command outcomes are Codex-reported. Automatic live-stream capture remains unverified. This is an application export,
separate from the final competition submission Evidence Pack.

Behavioral applicability is scoped to each recorded target and the check
definition and committed inputs available at export. File integrity attempts
remain historical. Recorder regression tests are tracked outside the run database.
Optional release_summary.gate records a user-supplied historical result. Matching
revisions and policy do not authenticate execution. Export does not evaluate
current readiness. A future gate always requires a fresh check.

## Verify the files

From the AI Black Box project checkout, run:

    python3 -B -m aibb verify-pack /path/to/pack

The verifier detects modified, missing and unexpected files. Matching SHA-256
fingerprints establish consistency with manifest.json. They do not authenticate
the pack, its author or its origin. Someone who can change the payload and
manifest together can replace both. Compare with a separately trusted reference
when one is available.
"""


def _json(data):
    return (json.dumps(data, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode("utf-8")


def generate(db, output, *, repo=None, sensitive=False, release_pair=None, prior_run=None, gate_files=None):
    entries, summary = dashboard.export_snapshot(
        db, repo=repo, sensitive=sensitive, release_pair=release_pair, prior_run=prior_run,
        gate_files=gate_files)

    lifecycle = {}
    for stage in store.STAGES:
        runs = [entry["run"] for entry in entries if entry["run"]["stage"] == stage]
        lifecycle[stage] = {"status": "recorded" if runs else "missing",
                            "runs": [{"id": run["id"], "state": run["state"]} for run in runs]}
    evidence = {
        "schema_version": VERSION,
        "sensitive_content_approved_for_sharing": sensitive,
        "genuine_codex_capture": ("imported_interactive" if any(
            e["run"]["source"] == "imported_interactive" for e in entries) else "unavailable"),
        "automatic_live_stream_capture": "unverified",
        "lifecycle": lifecycle,
        "runs": entries,
    }
    if summary is not None:
        evidence["release_summary"] = summary
    payload = {
        "README.md": (README + "\nSensitive content: "
                      + ("approved for sharing in this export." if sensitive else "omitted.") + "\n").encode(),
        "dashboard.html": dashboard.render_snapshot(entries, sensitive=sensitive, summary=summary).encode(),
        "evidence.json": _json(evidence),
    }
    payload[MANIFEST] = _json({
        "schema_version": VERSION,
        "sha256": {name: sha256(content).hexdigest() for name, content in payload.items()},
    })
    output = Path(output)
    try:
        output.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError("pack output already exists; choose a new directory") from None
    created = []
    try:
        for name, content in payload.items():
            fd = os.open(output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            created.append(name)
            with os.fdopen(fd, "wb") as file:
                file.write(content)
    except (OSError, KeyboardInterrupt):
        for name in created:
            (output / name).unlink()
        output.rmdir()
        raise


def _open_file(directory, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    file = os.fdopen(fd, "rb")
    if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
        file.close()
        raise ValueError(f"not a regular pack file: {name}")
    return file


def verify(path):
    """Verify a fixed inventory without trusting manifest paths."""
    directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        names = set(os.listdir(directory))
        missing = EXPECTED - names
        unexpected = names - EXPECTED
        if missing or unexpected:
            errors = []
            if missing:
                errors.append("missing files: " + ", ".join(sorted(missing)))
            if unexpected:
                errors.append(f"unexpected files: {len(unexpected)}")
            raise ValueError(" | ".join(errors))
        try:
            with _open_file(directory, MANIFEST) as file:
                raw = file.read(8193)
            manifest = json.loads(raw) if len(raw) <= 8192 else None
        except (UnicodeError, ValueError, RecursionError):
            manifest = None
        if (not isinstance(manifest, dict) or set(manifest) != {"schema_version", "sha256"}
                or type(manifest["schema_version"]) is not int
                or manifest["schema_version"] != VERSION
                or not isinstance(manifest["sha256"], dict)
                or set(manifest["sha256"]) != set(FILES)):
            raise ValueError("invalid pack manifest")
        for name in FILES:
            digest = sha256()
            with _open_file(directory, name) as file:
                for chunk in iter(lambda: file.read(65536), b""):
                    digest.update(chunk)
            if digest.hexdigest() != manifest["sha256"][name]:
                raise ValueError(f"fingerprint mismatch: {name}")
        if set(os.listdir(directory)) != EXPECTED:
            raise ValueError("pack inventory changed during verification")
    finally:
        os.close(directory)
