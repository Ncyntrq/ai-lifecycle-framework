"""Field- and stream-bound public provenance for the pinned canonical runner.

Only manifest facts and the pre-credential exact preflight supply public values.
Neither arbitrary log strings nor values first observed after credentials do so.
"""
import json
import re
from secret_detector import public_json_spans


class RunnerProvenance:
    def __init__(self, manifest, pin, preflight, target, references=None):
        self.manifest = manifest
        self.pin = pin
        self.target = target
        self.files = {p: {k: v[k] for k in ("sha256", "size")}
                      for p, v in manifest["files"].items()}
        self.attributes = frozenset(manifest["candidate_environment"]["attribute_paths"])
        # The preflight was completed and pinned before any credential read.
        if (preflight.get("status") != "PASS" or preflight.get("manifest_sha256") != pin
                or preflight.get("head") != manifest["head"] or preflight.get("tree") != manifest["tree"]):
            raise ValueError("Invalid pre-credential provenance")
        self.attributes |= frozenset(preflight["execution_environment"]["attribute_paths"])
        self.root = manifest["root"]
        self.references = {}
        for kind, report in (references or {}).items():
            if self.template(report, kind) is None:
                raise ValueError("Invalid pre-credential diagnostic identity")
            self.references[kind] = report["raw"]["stdout"]
        # Match a complete canonical command, never an arbitrary heading prefix.
        envelope = self.root.rsplit("\\", 1)[0]
        command = ("Running: .venv/Scripts/python.exe -B scripts/prepare_exact_candidate.py preflight --root "
                   + self.root + " --manifest " + envelope + "\\manifest.json --manifest-sha256 "
                   + pin + " --report " + envelope + "\\run-")
        self.inventory_command = re.compile(re.escape(command.encode()) + rb"[0-9a-f]{32}\\(?:before|after)\.json")

    def template(self, document, kind):
        """Select exact independent facts only at the supported schema locations."""
        if not isinstance(document, dict):
            return None
        if kind == "inventory":
            if any(document.get(k) != v for k, v in {
                    "head": self.manifest["head"], "tree": self.manifest["tree"],
                    "manifest_sha256": self.pin}.items()):
                return None
            result = {"byte_inventory": {"files": self.files}}
        elif kind in {"cached", "worktree"}:
            fingerprints = document.get("fingerprints")
            if (document.get("schema_version") != 1 or document.get("candidate_mode") != kind
                    or not isinstance(fingerprints, dict)
                    or fingerprints.get("head") != self.manifest["head"]
                    or fingerprints.get("index_entries_sha256") != self.manifest["candidate_entries_sha256"]):
                return None
            result = {"fingerprints": {"inputs": self.files}}
        else:
            return None
        env = document.get("execution_environment")
        if isinstance(env, dict) and isinstance(env.get("attribute_paths"), list):
            # Array order can grow after runtime caches are created. Values must
            # still be members of the independently frozen attribute inventory.
            result["execution_environment"] = {"attribute_paths": [
                p if isinstance(p, str) and p in self.attributes else None
                for p in env["attribute_paths"]]}
        return result

    def json_spans(self, raw, kind):
        try:
            document = json.loads(raw)
            template = self.template(document, kind)
        except (ValueError, TypeError, RecursionError):
            return []
        # public_json_spans rejects duplicate keys, malformed/noncanonical strings
        # and trailing bytes for the entire document, even outside public fields.
        spans = public_json_spans(raw, template)
        reference = self.references.get(kind)
        if reference is not None and document.get("raw", {}).get("stdout") == reference:
            # Never exempt the whole diagnostic string. It must first match the
            # complete independent pre-credential reference, then only canonical
            # JSON path tokens from the pinned inventory get individual spans.
            token = json.dumps(reference, ensure_ascii=True)[1:-1].encode("ascii")
            containers = public_json_spans(raw, {"raw": {"stdout": reference}})
            offsets = [a for a,b in containers if raw[a:b] == token]
            public_paths = set(self.files) | set(self.attributes)
            for match in re.finditer(r'"(?:[^"\\]|\\.)*"', reference):
                try:
                    path = json.loads(match.group())
                except ValueError:
                    continue
                if match.group() != json.dumps(path, ensure_ascii=True):
                    continue
                intervals = []
                if path in public_paths:
                    intervals.append((match.start()+1, match.end()-1))
                elif re.search(r'"index_eol"\s*:\s*$', reference[max(0, match.start()-64):match.start()]):
                    # A retained source-line fixture can itself contain the
                    # canonical JSON rendering of git ls-files --eol. Only the
                    # path column of a complete valid line gets provenance;
                    # never the whole nested string or its attributes/messages.
                    cursor = 0
                    for line in path.splitlines(keepends=True):
                        eol = re.fullmatch(r'i/[a-z-]* +w/[a-z-]* +attr/[^\t\r\n]*\t([^\r\n]+)(?:\r?\n)?', line)
                        if eol and eol[1] in self.files:
                            a = cursor + eol.start(1)
                            b = cursor + eol.end(1)
                            intervals.append((match.start()+1 + len(json.dumps(path[:a], ensure_ascii=True)[1:-1]),
                                              match.start()+1 + len(json.dumps(path[:b], ensure_ascii=True)[1:-1])))
                        cursor += len(line)
                for a,b in intervals:
                    left = len(json.dumps(reference[:a], ensure_ascii=True)[1:-1].encode("ascii"))
                    right = len(json.dumps(reference[:b], ensure_ascii=True)[1:-1].encode("ascii"))
                    spans.extend((base+left, base+right) for base in offsets)
        return spans

    def safety_spans(self, raw):
        line = ("Permitted development/test target: " + self.target).encode("ascii")
        # Whole line, exact command/stream context; no substring/path allowlist.
        if raw not in (line + b"\n", line + b"\r\n"):
            return []
        return [(len(b"Permitted development/test target: "), len(line))]

    def artifact_spans(self, name, raw):
        if name in {"before.json", "after.json"} or re.fullmatch(r"[0-9]{2}-Exact-candidate-(?:preflight|postflight)\.log", name):
            return self.json_spans(raw, "inventory")
        if re.fullmatch(r"[0-9]{2}-Working-tree-whitespace-policy\.log", name):
            return self.json_spans(raw, "worktree")
        if re.fullmatch(r"[0-9]{2}-Index-whitespace-policy\.log", name):
            return self.json_spans(raw, "cached")
        if re.fullmatch(r"[0-9]{2}-Database-target-safety\.log", name):
            return self.safety_spans(raw)
        return []

    def aggregate_spans(self, raw):
        lines = raw.splitlines(keepends=True)
        starts, total = [], 0
        for line in lines:
            starts.append(total)
            total += len(line)
        spans = []
        for i, line in enumerate(lines):
            heading = line.rstrip(b"\r\n")
            kind = None
            if self.inventory_command.fullmatch(heading):
                kind = "inventory"
            elif heading == b"Running: .venv/Scripts/python.exe -B scripts/check_git_whitespace.py --cached --json":
                kind = "cached"
            elif heading == b"Running: .venv/Scripts/python.exe -B scripts/check_git_whitespace.py --worktree --json":
                kind = "worktree"
            elif heading == b"Running: Existing Python environment (configuration-only target safety check)":
                if i + 1 < len(lines):
                    spans.extend((a + starts[i + 1], b + starts[i + 1]) for a, b in self.safety_spans(lines[i + 1]))
            if kind is None or i + 1 >= len(lines) or lines[i + 1].rstrip(b"\r\n") != b"{":
                continue
            # Canonical reports pretty-print the root closing brace at column 0.
            # No fallback to scanning JSON anywhere inside unrelated/error output.
            end = next((j for j in range(i + 2, len(lines)) if lines[j].rstrip(b"\r\n") == b"}"), None)
            if end is None:
                continue
            block = b"".join(lines[i + 1:end + 1])
            spans.extend((a + starts[i + 1], b + starts[i + 1]) for a, b in self.json_spans(block, kind))
        return spans
