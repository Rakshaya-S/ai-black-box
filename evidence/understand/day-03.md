# Day 3 · Validation evidence

**Manually assembled · Actual execution date: December 1, 2026 · Understand.** The input was synthetic. The Python assertions, file reads and checksum comparisons actually ran. The run reused the Day 2 harness's event summarizer and diagnostic filter as an imported module. Its CLI and model entry points were never called. No separate Codex invocation was requested for these checks. Runtime model, effort and token usage for the documentation conversation are unknown.

## Evidence and interpretation

| Observation | Result |
|---|---|
| Privacy inputs | Synthetic thread and item IDs, prompt, command argument, output, path, patch, agent text, reasoning, tool payload, error, extra usage field, unknown event, nested field and stderr. Inputs stayed in memory. |
| Retained fields | Thread and item aliases, safe command label, failed status and exit 1, allowlisted usage integer 7, fixed diagnostic category. The 7 is synthetic input. A boolean and a negative usage value were dropped. |
| Export inspection | Zero canary-prefix occurrences in all three temporary pack files. HTML escaped a separate synthetic note with markup and an ampersand. |
| Baseline | Identical artifact bytes on repeat rendering. Original manifest digest held outside the pack in memory. |
| Tamper sequence | Clean → verified. Appended space → content mismatch. Missing file → inventory mismatch. Extra file → inventory mismatch. Symlink to identical fixture bytes → invalid file. Altered artifact plus regenerated manifest → manifest mismatch against original anchor. |
| Trust control | That same altered pack verified against the replacement anchor. The verifier needs an independently trusted reference for tamper evidence. |
| Cleanup | Temporary root verified absent after the experiment. No production recorder, exporter or signed attestation was exercised. |

## Observed stdout

Exit code 0. The digest below belongs to the **disposable synthetic manifest**; the [Evidence Pack index](../README.md) lists the actual project artifacts separately.

```text
events 9 marker occurrences 0 HTML tags ['p']
manifest SHA-256 0a5b8f322d090a4931f4a52805d02975e65be4279443e5112675d944e43c4bc0
integrity outcomes ['verified', 'content_mismatch', 'inventory_mismatch', 'inventory_mismatch', 'invalid_file', 'manifest_mismatch', 'verified']
temporary fixture removed
```

## Exact validation command

From the repository root with the [existing harness](../../experiments/day02_codex_capture.py) available. This is the executed fixture, preserved here for inspection. The two artifact names and the manifest schema are fixed for this experiment.

```bash
python3 -I -B - <<'PY'
from pathlib import Path
import hashlib, html, json, runpy, tempfile
from html.parser import HTMLParser

probe = runpy.run_path("experiments/day02_codex_capture.py")
def tag(field):
    return "DEMO_CANARY_" + field.upper()
events = [
    {"type":"thread.started", "thread_id":tag("thread"), "prompt":tag("prompt")},
    {"type":"item.completed","item":{"type":"command_execution","id":tag("item"),
     "command":"printf " + tag("arg"), "aggregated_output":tag("output"),
     "exit_code":1,"status":"failed"}},
    {"type":"item.completed","item":{"type":"file_change","changes":[
     {"path":"/synthetic/" + tag("path"),"kind":"update","diff":tag("patch")}]}},
    {"type":"item.completed","item":{"type":"agent_message","text":tag("message")}},
    {"type":"item.completed","item":{"type":"reasoning","text":tag("reasoning")}},
    {"type":"item.completed","item":{"type":"mcp_tool_call","arguments":tag("tool")}},
    {"type":"error","message":"Permission denied " + tag("error")},
    {"type":"turn.completed","usage":{"input_tokens":7,"output_tokens":True,
     "cached_input_tokens":-1,"extra":tag("usage")}},
    {"type":tag("unknown"),"extra":{"nested":tag("extra")}},
]
report = {"diagnostics":set()}
ids = {"thread":{}, "item":{}}
rows = [probe["summarize"](event, Path("marker.txt"), ids, report) for event in events]
probe["diagnostics"]("Permission denied " + tag("stderr"), report)
assert rows[0] == {"type":"thread.started","thread":1}
assert rows[1] == {"type":"item.completed","item":1,"command":"other","exit":1,"status":"failed"}
assert rows[2]["marker_update"] is False and rows[7]["usage"] == {"input_tokens":7}
assert report["diagnostics"] == {"permission_denied"}
assert rows[-1] == {"type":"other"}

def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",",":")).encode()
def digest(data):
    return hashlib.sha256(data).hexdigest()
class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
    def handle_starttag(self, name, attrs):
        self.tags.append(name)
note = "<script>demo()</script> & review"
def render():
    return {"events.json":encode({"events":rows,"diagnostics":sorted(report["diagnostics"])}),
            "review.html":("<p>" + html.escape(note) + "</p>").encode()}
with tempfile.TemporaryDirectory(prefix="aibb-day3-") as temp:
    root = Path(temp)
    pack = root / "pack"
    pack.mkdir()
    artifacts = render()
    names = set(artifacts)
    for name, data in artifacts.items():
        (pack/name).write_bytes(data)
    manifest = pack/"manifest.json"
    manifest.write_bytes(encode({n:digest((pack/n).read_bytes()) for n in names}))
    anchor = digest(manifest.read_bytes())
    def verify(trusted_digest):
        if manifest.is_symlink() or not manifest.is_file():
            return "invalid_manifest"
        raw = manifest.read_bytes()
        if digest(raw) != trusted_digest:
            return "manifest_mismatch"
        if {p.name for p in pack.iterdir()} != names | {"manifest.json"}:
            return "inventory_mismatch"
        listed = json.loads(raw)
        if set(listed) != names:
            return "inventory_mismatch"
        for name in sorted(names):
            path = pack/name
            if path.is_symlink() or not path.is_file():
                return "invalid_file"
            if digest(path.read_bytes()) != listed[name]:
                return "content_mismatch"
        return "verified"
    expected = ["verified","content_mismatch","inventory_mismatch","inventory_mismatch",
                "invalid_file","manifest_mismatch","verified"]
    output = [verify(anchor)]
    safe = b"".join(p.read_bytes() for p in pack.iterdir())
    assert b"DEMO_CANARY_" not in safe
    parser = Tags()
    parser.feed((pack/"review.html").read_text())
    assert parser.tags == ["p"] and html.unescape((pack/"review.html").read_text()[3:-4]) == note
    assert render() == artifacts
    target = pack/"events.json"
    target.write_bytes(target.read_bytes() + b" ")
    output.append(verify(anchor))
    altered = target.read_bytes()
    target.unlink()
    output.append(verify(anchor))
    target.write_bytes(artifacts[target.name])
    extra = pack/"extra.txt"
    extra.touch()
    output.append(verify(anchor))
    extra.unlink()
    sibling = root/"synthetic-copy"
    sibling.write_bytes(target.read_bytes())
    target.unlink()
    target.symlink_to(sibling)
    output.append(verify(anchor))
    target.unlink()
    target.write_bytes(altered)
    manifest.write_bytes(encode({n:digest((pack/n).read_bytes()) for n in names}))
    output.extend([verify(anchor),verify(digest(manifest.read_bytes()))])
    assert output == expected
    print("events",len(rows),"marker occurrences",safe.count(b"DEMO_CANARY_"),"HTML tags",parser.tags)
    print("manifest SHA-256",anchor)
    print("integrity outcomes",output)
assert not root.exists()
print("temporary fixture removed")
PY
```

## Decision record

The developer authorized Day 3 synthetic validation, final MVP scope definition and Understand documentation. The [validation report](../../docs/research/day-03-validation-report.md) records the scope and release gates. Human acceptance of Day 3 and authorization to transition to Plan remain pending.
