"""The number sentences for the text-to-speech number test, written as a factor table.

Every sentence varies one thing at a time:
  type   what kind of number (see TYPES)
  item   two different numbers per type (a, b), so one odd number can't decide a type
  frame  the language around the number:
           en     all English                         (control)
           zh     all Chinese                         (control)
           mixzh  Chinese sentence with English words  (code-switched)
           mixen  English sentence with Chinese words  (code-switched)
  form   how the number is written in the script:
           digits  as digits, e.g. 8315 (item a and b)
           words   spelled out in the sentence's main language, e.g. eight three one five /
                   八三一五 (item a only). Same sentence as digits, so the pair shows whether the
                   problem is turning digits into words (text normalization) or saying them.

The critical spans are the numbers' values. The grader accepts the value said in either
language (8315 = eight three one five = 八三一五 = eight thousand three hundred fifteen),
so a voice is not marked wrong for choosing English or Chinese digits.

Run: python3 sentences.py   -> numbers.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "codeswitch-asr" / "grader"))
from grade import grade  # noqa: E402

FRAMES = ("en", "zh", "mixzh", "mixen")

TYPES = {
    "single": "one short number (a quantity)",
    "multi": "three short numbers in one sentence",
    "cardinal": "a four-digit amount (1,450)",
    "digits4": "a four-digit number read digit by digit (8315)",
    "digits10": "a 10-11 digit phone number",
    "alnum6": "a 6-character letter+digit code (K7Q29B)",
    "alnum10": "a 10-12 character letter+digit code (HX7Q2958LB)",
}

# type -> item -> {"spans": [...], frame: text with {0}, {1}, ... for the numbers,
#                  "digits": [...], "words": {frame: [...]}} (words only for item a)
SENTENCES = {
    "single": {
        "a": {"spans": ["3"],
              "en": "Please bring {0} chairs to the meeting room.",
              "zh": "请搬{0}把椅子到会议室。",
              "mixzh": "请搬{0}把椅子到 meeting room。",
              "mixen": "Please bring {0} chairs to 会议室。",
              "digits": ["3"],
              "words": {"en": ["three"], "zh": ["三"], "mixzh": ["三"], "mixen": ["three"]}},
        "b": {"spans": ["7"],
              "en": "The bus comes every {0} minutes.",
              "zh": "公交车每{0}分钟来一班。",
              "mixzh": "这个 bus 每{0}分钟来一班。",
              "mixen": "The 公交车 comes every {0} minutes.",
              "digits": ["7"]},
    },
    "multi": {
        "a": {"spans": ["3", "5", "2"],
              "en": "I need {0} apples, {1} pears, and {2} lemons.",
              "zh": "我要{0}个苹果、{1}个梨和{2}个柠檬。",
              "mixzh": "我要{0}个 apple、{1}个 pear 和{2}个 lemon。",
              "mixen": "I need {0} 苹果, {1} 梨, and {2} 柠檬。",
              "digits": ["3", "5", "2"],
              "words": {"en": ["three", "five", "two"], "zh": ["三", "五", "两"],
                        "mixzh": ["三", "五", "两"], "mixen": ["three", "five", "two"]}},
        "b": {"spans": ["4", "6", "8"],
              "en": "Order {0} pizzas, {1} salads, and {2} drinks.",
              "zh": "订{0}个披萨、{1}份沙拉和{2}杯饮料。",
              "mixzh": "订{0}个 pizza、{1}份 salad 和{2}杯饮料。",
              "mixen": "Order {0} 披萨, {1} 沙拉, and {2} 饮料。",
              "digits": ["4", "6", "8"]},
    },
    "cardinal": {
        "a": {"spans": ["1450"],
              "en": "The rent is {0} dollars a month.",
              "zh": "房租每个月{0}块。",
              "mixzh": "这个 apartment 的房租每个月{0}块。",
              "mixen": "The 房租 is {0} dollars a month.",
              "digits": {"en": ["1,450"], "zh": ["1450"], "mixzh": ["1450"], "mixen": ["1,450"]},
              "words": {"en": ["one thousand four hundred fifty"], "zh": ["一千四百五十"],
                        "mixzh": ["一千四百五十"], "mixen": ["one thousand four hundred fifty"]}},
        "b": {"spans": ["2380"],
              "en": "About {0} people came to the concert.",
              "zh": "大约有{0}人来看了演唱会。",
              "mixzh": "大约有{0}人来看了这场 concert。",
              "mixen": "About {0} people came to the 演唱会。",
              "digits": {"en": ["2,380"], "zh": ["2380"], "mixzh": ["2380"], "mixen": ["2,380"]}},
    },
    "digits4": {
        "a": {"spans": ["8315"],
              "en": "Your pickup number is {0}.",
              "zh": "你的取餐号是{0}。",
              "mixzh": "你的 pickup number 是{0}。",
              "mixen": "Your 取餐号 is {0}.",
              "digits": ["8315"],
              "words": {"en": ["eight three one five"], "zh": ["八三一五"],
                        "mixzh": ["八三一五"], "mixen": ["eight three one five"]}},
        "b": {"spans": ["2706"],
              "en": "Please call extension {0}.",
              "zh": "请拨分机{0}。",
              "mixzh": "请拨 extension {0}。",
              "mixen": "Please call 分机 {0}.",
              "digits": ["2706"]},
    },
    "digits10": {
        "a": {"spans": ["13807214596"],
              "en": "My phone number is {0}.",
              "zh": "我的手机号是{0}。",
              "mixzh": "我的 phone number 是{0}。",
              "mixen": "My 手机号 is {0}.",
              "digits": ["13807214596"],
              "words": {"en": ["one three eight zero seven two one four five nine six"],
                        "zh": ["幺三八零七二幺四五九六"], "mixzh": ["幺三八零七二幺四五九六"],
                        "mixen": ["one three eight zero seven two one four five nine six"]}},
        "b": {"spans": ["6174923058"],
              "en": "Call the front desk at {0}.",
              "zh": "前台电话是{0}。",
              "mixzh": "Front desk 的电话是{0}。",
              "mixen": "Call the 前台 at {0}.",
              "digits": ["617 492 3058"]},
    },
    "alnum6": {
        "a": {"spans": ["K7Q29B"],
              "en": "Your booking reference is {0}.",
              "zh": "你的预订号是{0}。",
              "mixzh": "你的 booking reference 是{0}。",
              "mixen": "Your 预订号 is {0}.",
              "digits": ["K7Q29B"],
              "words": {"en": ["K seven Q two nine B"], "zh": ["K七Q二九B"],
                        "mixzh": ["K七Q二九B"], "mixen": ["K seven Q two nine B"]}},
        "b": {"spans": ["5TR82W"],
              "en": "Your package ID is {0}.",
              "zh": "你的包裹编号是{0}。",
              "mixzh": "你的 package ID 是{0}。",
              "mixen": "Your 包裹编号 is {0}.",
              "digits": ["5TR82W"]},
    },
    "alnum10": {
        "a": {"spans": ["HX7Q2958LB"],
              "en": "The tracking number is {0}.",
              "zh": "快递单号是{0}。",
              "mixzh": "快递的 tracking number 是{0}。",
              "mixen": "The 快递单号 is {0}.",
              "digits": ["HX7Q2958LB"],
              "words": {"en": ["H X seven Q two nine five eight L B"], "zh": ["HX七Q二九五八LB"],
                        "mixzh": ["HX七Q二九五八LB"], "mixen": ["H X seven Q two nine five eight L B"]}},
        "b": {"spans": ["9W4TQ17E5KA3"],
              "en": "The serial number on the router is {0}.",
              "zh": "路由器的序列号是{0}。",
              "mixzh": "这个 router 的序列号是{0}。",
              "mixen": "The router's 序列号 is {0}.",
              "digits": ["9W4TQ17E5KA3"]},
    },
}


def load_sentences() -> dict:
    with open(ROOT / "numbers.csv", encoding="utf-8", newline="") as f:
        return {row["id"]: {**row, "critical_spans": row["critical_spans"].split(";")}
                for row in csv.DictReader(f)}


def rows() -> list[dict]:
    out = []
    for type_, items in SENTENCES.items():
        for item, s in items.items():
            forms = {"digits": s["digits"]}
            if "words" in s:
                forms["words"] = s["words"]
            for form, fill in forms.items():
                for frame in FRAMES:
                    numbers = fill[frame] if isinstance(fill, dict) else fill
                    text = s[frame].format(*numbers)
                    out.append({"id": f"{type_}-{item}-{frame}-{form}", "type": type_, "item": item,
                                "frame": frame, "form": form, "text": text,
                                "critical_spans": ";".join(s["spans"])})
    return out


def main() -> None:
    table = rows()
    for row in table:  # every script must pass its own spans
        result = grade(row["text"], {"text": row["text"], "critical_spans": row["critical_spans"].split(";")})
        if result["reward"] != 1.0:
            sys.exit(f"{row['id']}: the grader doesn't find its own spans in: {row['text']}")
    with open(ROOT / "numbers.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    print(f"Wrote {len(table)} sentences to numbers.csv")


if __name__ == "__main__":
    main()
