#!/usr/bin/env python3
"""
Put new lines into an Anthy private dictionary file: the pairs (reading, word) that are in it already are kept as they
are, new pairs are added, and the file is written whole, sorted by reading.

Usage: anthy_merge.py ~/.anthy/private_words_default lines.txt [more.txt ...] --output NEW_FILE

Anthy looks a reading up by a binary search, so the lines must be in the order of the readings (code points); lines
added at the end are not found. `anthy-dic-tool --load` replaces the dictionary and rewrites the file for every word,
which takes minutes for a few thousand words. This reads the file, adds, sorts (the lines of one reading keep their
order, the old ones first) and writes it with mode 600. It does not touch the existing file: give --output, check it,
and put it in place yourself.
"""
import argparse
import os
import sys


def pair_of(line):
    parts = line.split(" ", 2)
    return (parts[0], parts[2]) if len(parts) == 3 else None


def merge(old_lines, *new_lists):
    """The old lines and the new ones that are not in them (by reading and word), sorted by reading; and the count added."""
    lines = [l for l in old_lines if l]
    seen = {pair_of(l) for l in lines}
    added = 0
    for new in new_lists:
        for l in new:
            if not l:
                continue
            key = pair_of(l)
            if key is None or key in seen:
                continue
            seen.add(key)
            lines.append(l)
            added += 1
    lines.sort(key=lambda l: l.split(" ", 1)[0])  # stable
    return lines, added


def read_lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dictionary")
    p.add_argument("new", nargs="+")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    if os.path.abspath(a.output) == os.path.abspath(a.dictionary):
        sys.exit("anthy_merge: --output must not be the dictionary itself")
    lines, added = merge(read_lines(a.dictionary), *[read_lines(n) for n in a.new])
    fd = os.open(a.output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(lines)} lines, {added} added", file=sys.stderr)


if __name__ == "__main__":
    main()
