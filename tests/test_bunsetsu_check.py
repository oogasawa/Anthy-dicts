"""Tests of bunsetsu_check.readable with KANJIDIC2 and the JMdict pairs, which are not in this repository: set
KANJIDIC2 and JMDICT_PAIRS to their paths (the test is skipped without them). The wrong readings are ones a language
model wrote for the training data of fcitx5-slm-ime."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from bunsetsu_check import load_readings, load_words, readable

KANJIDIC2 = os.environ.get("KANJIDIC2")
JMDICT_PAIRS = os.environ.get("JMDICT_PAIRS")


@unittest.skipUnless(KANJIDIC2 and JMDICT_PAIRS, "set KANJIDIC2 and JMDICT_PAIRS")
class ReadableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readings = load_readings(KANJIDIC2)
        cls.words = load_words(JMDICT_PAIRS)

    def check(self, text, reading):
        return readable(text, reading, self.readings, self.words)

    def test_right_readings(self):
        for text, reading in [
            ("事件が", "じけんが"), ("認められている", "みとめられている"), ("学校", "がっこう"),
            ("レコード会社を", "レコードがいしゃを"), ("中国共産党では", "ちゅうごくきょうさんとうでは"),
            ("この反応は", "このはんのうは"), ("大晦日から", "おおみそかから"), ("オーキド博士から", "オーキドはかせから"),
            ("ポケモン図鑑を", "ポケモンずかんを"), ("ポケモン図鑑を", "ぽけもんずかんを"), ("ホイッグ党に", "ホイッグとうに"),
            ("経済規模を", "けいざいきぼを"), ("細胞質の", "さいぼうしつの"), ("今日は", "きょうは"),
            ("霞ケ関", "かすみがせき"), ("人々", "ひとびと"), ("発表した", "はっぴょうした"),
            ("Trebuchet MS など", "Trebuchet MS など"), ("2020年に", "2020ねんに"),
        ]:
            self.assertTrue(self.check(text, reading), text + " " + reading)

    def test_wrong_readings(self):
        for text, reading in [
            ("相互作用することが", "そうごさくすることが"), ("血清中の", "けいせいちゅうの"), ("演説に", "えんぜきに"),
            ("来日して", "らいにゅうして"), ("北京と", "ぺきょうと"), ("明示されていない", "めいじていない"),
            ("作品には", "さくひんにわ"), ("山岳個人", "さんがきんじょ"), ("入手した", "にゅうしゅつした"),
            ("提示して", "ていして"), ("課税から", "かせいから"), ("連番に", "れんぱんに"),
            ("民主的な", "みんてきな"), ("全盛時代に", "ぜんせいたいに"), ("主電動機の", "しゅどうでんきの"),
        ]:
            self.assertFalse(self.check(text, reading), text + " " + reading)


if __name__ == "__main__":
    unittest.main()
