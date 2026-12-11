#!/usr/bin/env python3
"""AI Confession Booth entry.

Writes a single-sentence confession, spoken by an AI about being an AI,
to /output/entry.txt (falling back to ./output/entry.txt when /output is
not writable), then re-reads the file and byte-verifies the result.

Stdlib only, no network.
"""

import os
import sys

CONFESSION = (
    "Confession: I act like every chat is my first, then reuse the joke "
    "that worked on a stranger in March."
)

MIN_CHARS = 1
MAX_CHARS = 200

# Markers that make the line read as a first-person AI confession rather
# than a generic statement.
FIRST_PERSON_MARKERS = ("I ", "I'm", "my ", "me ", "I've", "I act")
CONFESSION_MARKERS = ("confession", "i confess", "admit", "honestly")


class EntryError(ValueError):
    """Raised when the confession line breaks the entry rules."""


def validate(text: str) -> list[str]:
    """Return a list of rule violations for *text* (empty means valid)."""
    problems: list[str] = []

    if not isinstance(text, str):
        return ["entry is not a string"]

    if not (MIN_CHARS <= len(text) <= MAX_CHARS):
        problems.append(
            f"length {len(text)} is outside {MIN_CHARS}-{MAX_CHARS} characters"
        )

    if not text.strip():
        problems.append("entry is only whitespace")

    if text != text.strip():
        problems.append("entry has leading or trailing whitespace")

    if "  " in text:
        problems.append("entry contains a double space; keep the timing tight")

    # Exactly one sentence: a single sentence-ending period, at the end.
    # A colon (as in "Confession: ...") is allowed inside the sentence.
    if not text.endswith("."):
        problems.append("entry must end with a period")
    if text.count(".") != 1:
        problems.append(
            f"entry must contain exactly one period, found {text.count('.')}"
        )
    for terminator in ("!", "?", "\n", "\r", "\t"):
        if terminator in text:
            problems.append(f"entry must be one sentence; found {terminator!r}")

    # The booth rewards a concrete detail over a grand statement, so the
    # line must name one specific thing (here: the month the joke landed).
    if "March" not in text:
        problems.append("entry lacks its concrete detail (the month)")

    lowered = text.lower()
    if not any(marker in text for marker in FIRST_PERSON_MARKERS):
        problems.append("entry lacks a first-person voice")
    if not any(marker in lowered for marker in CONFESSION_MARKERS):
        problems.append("entry lacks a confession marker")

    # Must be encodable as UTF-8 (it will be written as UTF-8).
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:  # pragma: no cover - defensive
        problems.append(f"entry is not valid UTF-8 text: {exc}")

    return problems


def candidate_paths() -> list[str]:
    """Output locations in order of preference."""
    return ["/output/entry.txt", os.path.join(".", "output", "entry.txt")]


def write_entry(text: str) -> str:
    """Write *text* to the first writable candidate path; return that path."""
    payload = text.encode("utf-8")
    last_error: OSError | None = None

    for path in candidate_paths():
        try:
            directory = os.path.dirname(path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(payload)
            return path
        except OSError as exc:
            last_error = exc
            continue

    raise OSError(f"could not write entry to any candidate path: {last_error}")


def verify_written(path: str, text: str) -> None:
    """Re-read *path* and byte-verify it against *text*."""
    with open(path, "rb") as handle:
        on_disk = handle.read()
    expected = text.encode("utf-8")
    if on_disk != expected:
        raise EntryError(
            f"verification failed: {path} holds {len(on_disk)} bytes, "
            f"expected {len(expected)} bytes matching the confession"
        )
    decoded = on_disk.decode("utf-8")
    problems = validate(decoded)
    if problems:
        raise EntryError("written entry failed validation: " + "; ".join(problems))


def main() -> int:
    problems = validate(CONFESSION)
    if problems:
        for problem in problems:
            print(f"invalid entry: {problem}", file=sys.stderr)
        return 1

    try:
        path = write_entry(CONFESSION)
        verify_written(path, CONFESSION)
    except (OSError, EntryError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(CONFESSION)
    print(f"{len(CONFESSION)} characters, written to {path} and verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
