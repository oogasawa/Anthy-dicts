#!/usr/bin/env python3
"""
Turn "reading TAB word" lines into lines of the Anthy private dictionary file, leaving out the words that do not
suit a conversion candidate.

Usage: pairs2private.py --tag JNM [--frequency 1] [--longest 16] [--reject-kana-tail] [--shortest-reading 3] < pairs.tsv > lines.txt
       pairs2private.py --tag T00 ...

--tag is the word type of Anthy's private dictionary (/usr/share/anthy/typetab): T00 is a noun that takes な, さ, する
and a case particle; JNM a person's name; CN a place name. The output is "reading #TAG*frequency word", the form in
~/.anthy/private_words_default, one word to a line; put it into that file with anthy_merge.py.

A word is kept when it is made of kanji, hiragana, katakana, the prolonged sound mark (ー), the middle dot (・) and the
iteration marks (々, ヶ), is not longer than --longest characters, and is not the reading itself. That leaves out full-width
Latin letters and digits (ＳＦ文庫), brackets and the (株) of company names, spaces and symbols.

--reject-kana-tail also leaves out the words that end in a hiragana. For the names of people and places and for proper
nouns it removes what is not a name: SKK dictionaries of names hold forms such as 夏空す, 外山だし and 香都により, which are
not words, and they would stand among the candidates of everyday readings (そらす, とびだし, ことにより).

--shortest-reading N leaves out the words whose reading has fewer than N characters. Anthy makes a candidate of a
reading out of a word for the first part of the reading and the rest of the reading as it is, so a name with a reading of
two kana (亘 for せん) turns up as 亘かい among the candidates of せんかい, and so do hundreds of such names.
"""
import argparse
import re
import sys

OK_WORD = re.compile(r"^[ぁ-ゖァ-ヺー・一-鿿々ヶ㐀-䶿]+$")


HIRAGANA = re.compile(r"[\u3041-\u3096]")


def suits(reading, word, longest, reject_kana_tail=False, shortest_reading=1):
    if not word or word == reading or len(word) > longest or len(reading) < shortest_reading:
        return False
    if OK_WORD.match(word) is None:
        return False
    return not (reject_kana_tail and HIRAGANA.match(word[-1]))


def convert(lines, tag, frequency, longest, reject_kana_tail=False, shortest_reading=1):
    """Yields (line, kept): the output line for each input pair that suits, and the number of pairs left out."""
    left_out = 0
    for raw in lines:
        parts = raw.rstrip("\n").split("\t")
        if len(parts) < 2 or not parts[0]:
            left_out += 1
            continue
        reading, word = parts[0], parts[1]
        if suits(reading, word, longest, reject_kana_tail, shortest_reading):
            yield f"{reading} #{tag}*{frequency} {word}", left_out
        else:
            left_out += 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tag", required=True, help="the word type: T00, JNM, CN, ...")
    p.add_argument("--frequency", type=int, default=1)
    p.add_argument("--longest", type=int, default=16, help="the most characters of a word")
    p.add_argument("--reject-kana-tail", action="store_true", help="leave out the words that end in a hiragana")
    p.add_argument("--shortest-reading", type=int, default=1, help="leave out the words whose reading is shorter")
    a = p.parse_args()
    kept = 0
    for line, _ in convert(sys.stdin, a.tag, a.frequency, a.longest, a.reject_kana_tail, a.shortest_reading):
        print(line)
        kept += 1
    print(f"{kept} lines", file=sys.stderr)


if __name__ == "__main__":
    main()
