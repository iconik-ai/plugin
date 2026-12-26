#!/usr/bin/env python3
"""Check a skill folder before it is published on Iconik, and pack it for publish_skill.

  python3 skill_check.py check DIR                 find problems (exit code 1 when there is an error)
  python3 skill_check.py zip DIR --out FILE.zip    the same check, then write the zip

ERROR lines stop a publish: Iconik would refuse the files, or they hold a key. WARNING lines are for you
to think about. LEFT OUT files stay in the folder but never go in the zip.
Python 3 standard library only. It reads the folder and writes the zip and nothing else: no network, and
it never runs a file it checks.
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

# Iconik's own rules. test_plugin.py runs them against the server's on the same examples.
NAME_MAX = 64
DESCRIPTION_MAX = 1024
PATH_MAX = 512
MAX_FILES = 200
MAX_TOTAL = 100 * 1024 * 1024
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
FRONTMATTER = re.compile(r"^---[ \t]*\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)")

# Never part of a skill: caches, the user's own files, and what Iconik adds by itself on delivery.
JUNK_DIRS = {"__MACOSX", "__pycache__", ".git", "node_modules", ".venv", ".pytest_cache", ".ruff_cache"}
JUNK_FILES = {".DS_Store", "Thumbs.db", ".git"}
ROOT_ONLY = {
    "ICONIK.md": "Iconik adds its own copy",
    "MEMORY.md": "it holds a person's own notes",
}
ENV_FILE = re.compile(r"^\.env(?!\.(example|sample|template)$)(\..+)?$")
DELIVERY_HEADER = re.compile(r"^> Managed by Iconik, skill `sk_[^\n]*(?:\r?\n){1,2}", re.M)

KEY = re.compile(
    r"\b(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,})|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
UNFINISHED = re.compile(r"\b(TODO|FIXME|TBD)\b")
LINE_CHECKS = [
    (
        re.compile(r"\b(password|api[_ ]?key|secret|token)\s*[:=]\s*['\"][^\s'\"<{$]{8,}['\"]", re.I),
        "looks like a password or key. Read it from the environment instead",
    ),
    (
        re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+/|[A-Z]:\\Users\\"),
        "a path in someone's home folder. It shows a name and does not exist on other computers",
    ),
    (
        re.compile(
            r"\b(?!(?:git|noreply)@)[\w.+-]+@(?!example\.|[\w.-]*\.(?:test|invalid|example)\b)[\w-]+\.[a-z]{2,}\b",
            re.I,
        ),
        "an email address. Replace a real person's data before you save it",
    ),
    (
        re.compile("[\u200b-\u200d\u2060\u180e\u202a-\u202e\u2066-\u2069]|(?!^)\ufeff"),
        "a hidden character. Iconik's safety scan reports it",
    ),
]
NAMED_FILE = re.compile(r"(?<![\w/.-])(?:references|scripts|templates|assets|evals|examples)/[\w./-]*\w\.\w+")


# --- The frontmatter: the part of YAML that a SKILL.md uses ---------------------------------------


class BadYaml(ValueError):
    pass


MAP_KEY = re.compile(r"^(\"[^\"]*\"|'[^']*'|[^\s\"'\[\]{},#&*!|>%@`][^#]*?)\s*:(?=\s|$)")
BLOCK_HEAD = re.compile(r"^([|>])(?:([+-])([1-9])?|([1-9])([+-])?)?\s*(?:#.*)?$")
# What YAML reads as something other than text, such as `name: 123` or `name: yes`.
NOT_TEXT = re.compile(
    r"^(?:yes|Yes|YES|no|No|NO|true|True|TRUE|false|False|FALSE|on|On|ON|off|Off|OFF|~|null|Null|NULL|=|"
    r"[-+]?0b[01_]+|[-+]?0x[0-9a-fA-F_]+|[-+]?0[0-7_]+|[-+]?(?:0|[1-9][0-9_]*(?::[0-5]?[0-9])*)|"
    r"[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+\.[0-9_]*|[-+]?[0-9][0-9_]*\.[0-9_]*(?:[eE][-+][0-9]+)?|"
    r"\.[0-9][0-9_]*(?:[eE][-+][0-9]+)?|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)|"
    r"\d{4}-\d\d?-\d\d?(?:(?:[Tt]|[ \t]+)\d\d?:\d\d:\d\d(?:\.\d*)?(?:[ \t]*(?:Z|[-+]\d\d?(?::\d\d)?))?)?)$"
)
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", " ": " ", '"': '"', "/": "/", "\\": "\\"}
QUOTE_IT = "put the text in quotes, or start it with >- and write it on the next lines"


def _blank(line: str) -> bool:
    return not line.strip() or line.lstrip().startswith("#")


def _dedent(lines: list[str]) -> list[str]:
    first = next(line for line in lines if not _blank(line))
    n = len(first) - len(first.lstrip(" "))
    for line in lines:
        if not _blank(line) and line[:n].strip():
            raise BadYaml(f"'{line.strip()[:40]}' is not indented like the lines before it")
    return [line[n:] for line in lines]


def _node(lines: list[str]) -> object:
    """A mapping, a list or a text that starts on its own line."""
    if all(_blank(line) for line in lines):
        return None
    lines = _dedent(lines)
    start = next(i for i, line in enumerate(lines) if not _blank(line))
    first = lines[start]
    if first == "-" or first.startswith("- "):
        return _entries(lines[start:], as_list=True)
    return _entries(lines[start:]) if MAP_KEY.match(first) else _value(first, lines[start + 1 :])


def _entries(lines: list[str], as_list: bool = False) -> object:
    out_map: dict[str, object] = {}
    out_list: list[object] = []
    i = 0
    while i < len(lines):
        line, i = lines[i], i + 1
        if _blank(line):
            continue
        if line[0] in " \t":
            raise BadYaml(f"'{line.strip()[:40]}' has spaces before it that do not belong there")
        item = line == "-" or line.startswith("- ")
        m = None if as_list else MAP_KEY.match(line)
        if item != as_list or not (as_list or m):
            raise BadYaml(f"'{line[:40]}' is not a 'key: value' line")
        rest = (line[1:] if m is None else line[m.end() :]).strip()
        more = []
        # What belongs to this key: deeper lines, and a list written at the key's own depth.
        flat_list = m is not None and (not rest or rest.startswith("#"))
        while i < len(lines) and (
            not lines[i].strip() or lines[i][0] in " \t" or (flat_list and re.match(r"-( |$)", lines[i]))
        ):
            more.append(lines[i])
            i += 1
        if m is None:
            inner = " " + line[1:]
            out_list.append(_node([inner, *more]) if MAP_KEY.match(rest) else _value(rest, more))
        else:
            out_map[m.group(1).strip("\"'")] = _value(rest, more, i < len(lines))
    return out_list if as_list else out_map


def _value(rest: str, more: list[str], follows: bool = False) -> object:
    if not rest or rest.startswith("#"):
        return _node(more)
    if rest[0] in "|>":
        return _block(rest, more, follows)
    if any("\t" in line[: len(line) - len(line.lstrip())] for line in more):
        raise BadYaml("a line starts with a tab. Use spaces")
    if rest[0] in "\"'":
        return _quoted(rest, more)
    if rest[0] in "[{":
        close = "]" if rest[0] == "[" else "}"
        lines = [re.sub(r"\s#.*", "", line).strip() for line in [rest, *more]]
        whole = " ".join(filter(None, lines))
        # Nothing may follow the bracket that closes the value, on its line or on the next ones.
        closes_here = lines[0].count(rest[0]) == lines[0].count(close) and whole != lines[0]
        if whole.count(rest[0]) != whole.count(close) or not whole.endswith(close) or closes_here:
            raise BadYaml(f"'{rest[:40]}' has brackets that do not match, or text after them")
        return [] if rest[0] == "[" else {}
    if rest[0] in ",]}#&*!%@`" or re.match(r"[-?:](\s|$)", rest):
        raise BadYaml(f"a value cannot start with '{rest[0]}': {QUOTE_IT}")
    parts, ended = [], False
    for line in [rest, *more]:
        text = line.strip()
        if ended and text:
            raise BadYaml("there is text after a # comment in the same value")
        if text.startswith("#") or re.search(r"\s#", text):
            text, ended = re.split(r"(?:^|\s+)#", text)[0], True
        if re.search(r":(\s|$)", text):
            raise BadYaml(f"'{text[:40]}' has a colon and a space inside the text: {QUOTE_IT}")
        parts.append(text)
    text = _fold(parts)
    return None if NOT_TEXT.match(text) else text


def _fold(parts: list[str]) -> str:
    """Lines become one line; an empty line becomes a line break."""
    out, breaks = parts[0], 0
    for part in parts[1:]:
        if not part:
            breaks += 1
            continue
        out += ("\n" * breaks or " ") + part
        breaks = 0
    return out


def _quoted(rest: str, more: list[str]) -> str:
    q = rest[0]
    pattern = r'"((?:[^"\\]|\\[\s\S])*)"' if q == '"' else r"'((?:[^']|'')*)'"
    whole = _fold([rest, *(line.strip() for line in more)])
    m = re.match(pattern, whole)
    ends_here = re.match(pattern, rest)
    if not m or not re.match(r"\s*$|\s+#", whole[m.end() :]) or (ends_here and not all(map(_blank, more))):
        raise BadYaml(f"a value starts with {q} but does not end with it")
    if q == "'":
        return m.group(1).replace("''", "'")

    def unescape(e: re.Match) -> str:
        code = e.group(1)
        if len(code) > 1:
            return chr(int(code[1:], 16))
        if code not in ESCAPES:
            raise BadYaml(f"\\{code} means nothing inside double quotes. Use single quotes")
        return ESCAPES[code]

    return re.sub(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|[\s\S])", unescape, m.group(1))


def _block(head: str, more: list[str], follows: bool) -> str:
    """Text after | (lines kept) or > (lines joined). follows: another key comes after it."""
    m = BLOCK_HEAD.match(head)
    if not m:
        raise BadYaml(f"nothing may follow {head[0]} on the same line")
    folded, chomp, width = m.group(1) == ">", m.group(2) or m.group(5), m.group(3) or m.group(4)
    filled = [line for line in more if line.strip(" ")]
    if not filled:
        return ""
    n = int(width) if width else len(filled[0]) - len(filled[0].lstrip(" "))
    if any(line[:n].strip(" ") for line in filled) or n == 0:
        raise BadYaml("a line of the text is not indented like the first one")
    last = max(i for i, line in enumerate(more) if line.strip(" "))
    lines, tail = [line[n:] for line in more[: last + 1]], len(more) - last - 1
    out, before, empty = "", "", 0
    for i, line in enumerate(lines):
        if not line:
            empty += 1
            continue
        if i and folded and before and before[0] not in " \t" and line[0] not in " \t":
            out += "\n" * empty or " "
        elif i:
            out += "\n" * (empty + (1 if before else 0))
        out, before, empty = out + line, line, 0
    ends = tail + follows  # line ends after the text; none when the frontmatter stops there
    return out + "\n" * (0 if chomp == "-" else ends if chomp == "+" else min(ends, 1))


def frontmatter(text: str) -> tuple[dict | None, str, str | None]:
    """(data, body, error). data is None when the file has no frontmatter."""
    text = text[1:] if text.startswith("\ufeff") else text
    m = FRONTMATTER.match(text)
    if not m:
        return None, text, None
    body = text[m.end() :]
    try:
        data = _node(re.split(r"\r?\n", m.group(1)))
    except BadYaml as exc:
        return {}, body, f"Frontmatter is not valid YAML: {exc}"
    if data is None:
        return {}, body, None
    if not isinstance(data, dict):
        return {}, body, "Frontmatter must be a YAML mapping (key: value lines)"
    return data, body, None


# --- The server's rules --------------------------------------------------------------------------


def check_skill_md(text: str) -> tuple[list[str], list[str]]:
    data, body, problem = frontmatter(text)
    if data is None:
        return ["SKILL.md must start with YAML frontmatter between --- lines, with name and description"], []
    errors, warnings = [problem] if problem else [], []
    name, description = data.get("name"), data.get("description")
    if not isinstance(name, str) or not name:
        errors.append("Frontmatter needs a name")
    else:
        if len(name) > NAME_MAX:
            errors.append(f"name must be {NAME_MAX} characters or fewer")
        if not NAME_RE.match(name):
            errors.append(
                "name may use lowercase letters, digits and single hyphens, "
                "with no hyphen at the start or end"
            )
    if not isinstance(description, str) or not description.strip():
        errors.append("Frontmatter needs a description")
    elif len(description) > DESCRIPTION_MAX:
        errors.append(f"description must be {DESCRIPTION_MAX} characters or fewer")
    for key in data:
        if key not in ALLOWED:
            warnings.append(
                f'Unknown frontmatter key "{key}": some agents reject it. Move it under metadata.'
            )
    if "allowed-tools" in data and not isinstance(data["allowed-tools"], (str, list)):
        warnings.append("allowed-tools should be a string or a list")
    if not body.strip():
        warnings.append("SKILL.md has no instructions after the frontmatter")
    return errors, warnings


def path_error(path: str) -> str | None:
    if not path:
        return "Empty file path"
    if len(path) > PATH_MAX:
        return "File path too long"
    if "\\" in path:
        return f"File path uses a backslash: {path}"
    if path.startswith("/") or re.match(r"^[a-zA-Z]:", path):
        return f"Absolute path not allowed: {path}"
    if re.search(r"[\x00-\x1f\x7f]", path):
        return f"File path has control characters: {path!r}"
    parts = path.split("/")
    if "" in parts[1:-1]:
        return f"Empty segment in path: {path}"
    if ".." in parts:
        return f"Path escapes the folder: {path}"
    if ".git" in parts:
        return f".git folders are not allowed: {path}"
    return None if any(p not in ("", ".") for p in parts) else f"Empty file path: {path}"


def server_rules(files: dict[str, bytes]) -> tuple[list[str], list[str]]:
    """(errors, warnings) that Iconik itself gives for these files."""
    errors = [e for e in map(path_error, files) if e]
    if sum(map(len, files.values())) > MAX_TOTAL:
        errors.append("The skill is larger than 100 MB in total")
    if len(files) > MAX_FILES:
        errors.append(f"Too many files ({len(files)}); the limit is {MAX_FILES}")
    if "SKILL.md" not in files:
        return [*errors, "SKILL.md is required at the root of the skill"], []
    more, warnings = check_skill_md(files["SKILL.md"].decode("utf-8", errors="replace"))
    return errors + more, warnings


# --- What a careful person would also look at ----------------------------------------------------


def left_out(path: str) -> str | None:
    """Why this file does not belong in the skill, or None."""
    *folders, base = path.split("/")
    if base in JUNK_FILES or base.endswith((".pyc", ".pyo")) or JUNK_DIRS.intersection(folders):
        return "not part of the skill"
    if ENV_FILE.match(base):
        return "it holds the user's own keys. Name the variables in SKILL.md instead"
    return ROOT_ONLY.get(path)


def collect(folder: Path) -> tuple[dict[str, bytes], list[str]]:
    """The files that go in the skill, and a line for each one that does not."""
    files, out = {}, []
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_symlink():
            out.append(f"{name}: a link to another place. Copy the real file in")
            continue
        if not path.is_file():
            continue
        if why := left_out(name):
            # One line for a whole cache folder.
            junk = next((i for i, part in enumerate(name.split("/")) if part in JUNK_DIRS), None)
            shown = name if junk is None else "/".join(name.split("/")[: junk + 1]) + "/"
            if f"{shown}: {why}" not in out:
                out.append(f"{shown}: {why}")
            continue
        files[name] = path.read_bytes()
    if "SKILL.md" in files:
        text = files["SKILL.md"].decode("utf-8", errors="replace")
        if DELIVERY_HEADER.search(text):
            files["SKILL.md"] = DELIVERY_HEADER.sub("", text, count=1).encode()
            out.append('SKILL.md: the "Managed by Iconik" line. Iconik adds it again, with the new version')
    return files, out


def as_text(data: bytes) -> str | None:
    try:
        return None if b"\0" in data[:8192] else data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def advice(files: dict[str, bytes]) -> tuple[list[str], list[str]]:
    """(errors, warnings) about leftovers and broken links between the files."""
    errors, warnings = [], []
    texts = {name: text for name, data in files.items() if (text := as_text(data)) is not None}
    for name, text in texts.items():
        lines = text.splitlines()
        for n, line in enumerate(lines, 1):
            if KEY.search(line):
                errors.append(f"{name}:{n}: holds a key. Remove it, and tell the user to replace that key")
        unfinished = [] if name.startswith("scripts/") else [(UNFINISHED, "still to fill in")]
        for pattern, why in unfinished + LINE_CHECKS:
            hits = [n for n, line in enumerate(lines, 1) if pattern.search(line)]
            if hits:
                also = f" (and {len(hits) - 1} more lines)" if len(hits) > 1 else ""
                warnings.append(f"{name}:{hits[0]}: {why}{also}")

    skill = texts.get("SKILL.md", "")
    data, body, _ = frontmatter(skill)
    raw = FRONTMATTER.match(skill)
    plain = raw and re.search(r"^description:[ \t]+[^\s\"'>|].*(?:\n[ \t]+.*)*", raw.group(1), re.M)
    if plain and (cut := re.search(r"\s#.*", plain.group(0))):
        errors.append(f"SKILL.md: agents never see '{cut.group(0).strip()[:40]}' in the description, because")
        errors[-1] += f" YAML drops what follows ' #': {QUOTE_IT}"
    description = (data or {}).get("description")
    if isinstance(description, str) and not re.search(
        r"\b(when|whenever|use (it |this )?(for|to|on))\b", description, re.I
    ):
        warnings.append("SKILL.md: the description does not say when to use the skill, so agents may miss it")
    if body.count("\n") > 500:
        warnings.append("SKILL.md: over 500 lines. Move details to references/")
    for missing in sorted({f for f in NAMED_FILE.findall(body) if f not in files}):
        warnings.append(f"SKILL.md names {missing}, but the file does not exist")
    for name in sorted(files):
        base = name.rpartition("/")[2]
        if name.startswith(("references/", "scripts/")) and base != "__init__.py":
            stem = base.rpartition(".")[0] or base
            used = any(
                base in text or (other.startswith("scripts/") and re.search(rf"\b{re.escape(stem)}\b", text))
                for other, text in texts.items()
                if other != name
            )
            if not used:
                warnings.append(f"{name}: no other file names it, so no agent will open or run it")
    if not any(name.startswith("evals/") for name in files):
        warnings.append("evals/ is missing. Keep a few real examples there as test cases")
    return errors, warnings


def report(folder: Path) -> tuple[dict[str, bytes], bool]:
    if not folder.is_dir():
        sys.exit(f"skill_check: {folder} is not a folder. Pass the folder that holds SKILL.md.")
    files, out = collect(folder)
    errors, warnings = server_rules(files)
    more_errors, more_warnings = advice(files)
    errors, warnings = errors + more_errors, warnings + more_warnings
    for label, lines in (("ERROR   ", errors), ("WARNING ", warnings), ("LEFT OUT", out)):
        for line in lines:
            print(f"{label} {line}")
    size = sum(map(len, files.values())) / 1024
    print(
        f"{len(errors)} errors, {len(warnings)} warnings, {len(files)} files, {size:.1f} KB. "
        + ("Fix the errors first." if errors else "The files are fine. Iconik scans them when you publish.")
    )
    return files, not errors


def write_zip(files: dict[str, bytes], out: Path) -> None:
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files, key=lambda n: (n != "SKILL.md", n)):
            z.writestr(name, files[name])


def main() -> None:
    parser = argparse.ArgumentParser(description="Check a skill folder, and pack it for publish_skill.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "zip"):
        p = sub.add_parser(name)
        p.add_argument("dir", type=Path)
        if name == "zip":
            p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "zip":
        out = args.out.resolve()
        if args.dir.resolve() in out.parents:
            sys.exit("skill_check: write the zip outside the skill's folder.")
        if out.exists() and not zipfile.is_zipfile(out):
            sys.exit(f"skill_check: {out} exists and is not a zip. Choose another name.")
    files, ok = report(args.dir)
    if not ok:
        sys.exit(1)
    if args.command == "zip":
        out.parent.mkdir(parents=True, exist_ok=True)
        write_zip(files, out)
        print(f"Wrote {out}")


if __name__ == "__main__":
    main()
