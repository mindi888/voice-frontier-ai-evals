# Grader changes (Dec 5)

## Why
The old grader marked formatting differences as errors (`fifteen` vs `15`), accepted partial
matches (`402` inside `4021`), and some sentences only checked one language, so a translation
could still get full marks.

## New rules

| Model writes | Result |
|---|---|
| `15 people` for `fifteen people` | Correct |
| `Chongqing` for the noun `重庆` | Correct (approved noun, exact pinyin) |
| `Falashan` for `法拉盛` (`fa la sheng`) | Wrong: misspelled pinyin |
| `xiawu jian` for `下午见` | Wrong: not an approved noun |
| `三十` for `thirty` | Wrong: translation |
| `4021` for `402` | Wrong: partial match |

- Approved nouns are listed per sentence in `pinyin_nouns.json`. Tones, spaces and hyphens are ignored.
- Added a critical span in the missing language to `hom02` (再说), `hom03` (我们明天),
  `hom05` (不能再), `loan01` (帮我打开), `poly02` (always say), `poly05` (trip was fun).

## Scores (same saved transcripts, only scoring changed)

Critical spans, averaged per recording:

| Setting | Original | New rules | New rules + new spans |
|---|---|---|---|
| Scribe v3, zh + en hint | 90.6% | 93.9% | 94.4% |
| Scribe v3, auto | 90.0% | 92.8% | 93.3% |
| Scribe v2 | 84.4% | 90.0% | 90.6% |
| Muse Spark Open | 77.2% | 78.9% | 78.9% |
| SenseVoice Small | 60.6% | 63.9% | 66.7% |

Error rate (MER, lower is better) and switch points (new spans don't affect these):

| Setting | MER, old -> new | Switch points, old -> new |
|---|---|---|
| Scribe v3, zh + en hint | 8.1% -> 3.9% | 87.8% -> 96.7% |
| Scribe v3, auto | 8.1% -> 3.5% | 84.4% -> 95.6% |
| Scribe v2 | 13.8% -> 8.4% | 69.3% -> 83.2% |
| Muse Spark Open | 38.2% -> 36.5% | 70.9% -> 73.9% |
| SenseVoice Small | 25.8% -> 22.8% | 49.4% -> 56.7% |

## Caveats for the write-up
- The noun list and new spans were chosen **after** seeing the first results. Say so.
- 30 recordings, 5 per category: small differences (the two v3 settings) aren't meaningful.
- Spans only check chosen words, so a partial translation elsewhere can still pass them.
- In MER, a number written as digits in the script matches digits or number words in either language.
- Muse was given a "don't translate" prompt; the Scribe agent gets no prompt.

## Please review
- [ ] `pinyin_nouns.json`: are these the right nouns and spellings?
- [ ] The six new spans in `scripts.csv` (bilingual check)

## Files
- Changed: `grader/grade.py`, `grader/test_grade.py`, `build_tasks.py`, `compare_runs.py`,
  `scripts.csv`, `README.md`, `tasks/`, `results/`
- New: `pinyin_nouns.json`
- `results/comparison.md` and `results/*.json` use the new rules and the six new spans.

## Re-score
    python3 grader/test_grade.py
    python3 build_tasks.py
    python3 compare_runs.py LABEL=RUN_ID ...

This overwrites `comparison.md`; add `--name NAME` to write a separate file. The Valkyrie dashboard still shows old scores
until someone runs `valk dataset push codeswitch/asr tasks` and reruns the models (costs money).
