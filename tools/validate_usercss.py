#!/usr/bin/env python3
"""Dependency-free structural validation for a scoped Stylus UserCSS file.
This is not a CSS engine or a visual regression test.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse
import re
import sys
from pathlib import Path

HEADER = re.compile(r"\A\s*/\*\s*==UserStyle==\s*([\s\S]*?)==/UserStyle==\s*\*/")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?\Z")
SCOPE = re.compile(r'(domain|url-prefix)\s*\(\s*(["\'])(.*?)\2\s*\)')
REQUIRED = ("name", "namespace", "version", "description", "author", "license", "updateURL")

def error(message):
    raise ValueError(message)

def inspect_css(body, expected):
    stack = []
    top_header = []
    blocks = []
    block_start = 0
    i = 0
    while i < len(body):
        ch = body[i]
        if body.startswith("/*", i):
            end = body.find("*/", i + 2)
            if end < 0:
                error("Unterminated CSS comment")
            if not any(x == "{" for x in stack):
                top_header.append(" ")
            i = end + 2
            continue
        if ch in "\"'":
            start = i
            i += 1
            while i < len(body):
                if body[i] == "\\":
                    i += 2
                elif body[i] == ch:
                    i += 1
                    break
                elif body[i] in "\r\n":
                    error("Unescaped newline in CSS string")
                else:
                    i += 1
            else:
                error("Unterminated CSS string")
            if not any(x == "{" for x in stack):
                top_header.append(body[start:i])
            continue
        if ch == "\\":
            if i + 1 >= len(body):
                error("Dangling CSS escape")
            if not any(x == "{" for x in stack):
                top_header.append(body[i:i+2])
            i += 2
            continue
        inside = "{" in stack
        if ch in "([{":
            if ch == "{" and not stack:
                header = "".join(top_header).strip()
                if not header.lower().startswith("@-moz-document "):
                    error("Unscoped top-level CSS block: " + header[:100])
                params = header[len("@-moz-document "):].strip()
                matches = list(SCOPE.finditer(params))
                separators = [params[:matches[0].start()]] + [params[a.end():b.start()] for a,b in zip(matches,matches[1:])] + [params[matches[-1].end():]] if matches else []
                if not matches or separators[0].strip() or separators[-1].strip() or any(s.strip() != "," for s in separators[1:-1]):
                    error("Unsupported or malformed document scope: " + params)
                for m in matches:
                    value = m.group(3).lower()
                    rule = m.group(1).lower() + ":" + value
                    if rule not in expected:
                        error("Unexpected scope: " + rule)
                    expected[rule] = True
                top_header.clear()
                block_start = i + 1
            elif not inside:
                top_header.append(ch)
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != {")":"(", "]":"[", "}":"{"}[ch]:
                error("Mismatched CSS delimiter at offset " + str(i))
            stack.pop()
            if ch == "}" and not stack:
                blocks.append(body[block_start:i])
            elif "{" not in stack:
                top_header.append(ch)
        elif not inside:
            if ch == ";" and not stack:
                error("Unexpected top-level statement outside document scope")
            top_header.append(ch)
        i += 1
    if stack:
        error("Unclosed CSS delimiter: " + stack[-1])
    if "".join(top_header).strip():
        error("Unexpected text outside document scope")
    if not blocks:
        error("No scoped CSS blocks found")
    if not all(expected.values()):
        error("Missing scopes: " + ", ".join(k for k, v in expected.items() if not v))
    return blocks

def validate(path, scopes, update_url, stable=False, paste_file=None):
    text = Path(path).read_text(encoding="utf-8-sig")
    match = HEADER.match(text)
    if not match:
        error("Missing or malformed UserCSS metadata block")
    fields = {}
    for key, value in re.findall(r"(?m)^\s*@([A-Za-z][A-Za-z0-9_-]*)[ \t]+([^\r\n]+)", match.group(1)):
        if key in REQUIRED:
            if key in fields:
                error("Duplicate metadata field @" + key)
            fields[key] = value.strip()
    for key in REQUIRED:
        if not fields.get(key):
            error("Missing metadata field @" + key)
    if not VERSION.fullmatch(fields["version"]):
        error("Expected semantic metadata version")
    if stable and not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", fields["version"]):
        error("Prerelease metadata must not replace the stable main install target")
    if fields["license"] != "GPL-3.0-only":
        error("Unexpected license")
    if fields["updateURL"] != update_url:
        error("Unexpected stable update URL")
    expected = {scope.strip().lower(): False for scope in scopes.split(",") if scope.strip()}
    if not expected:
        error("Expected document scopes must be supplied")
    blocks = inspect_css(text[match.end():], expected)
    if paste_file:
        if len(blocks) != 1:
            error("Plain CSS parity needs exactly one scoped block")
        def normal(s):
            return "\n".join(line.strip() for line in s.splitlines() if line.strip())
        if normal(blocks[0]) != normal(Path(paste_file).read_text(encoding="utf-8-sig")):
            error("Plain Stylus-paste CSS differs from canonical scoped body")
    return fields["version"], len(blocks)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stylesheet")
    p.add_argument("--scopes", required=True, help="Comma-separated domain:example.com or url-prefix:https://example.com/")
    p.add_argument("--update-url", required=True)
    p.add_argument("--stable", action="store_true")
    p.add_argument("--paste-file")
    a = p.parse_args()
    try:
        version, count = validate(a.stylesheet, a.scopes, a.update_url, a.stable, a.paste_file)
        print(f"PASS: UserCSS metadata, {count} scoped block(s), balanced delimiters, version {version}")
    except (ValueError, OSError) as exc:
        print("FAIL: " + str(exc), file=sys.stderr)
        sys.exit(1)
