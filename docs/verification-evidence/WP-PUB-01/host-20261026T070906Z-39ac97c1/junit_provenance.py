"""Narrow, pre-credential provenance for the classified JUnit testcase names.

Never learns public values from XML. Only the reference substring of an exact
source-pinned (classname, name) pair gets spans, never the entire name/document.
"""
import hashlib
import re
import xml.parsers.expat as expat

from secret_detector import REDACTION, redact_secret_bytes


class JUnitProvenance:
    def __init__(self, candidate, manifest, reference):
        if reference.get("schema") != "junit-public-reference-v1":
            raise ValueError("JUNIT_REFERENCE_SCHEMA_MISMATCH")
        for relative, digest in reference["sources"].items():
            path = candidate / relative
            if (any(p.is_symlink() or p.is_junction() for p in [path, *path.parents])
                    or manifest["files"][relative]["sha256"] != digest
                    or hashlib.sha256(path.read_bytes()).hexdigest() != digest):
                raise ValueError("JUNIT_REFERENCE_SOURCE_MISMATCH")
        self.cases = {}
        for item in reference["cases"]:
            key = (item["classname"], item["name"])
            token = item["public_reference"]
            if (key in self.cases or not token or not token.isascii()
                    or any(c in token for c in '&<>"\'[]')
                    or item["name"].count(token) != 1
                    or "[" + token not in item["name"]):
                raise ValueError("JUNIT_REFERENCE_CASE_INVALID")
            self.cases[key] = token.encode("ascii")

    def spans(self, raw):
        """Validate the complete XML first, then return byte-exact reference spans.

        DTDs/entities/namespaces, alternate encodings and ambiguous duplicates
        cannot acquire provenance. Parser errors never include raw input in logs.
        """
        raw.decode("utf-8")
        if b"\x00" in raw:
            raise ValueError("UNSUPPORTED_JUNIT_ENCODING")
        parser = expat.ParserCreate(encoding="UTF-8", namespace_separator="}")
        spans, stack, seen = [], [], set()
        duplicate = False

        def reject(*_):
            raise ValueError("UNSUPPORTED_JUNIT_XML")

        def declaration(version, encoding, standalone):
            if version != "1.0" or encoding and encoding.upper() not in {"UTF-8", "US-ASCII"}:
                reject()

        def start(name, attrs):
            nonlocal duplicate
            parent = tuple(stack)
            stack.append(name)
            if name != "testcase" or parent != ("testsuites", "testsuite"):
                return
            key = (attrs.get("classname"), attrs.get("name"))
            if key in seen:
                duplicate = True
            seen.add(key)
            token = self.cases.get(key)
            if token is None:
                return
            # Expat validates attributes; this lexer locates their original bytes.
            # Quotes may contain '>'; never use a simple find('>') tag boundary.
            tag = re.match(rb'<testcase(?:\s+[^\s=/>]+\s*=\s*(?:"[^"]*"|\x27[^\x27]*\x27))*\s*/?>',
                           raw[parser.CurrentByteIndex:])
            if tag is None:
                return
            for match in re.finditer(rb'\s+([^\s=/>]+)\s*=\s*(["\x27])(.*?)\2', tag[0], re.S):
                if match[1] == b"name" and match[3] == key[1].encode("ascii"):
                    left = parser.CurrentByteIndex + match.start(3) + match[3].index(token)
                    spans.append((left, left + len(token)))

        parser.StartElementHandler = start
        parser.EndElementHandler = lambda _: stack.pop()
        parser.XmlDeclHandler = declaration
        parser.StartDoctypeDeclHandler = reject
        parser.EntityDeclHandler = reject
        parser.ExternalEntityRefHandler = reject
        parser.ProcessingInstructionHandler = reject
        parser.Parse(raw, True)
        return [] if duplicate else spans


def redact_junit_bytes(raw, secrets, urls=(), provenance=None):
    """Preserve raw XML on safe collisions; scan entity-decoded disclosures too.

    Invalid/unsupported XML or an encoded disclosure is withheld as a whole.
    No reconstruction/serialization of safe evidence, and no credential-bearing
    parser diagnostic is returned. An uninitialized provenance grants no spans.
    """
    try:
        if provenance is None:
            provenance = object.__new__(JUnitProvenance)
            provenance.cases = {}
        spans = provenance.spans(raw)
        stored, violation = redact_secret_bytes(raw, secrets, urls, extra_spans=spans)
        entities = list(re.finditer(rb'&(?:amp|lt|gt|apos|quot|#[0-9]+|#x[0-9A-Fa-f]+);', raw))
        if entities:
            pieces, changes, offset = [], [], 0
            named = {b"amp": b"&", b"lt": b"<", b"gt": b">", b"apos": b"'", b"quot": b'"'}
            for match in entities:
                value = match[0][1:-1]
                decoded = (named[value] if not value.startswith(b"#") else
                           chr(int(value[2:], 16) if value.startswith(b"#x") else int(value[1:])).encode("utf-8"))
                pieces.extend((raw[offset:match.start()], decoded))
                changes.append((match.end(), len(decoded) - len(match[0])))
                offset = match.end()
            pieces.append(raw[offset:])
            decoded_raw = b"".join(pieces)
            def shifted(position):
                return position + sum(delta for end, delta in changes if end <= position)
            decoded_spans = [(shifted(left), shifted(right)) for left, right in spans]
            _, decoded_violation = redact_secret_bytes(decoded_raw, secrets, urls, extra_spans=decoded_spans)
            if decoded_violation:
                return REDACTION, True
        return stored, violation
    except (ValueError, UnicodeError, expat.ExpatError, IndexError, OverflowError):
        return REDACTION, True
