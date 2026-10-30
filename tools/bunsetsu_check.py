#!/usr/bin/env python3
"""
Whether the reading of a bunsetsu (a phrasal unit: a word with the kana that follow it) can be made of the readings
of its characters.

Input:  reading <TAB> text [<TAB> ...] on stdin, one bunsetsu per line
Output: the input lines with one more column, ok or ng

Hiragana and katakana are read as they are (the reading may write katakana in either kana), and other characters
(letters, digits, marks) must stand in the reading as they are. A kanji is read with one of its readings in KANJIDIC2,
in the forms reading_check.py allows (a voiced first kana after the first character, the p sound and a voiced kana
after ん or っ, the last つ, く, ち or き made っ), and also:
- an on reading voiced after any character (会社 がいしゃ in レコード会社, 中国 ちゅうごく),
- a reading starting with a vowel or や, ゆ, よ read with n after ん (反応 はんのう, 観音 かんのん),
- a kun reading of a verb or adjective as its stem alone, when its okurigana follows (認|められる みとめられる),
- a word of JMdict or JMnedict read as a whole with one of its readings (大晦日 おおみそか, 博士 はかせ, 今日 きょう),
  voiced at its first kana after the first character.
ヶ and ケ are read が, か, こ or け. After a っ that stands for a kanji only a kana of the か, さ, た or ぱ rows
may follow; after a written っ or ッ any kana may.

The readings that a language model got wrong are found this way: 相互作用 そうごさくよう, 血清 けいせい,
来日 らいにゅう, 北京 ぺきょう.
Usage: bunsetsu_check.py KANJIDIC2_XML_GZ [JMDICT_PAIRS_TSV] < bunsetsu.tsv > checked.tsv
       (JMDICT_PAIRS_TSV: reading TAB word, one pair per line)
"""
import gzip
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reading_check import AFTER_SOKUON, P_SOUND, VOICED, hiragana, load as load_kanjidic  # noqa: E402

LIAISON = {"あ": "な", "い": "に", "う": "ぬ", "え": "ね", "お": "の", "や": "にゃ", "ゆ": "にゅ", "よ": "にょ"}
LONGEST_WORD = 12


def is_kanji(c):
    return "一" <= c <= "鿿" or "㐀" <= c <= "䶿" or c == "々" or "\U00020000" <= c <= "\U0003134f"


def load_readings(kanjidic):
    """kanji -> set of (reading, kind); the kun readings with okurigana also as their stem alone ('stem')."""
    readings = load_kanjidic(kanjidic)
    literal = None
    for line in gzip.open(kanjidic, "rt", encoding="utf-8"):
        m = re.search(r"<literal>(.)</literal>", line)
        if m:
            literal = m.group(1)
            continue
        m = re.search(r'<reading r_type="ja_kun">([^<]+)</reading>', line)
        if m and literal is not None:
            stem, _, okurigana = m.group(1).strip("-").partition(".")
            if okurigana and stem:
                readings[literal].add((stem, "stem"))
    return readings


def load_words(path):
    """word -> set of readings, for the words of JMdict and JMnedict that have a kanji."""
    words = {}
    if not path:
        return words
    with open(path, encoding="utf-8") as lines:
        for line in lines:
            columns = line.rstrip("\n").split("\t")
            if len(columns) < 2:
                continue
            reading, word = hiragana(columns[0]), columns[1]
            if 1 < len(word) <= LONGEST_WORD and any(is_kanji(c) for c in word):
                words.setdefault(word, set()).add(reading)
    return words


def forms(reading, kind, first, last, before):
    """The forms a reading of one character (or of one word) may take at its place in the bunsetsu."""
    found = {reading}
    if not first and reading:
        if kind in ("kun", "stem", "word") and reading[0] in VOICED:
            found.add(VOICED[reading[0]] + reading[1:])
        if kind == "on":
            if reading[0] in VOICED:
                found.add(VOICED[reading[0]] + reading[1:])
            if before.endswith(("ん", "っ")) and reading[0] in P_SOUND:
                found.add(P_SOUND[reading[0]] + reading[1:])
        if kind in ("on", "kun", "word") and before.endswith("ん") and reading[0] in LIAISON:
            found |= {LIAISON[reading[0]] + f[1:] for f in list(found) if f[:1] == reading[0]}
    if not last and kind != "kana":
        found |= {f[:-1] + "っ" for f in list(found) if len(f) > 1 and f[-1] in "つくちき"}
    return found


def readable(text, reading, readings, words):
    """Whether the reading is made of a reading of every character (or word) of the bunsetsu text."""
    reading = hiragana(reading)

    def char_options(i):
        c = text[i]
        if c == "々" and i > 0:
            return char_options(i - 1)
        if c in "ヶケ":
            return {("が", "kun"), ("か", "kun"), ("こ", "kun"), ("け", "kana")}
        if "ぁ" <= c <= "ゖ" or "ァ" <= c <= "ヺ" or c == "ー":
            return {(hiragana(c), "kana")}
        if c in readings:
            return readings[c]
        return {(c, "kana")}  # letters, digits and marks stand as they are

    # states: (position in the text, position in the reading, the last form, its kind)
    states = {(0, 0, "", "")}
    done = set()
    while states:
        following = set()
        for i, position, before, last_kind in states:
            if i == len(text):
                if position == len(reading):
                    return True
                continue
            steps = [(1, text_reading, kind) for text_reading, kind in char_options(i)]
            for length in range(2, min(LONGEST_WORD, len(text) - i) + 1):
                for word_reading in words.get(text[i:i + length], ()):
                    steps.append((length, word_reading, "word"))
            for length, text_reading, kind in steps:
                end = i + length
                for form in forms(text_reading, kind, i == 0, end == len(text), before):
                    if before.endswith("っ") and last_kind != "kana" and form[:1] not in AFTER_SOKUON:
                        continue
                    if form and reading.startswith(form, position):
                        state = (end, position + len(form), form, kind)
                        if state not in done:
                            done.add(state)
                            following.add(state)
        states = following
    return False


def main():
    readings = load_readings(sys.argv[1])
    words = load_words(sys.argv[2] if len(sys.argv) > 2 else None)
    for line in sys.stdin:
        columns = line.rstrip("\n").split("\t")
        if len(columns) >= 2:
            verdict = "ok" if readable(columns[1], columns[0], readings, words) else "ng"
            sys.stdout.write(line.rstrip("\n") + "\t" + verdict + "\n")


if __name__ == "__main__":
    main()
