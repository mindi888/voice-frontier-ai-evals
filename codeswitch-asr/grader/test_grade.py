"""Checks that the grader scores right, wrong and differently-formatted answers as intended.

Run: python3 grader/test_grade.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from grade import grade  # noqa: E402

GOLD = {
    "text": "你的订单号是 K7Q-29B, 请在 Friday 之前 confirm.",
    "critical_spans": ["K7Q-29B", "Friday", "confirm"],
}
NUM_GOLD = {"text": "我要 three 份, 不是三十份.", "critical_spans": ["three份|3份", "不是三十份|不是30份"]}

cases = [
    ("exact copy", GOLD, "你的订单号是 K7Q-29B, 请在 Friday 之前 confirm.", 1.0),
    ("different punctuation and spacing", GOLD, "你的订单号是K7Q 29B，请在friday之前Confirm。", 1.0),
    ("full-width letters", GOLD, "你的订单号是Ｋ７Ｑ－２９Ｂ，请在Ｆｒｉｄａｙ之前confirm", 1.0),
    ("one letter wrong in the code", GOLD, "你的订单号是 K7P-29B, 请在 Friday 之前 confirm.", 2 / 3),
    ("English translated to Chinese", GOLD, "你的订单号是 K7Q-29B, 请在周五之前确认.", 1 / 3),
    ("empty answer", GOLD, "", 0.0),
    ("number as a digit is accepted", NUM_GOLD, "我要3份，不是30份。", 1.0),
    ("three heard as thirty", NUM_GOLD, "我要三十份, 不是三十份.", 0.5),
]

def one(text, span, nouns=None):
    return {"text": text, "critical_spans": [span], "pinyin_nouns": nouns or {}}


cases += [
    ("digits for English number words", one("fifteen people", "fifteen people"), "15 people", 1.0),
    ("digits for Chinese numbers", one("我要三份", "三份"), "我要3份", 1.0),
    ("fourteen hundred as 1,400", one("fourteen hundred dollars", "fourteen hundred"), "1,400 dollars", 1.0),
    ("English number translated", one("不是thirty", "不是thirty"), "不是三十", 0.0),
    ("translation not let through by a digit alternative", one("不是thirty", "不是thirty|不是30"), "不是三十", 0.0),
    ("digit alternative still accepts digits", one("不是thirty", "不是thirty|不是30"), "不是30", 1.0),
    ("Chinese number translated", one("我要三份", "三份"), "我要 three 份", 0.0),
    ("partial number", one("room 402", "402"), "room 4021", 0.0),
    ("partial word", one("please confirm", "confirm"), "please confirmed", 0.0),
    ("noun in pinyin", one("去海底捞", "海底捞", {"海底捞": "hai di lao"}), "去 Haidilao", 1.0),
    ("noun in pinyin with tones", one("the 乐队", "乐队", {"乐队": "yue dui"}), "the Yuè Duì", 1.0),
    ("misspelled pinyin", one("去法拉盛", "法拉盛", {"法拉盛": "fa la sheng"}), "去 Falashan", 0.0),
    ("pinyin for a non-noun", one("下午见", "下午见"), "xiawu jian", 0.0),
    ("thousand then hundred in words", one("rent is 1450", "1450"), "rent is one thousand four hundred fifty", 1.0),
    ("code said as a cardinal", one("code 8315", "8315"), "code eight thousand three hundred fifteen", 1.0),
    ("year-style number", one("rent is 1450", "1450"), "rent is fourteen fifty", 1.0),
    ("oh for zero", one("extension 2706", "2706"), "extension two seven oh six", 1.0),
    ("yao for one in a phone number", one("号码是13807214596", "13807214596"), "号码是幺三八零七二幺四五九六", 1.0),
    ("a wrong digit in a long number", one("号码是13807214596", "13807214596"), "号码是13807214569", 0.0),
    ("email is not turned into a name", one("张伟 zhang.wei@cornell.edu", "zhang.wei@cornell.edu", {"张伟": "zhang wei"}), "张伟 zhang.wei@cornell.edu", 1.0),
]

failed = 0
for name, gold, hyp, expected in cases:
    got = grade(hyp, gold)
    ok = abs(got["reward"] - round(expected, 4)) < 1e-3
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}: reward={got['reward']} mer={got['mer']} "
          f"switch={got['switch_point_acc']} (expected reward {expected:.3f})")

perfect = grade(GOLD["text"], GOLD)
assert perfect["mer"] == 0 and perfect["switch_point_acc"] == 1.0, perfect
translated = grade("你的订单号是 K7Q-29B, 请在周五之前确认.", GOLD)
assert translated["switch_point_acc"] < 1.0 and translated["mer"] > 0, translated

print("all passed" if not failed else f"{failed} failed")
sys.exit(1 if failed else 0)
