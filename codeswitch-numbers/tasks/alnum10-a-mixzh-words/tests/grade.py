"""Grade one transcript of a mixed English/Mandarin recording.

Scores (all from code, no model judge):
  reward            share of critical spans found in the transcript (headline)
  mer               mixed error rate: errors / reference tokens, where each
                    Chinese character is one token and each English word is one
                    token (lower is better)
  switch_point_acc  share of language switches where the tokens on both sides
                    of the switch were transcribed correctly

Allowed differences: punctuation, capitals and spacing; digits for number words
(fifteen / 15, 两 / 2); exact pinyin for the nouns listed in pinyin_nouns.json.
Translations and other pinyin count as errors.

In Valkyrie this runs as /tests/grade.py and reads /app/answer.txt and
/tests/gold.json. Locally, import grade() instead.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path

HAN = "㐀-䶿一-鿿豈-﫿"
ZH_DIGITS = {"零": 0, "〇": 0, "幺": 1, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
ZH_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10000}
EN_ONES = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
EN_TENS = {w: 10 * i for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split(), start=2)}
ZH_NUM = "".join(ZH_DIGITS) + "".join(ZH_UNITS)
RAW_RE = re.compile(rf"[{ZH_NUM}]+|[{HAN}]|\d+|[a-z]+(?:'[a-z]+)?")


def compact(text: str) -> str:
    """Keep only letters, digits and Chinese characters: no spaces or punctuation."""
    return "".join(c for c in normalize(text) if c.isalnum())


class Token(str):
    """A word, Chinese character or number. Numbers also remember how they were written:
    "en" (fifteen), "zh" (十五) or "digit" (15)."""

    def __new__(cls, text: str, number: str = ""):
        token = super().__new__(cls, text)
        token.number = number
        return token


def normalize(text: str) -> str:
    """Full-width to half-width, lowercase, curly quotes to straight, 1,400 to 1400."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    return text.replace("’", "'").replace("‘", "'")


def zh_value(run: str) -> str | None:
    """二十三 -> 23, 一百五 -> 150, 八三一五 -> 8315. None if it isn't a plain number."""
    if all(c in ZH_DIGITS for c in run):
        return "".join(str(ZH_DIGITS[c]) for c in run)
    if run[0] in "百千万":
        return None
    total, digit, last_unit, previous = 0, None, 1, ""
    for c in run:
        if c in ZH_DIGITS:
            if digit is not None and digit != 0:
                return None
            digit = ZH_DIGITS[c]
        else:
            unit = ZH_UNITS[c]
            if unit == 10000:
                total = (total + (digit or 0)) * unit
            else:
                total += (1 if digit is None else digit) * unit
            digit, last_unit = None, unit
    if digit is not None:
        # 一百五 means 150, but 一百零五 means 105
        short = last_unit >= 100 and len(run) >= 2 and run[-2] in "百千万"
        total += digit * (last_unit // 10 if short else 1)
    return str(total)


def en_group(words: list[str], i: int) -> tuple[int | None, int]:
    """Read one English number starting at words[i]: (value, next index)."""
    def below_hundred(k):
        if k < len(words) and words[k] in EN_TENS:
            value = EN_TENS[words[k]]
            if k + 1 < len(words) and 0 < EN_ONES.get(words[k + 1], 0) < 10:
                return value + EN_ONES[words[k + 1]], k + 2
            return value, k + 1
        if k < len(words) and words[k] in EN_ONES:
            return EN_ONES[words[k]], k + 1
        return None, k

    def below_thousand(k):
        """four hundred (and) fifty -> 450"""
        value, k = below_hundred(k)
        if value is not None and k < len(words) and words[k] == "hundred":
            value, k = value * 100, k + 1
            j = k + 1 if k < len(words) and words[k] == "and" else k
            rest, after = below_hundred(j)
            if rest is not None:
                value, k = value + rest, after
        return value, k

    value, i = below_thousand(i)
    if value is None:
        return None, i
    if i < len(words) and words[i] == "thousand":
        value, i = value * 1000, i + 1
        k = i + 1 if i < len(words) and words[i] == "and" else i
        rest, after = below_thousand(k)
        if rest is not None:
            value, i = value + rest, after
    return value, i


def tokens(text: str) -> list[Token]:
    raw = RAW_RE.findall(normalize(text))
    out: list[Token] = []
    i = 0
    while i < len(raw):
        word = raw[i]
        if word[0] in ZH_NUM:
            value = zh_value(word)
            out.extend([Token(value, "zh")] if value else [Token(c) for c in word])
            i += 1
        elif word.isdigit():
            out.append(Token(word, "digit"))
            i += 1
        elif word in EN_ONES or word in EN_TENS:
            groups = []
            while i < len(raw):
                # "four oh two": oh is a zero between number words
                if (raw[i] == "oh" and groups and i + 1 < len(raw)
                        and (raw[i + 1] in EN_ONES or raw[i + 1] in EN_TENS or raw[i + 1] == "oh")):
                    groups.append(0)
                    i += 1
                    continue
                value, after = en_group(raw, i)
                if value is None:
                    break
                groups.append(value)
                i = after
            # "eight three one five" is a code read digit by digit
            if len(groups) >= 3 and all(v < 10 for v in groups):
                out.append(Token("".join(map(str, groups)), "en"))
            else:
                out.extend(Token(str(v), "en") for v in groups)
        else:
            out.append(Token(word))
            i += 1
    return out


def lang(token: str) -> str:
    if getattr(token, "number", "") == "zh":
        return "zh"
    return "zh" if re.fullmatch(f"[{HAN}]", token) else "en"


def same(a: Token, b: Token) -> bool:
    """Equal text. Digits match number words in either language, but English
    number words never match Chinese ones: that would be a translation."""
    if str(a) != str(b):
        return False
    return {a.number, b.number} != {"en", "zh"}


def contains(hyp: list[Token], span: list[Token], spoken: set[str] = frozenset()) -> bool:
    """Whether the span appears in hyp, starting and ending on whole words or numbers.
    Spacing may differ (followup / follow up). spoken is the language(s) the span's
    numbers were said in, so a digit alternative cannot let a translation through."""
    target = "".join(span)
    span_langs = ({t.number for t in span} | spoken) - {"", "digit"}
    for start in range(len(hyp)):
        joined, langs = "", set()
        for token in hyp[start:]:
            joined += token
            langs.add(token.number)
            if len(joined) >= len(target):
                break
        if target and joined == target and not (
                ("en" in span_langs and "zh" in langs) or ("zh" in span_langs and "en" in langs)):
            return True
    return False


def allow_pinyin(text: str, nouns: dict[str, str]) -> str:
    """Turn accepted pinyin spellings of this sentence's nouns back into characters.
    Tones, spaces and hyphens are ignored; the letters must be exact."""
    text = normalize(text)
    plain = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    for noun, pinyin in sorted(nouns.items(), key=lambda item: -len(item[1])):
        pattern = r"(?<![a-z.@])" + r"[\s'-]*".join(pinyin.split()) + r"(?![a-z@]|\.[a-z])"
        if re.search(pattern, plain):
            plain = re.sub(pattern, f" {noun} ", plain)
            text = plain
    return text


def align(ref: list[str], hyp: list[str]) -> tuple[int, list[bool]]:
    """Edit distance, and for each reference token whether it was matched exactly."""
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if same(ref[i - 1], hyp[j - 1]) else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
    matched = [False] * n
    i, j = n, m
    while i > 0 and j > 0:
        if same(ref[i - 1], hyp[j - 1]) and d[i][j] == d[i - 1][j - 1]:
            matched[i - 1] = True
            i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j - 1] + 1:
            i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return d[n][m], matched


def grade(hypothesis: str, gold: dict) -> dict:
    ref = tokens(gold["text"])
    hyp = tokens(allow_pinyin(hypothesis, gold.get("pinyin_nouns", {})))

    spans = []
    for span in gold["critical_spans"]:
        options = [o.strip() for o in span.split("|") if o.strip()]
        spoken = {t.number for o in options for t in tokens(o)} - {"", "digit"}
        # both languages listed means either was accepted on purpose
        spoken = spoken if len(spoken) == 1 else set()
        found = any(contains(hyp, tokens(o), spoken) for o in options)
        spans.append({"span": span, "found": found})
    span_acc = sum(s["found"] for s in spans) / len(spans) if spans else 0.0

    errors, matched = align(ref, hyp)
    mer = errors / len(ref) if ref else 0.0

    switches = [i for i in range(1, len(ref)) if lang(ref[i]) != lang(ref[i - 1])]
    switch_ok = [matched[i - 1] and matched[i] for i in switches]
    switch_acc = sum(switch_ok) / len(switch_ok) if switch_ok else 1.0

    missed_switches = [ref[i - 1] + "|" + ref[i] for i, ok in zip(switches, switch_ok) if not ok]
    return {
        "reward": round(span_acc, 4),
        "mer": round(mer, 4),
        "switch_point_acc": round(switch_acc, 4),
        "spans": spans,
        "missed_switches": missed_switches,
    }


def main() -> None:
    gold = json.loads(Path(os.environ.get("GOLD_FILE", "/tests/gold.json")).read_text(encoding="utf-8"))
    answer_file = Path(os.environ.get("ANSWER_FILE", "/app/answer.txt"))
    hypothesis = answer_file.read_text(encoding="utf-8") if answer_file.is_file() else ""
    result = grade(hypothesis, gold)

    out = Path(os.environ.get("VERIFIER_DIR", "/logs/verifier"))
    out.mkdir(parents=True, exist_ok=True)
    details = {
        "status": "success",
        "scores": {k: {"value": result[k]} for k in ("reward", "mer", "switch_point_acc")},
        "metadata": {
            "gold": gold["text"],
            "transcript": hypothesis[:2000],
            "spans": result["spans"],
            "missed_switches": result["missed_switches"],
        },
    }
    (out / "details.json").write_text(json.dumps(details, ensure_ascii=False))
    (out / "reward.json").write_text(json.dumps({"reward": result["reward"]}))


if __name__ == "__main__":
    main()
