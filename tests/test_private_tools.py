import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pairs2private = load("pairs2private")
anthy_merge = load("anthy_merge")


class Pairs2Private(unittest.TestCase):
    def convert(self, text, tag="JNM", longest=16):
        return [l for l, _ in pairs2private.convert(text.splitlines(), tag, 1, longest)]

    def test_a_name_becomes_a_line_of_the_private_dictionary(self):
        self.assertEqual(self.convert("ゆいかわ\t唯川"), ["ゆいかわ #JNM*1 唯川"])

    def test_the_tag_and_the_frequency_are_written(self):
        out = [l for l, _ in pairs2private.convert(["みなみありま\t南有馬"], "CN", 3, 16)]
        self.assertEqual(out, ["みなみありま #CN*3 南有馬"])

    def test_full_width_letters_brackets_spaces_and_symbols_are_left_out(self):
        text = "えすえふぶんこ\tＳＦ文庫\nえぬいーしー\tＮＥＣ　トーキン(株)\nえー\tA社\nさん\t山田様!\nあい\t愛・子\n"
        self.assertEqual(self.convert(text), ["あい #JNM*1 愛・子"])

    def test_katakana_with_the_prolonged_mark_and_iteration_marks_are_kept(self):
        self.assertEqual(self.convert("あーさー\tアーサー\nひとびと\t人々"),
                         ["あーさー #JNM*1 アーサー", "ひとびと #JNM*1 人々"])

    def test_a_word_equal_to_its_reading_and_a_too_long_word_are_left_out(self):
        self.assertEqual(self.convert("ゆき\tゆき\nながい\t" + "漢" * 17), [])

    def test_a_word_that_ends_in_a_hiragana_is_left_out_only_when_asked(self):
        text = "そらす\t夏空す\nことにより\t香都により\nさくら\t佐久良\nつくばし\tつくば市\n"
        self.assertEqual(len(self.convert(text)), 4)
        out = [l for l, _ in pairs2private.convert(text.splitlines(), "CN", 1, 16, True)]
        self.assertEqual(out, ["さくら #CN*1 佐久良", "つくばし #CN*1 つくば市"])

    def test_a_word_with_a_short_reading_is_left_out_only_when_asked(self):
        text = "せん\t亘\nゆう\t悠\nさくら\t佐久良\n"
        self.assertEqual(len(self.convert(text)), 3)
        out = [l for l, _ in pairs2private.convert(text.splitlines(), "JNM", 1, 16, False, 3)]
        self.assertEqual(out, ["さくら #JNM*1 佐久良"])

    def test_lines_without_a_word_are_left_out(self):
        self.assertEqual(self.convert("ゆき\n\t唯川"), [])


class AnthyMerge(unittest.TestCase):
    def test_new_pairs_are_added_and_old_ones_are_not_doubled(self):
        old = ["あい #T00*1 愛", "うみ #T00*1 海"]
        lines, added = anthy_merge.merge(old, ["あい #JNM*1 愛", "あい #JNM*1 亜衣", "かわ #CN*1 川"])
        self.assertEqual(added, 2)
        self.assertEqual(sorted(l.split(" ", 2)[2] for l in lines), sorted(["愛", "海", "亜衣", "川"]))

    def test_the_result_is_sorted_by_reading_and_old_lines_of_a_reading_come_first(self):
        old = ["かわ #T00*1 川", "あい #T00*1 愛"]
        lines, _ = anthy_merge.merge(old, ["かわ #CN*1 河", "いと #T00*1 糸"])
        self.assertEqual([l.split(" ", 1)[0] for l in lines], ["あい", "いと", "かわ", "かわ"])
        self.assertEqual([l.split(" ", 2)[2] for l in lines if l.startswith("かわ")], ["川", "河"])

    def test_a_pair_is_the_reading_and_the_word_whatever_the_tag(self):
        lines, added = anthy_merge.merge(["あい #T00*1 愛"], ["あい #JNM*1 愛"])
        self.assertEqual(added, 0)
        self.assertEqual(lines, ["あい #T00*1 愛"])

    def test_a_word_with_a_space_in_it_is_one_word(self):
        lines, added = anthy_merge.merge([], ["あい #T00*1 A B"])
        self.assertEqual((lines, added), (["あい #T00*1 A B"], 1))


if __name__ == "__main__":
    unittest.main()
