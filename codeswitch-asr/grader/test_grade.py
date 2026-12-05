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
