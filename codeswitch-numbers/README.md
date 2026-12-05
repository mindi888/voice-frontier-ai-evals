# Test 3: can voices read numbers? Where exactly do they fail?

In Test 2, ElevenLabs voices stumbled on numbers (for example, `K7Q29B` was read with "7" in Chinese and
"Q" garbled). This test takes that apart. The 84 sentences come from a factor table (`sentences.py` writes
`numbers.csv`). Each factor changes one thing at a time:

| Factor | Levels |
|---|---|
| Kind of number | `single` one short number · `multi` three short numbers in a sentence · `cardinal` a 4-digit amount (1,450) · `digits4` 4 digits read one by one (8315) · `digits10` a phone number · `alnum6` a 6-character code (K7Q29B) · `alnum10` a 10–12 character code |
| Language frame | `en` English only and `zh` Chinese only (**controls**) · `mixzh` Chinese sentence with English words · `mixen` English sentence with Chinese words |
| Written form | `digits` (8315) or `words` (eight three one five / 八三一五). Words use the same sentence as digits, for the first number of each kind |
| Number | two different numbers per kind (a, b), with the same number used in all four frames |

Each sentence was read by three ElevenLabs voice models with the same voice as Test 2
(`EXAVITQu4vr4xnSDxMaL`), giving 252 clips. The pipeline is the same as Test 2: the `tts-agent` speaks
the sentence, three listeners (Scribe v3, Muse Spark Open, SenseVoice Small) transcribe it, and a number
**passes** if at least 2 of the 3 wrote its value. Either language is accepted
(8315 = eight three one five = 八三一五 = eight thousand three hundred fifteen).

Full tables and every failed number, with all three transcripts: [`results/report.md`](results/report.md).

## Results

| Voice model | Numbers passed | Sentences fully right |
|---|---|---|
| eleven_v3 | **81%** (87/108) | 75% (63/84) |
| eleven_multilingual_v2 | 56% (61/108) | 49% (41/84) |
| eleven_flash_v2_5 | 50% (54/108) | 39% (33/84) |

**1. Short numbers are mostly fine. Long numbers and codes fail.** Across all models, with numbers
written as digits: one short number passed 88%, three short numbers 78%, a 4-digit amount 46%, 4 digits
read one by one 42%, a 6-character code 33%, a phone number 25%, and a 10–12 character code 21%.
More digits means more failures, and letters mixed in make it worse.

**2. It's not only the language mix: Chinese is the problem.** Numbers passed by frame (digits, all models):

| English only | Chinese only | Chinese + English words | English + Chinese words |
|---|---|---|---|
| 78% (42/54) | **46% (25/54)** | 33% (18/54) | 59% (32/54) |

The all-Chinese control fails almost as often as the mixed Chinese sentences. Numbers in a Chinese
context are hard even without any English. English sentences with a few Chinese words are in between.
`eleven_flash_v2_5` also fails the English-only control (44%): it drops digits even in plain English
("extension 2706" → "276", "2,380 people" → "280 people", "pickup number 8315" → "835"; the listeners
that answered agreed).

**3. Spelling the number out separates conversion errors from pronunciation errors.** Each voice read
the same sentence twice, once with the number as digits (`Your pickup number is 8315.`) and once spelled
out (`eight three one five` / `八三一五`). If spelling out fixes a number, the voice can pronounce it but
fails at converting digits into words. If both fail, the voice can't pronounce it clearly.

Spelling out fixed every English error for all three models, and all of eleven_v3's Chinese errors. The
other two models still failed Chinese numbers when they were spelled out. English sentences = `en` + `mixen`,
Chinese sentences = `zh` + `mixzh`, 18 numbers per cell:

| Voice model | English: digits | English: spelled out | Chinese: digits | Chinese: spelled out | Diagnosis |
|---|---|---|---|---|---|
| eleven_v3 | 94% | 100% | 44% | **100%** | Pronounces numbers clearly; errors come from converting digits in Chinese |
| eleven_multilingual_v2 | 61% | 100% | 44% | 39% | Digit-conversion errors in English; mispronounces Chinese numbers |
| eleven_flash_v2_5 | 44% | 100% | 28% | 33% | Drops digits when converting in English; mispronounces Chinese numbers |

- **eleven_v3:** spelled out, every number passed, including in Chinese. So the listeners *can* hear Chinese
  numbers, and v3's Chinese failures come from converting digits to speech (text normalization). For example,
  `1450块` was heard as 一片 + 450, and `2380人` by two listeners as 吐散/兔散 + 380.
- **multilingual_v2 and flash have both problems.** In English, digits fail (61% and 44%) but spelled-out
  numbers all pass, so they convert digits badly. flash drops digits: "extension 2706" → "276". In Chinese,
  spelled-out numbers still fail (39% and 33%). Listeners hear 一千 as 以前 and 八 as 吧, which points to tones
  and pronunciation. flash sometimes reads the Chinese with English sounds ("你的 pickup number" → "Need a
  pickup number"), and one multilingual_v2 clip was heard as Korean.
- **multilingual_v2 mixes ways of reading a number:** `2380` was read as 二三八十 ("two three eighty"), and
  all three listeners agreed.

Per-frame detail (digits → spelled out, 9 numbers per cell) is in [`results/report.md`](results/report.md).

**4. Letter codes in Chinese are ambiguous.** In `HX7Q…` and `K7Q29B`, the voices often read the digits in
Chinese, and English-leaning listeners hear 七 (qī) as "C" and 二 (èr) as "R" (`K7Q29B` → `K2QR9B`,
`HX7Q` → `HXCQ`). Whether that counts as a voice error is a judgment call. In the human check, the labeler
passed one such clip (`K7Q29B` in a Chinese sentence) and failed spelled-out `K七Q二九B` because "it pronounces 七 wrong".

## Caveats

- **Listener or voice?** The listeners are weaker on Chinese than English, so some Chinese failures may be
  listener errors. The best evidence against this: the same listeners passed 100% of v3's spelled-out
  Chinese numbers. The human check (below) is the direct test.
- **Muse refused 17% of clips** (phone numbers count as "sensitive", or it claimed no audio was attached).
  Those numbers had to pass with both other listeners. Only 6 numbers failed because of this.
- **Small cells:** 6–9 numbers per cell. Read the big differences (100% vs 33%), not a few points.
- **Possible same-company bias:** Scribe and the voices are both ElevenLabs.
- One voice was used. Chinese-native voices may do better in the Chinese frames.

## Human check

A team member labeled 30 random clips (10 per model) from `labels/sheet.csv`, with the model and the
grader's verdict hidden: `y` if every number was said correctly, `n` if not.

**Agreement with the grader: 80% (24 of 30), Cohen's kappa 0.61.** That is lower than Test 2 (93%,
kappa 0.86). The grader is the stricter of the two: it passed 47% of the clips and the human 60%.

| Clip | Human | Grader | Why |
|---|---|---|---|
| v3 · 请搬3把椅子到会议室 | pass | fail | Muse said "no audio was provided", and Scribe heard 三 as 森 |
| flash · 请搬3把椅子到 meeting room | pass | fail | Scribe and SenseVoice heard 三 as "Sam" |
| flash · 你的预订号是K7Q29B | pass | fail | Scribe heard 二 as "R" (K7QR9B); Muse added 小黑板 |
| flash · 你的 pickup number 是八三一五 | pass | fail | Muse said "no audio"; SenseVoice heard 八 as 把 |
| flash · 我的 phone number 是幺三八… | pass | fail | Muse redacted the phone number; SenseVoice heard 6 as 留 |
| multilingual_v2 · About 2,380 people came to the concert | fail | pass | Scribe and SenseVoice both wrote 2,380; no note on what the labeler heard |

**What this means:**

- **Muse refusals made the grader too strict.** In 3 of the 5 strict disagreements, Muse refused or said
  no audio was attached, so one other listener hearing the number wasn't enough. If a refusal counts as an
  abstention (1 of the remaining 2 listeners is enough), agreement rises to **90% (kappa 0.79)**. The
  headline scores barely move: v3 81% → 81%, multilingual_v2 56% → 58%, flash 50% → 53%. We chose this
  rule after seeing the labels, so it is a robustness check, not the official score.
- **Listeners sometimes mishear a short Chinese number** (三 as "Sam" or 森) that a person hears fine.
  The single short number in Chinese is the weakest spot of the automatic grader.
- **The human sample has the same leader:** eleven_v3 passed 8 of 10 clips, flash 6 of 10, and
  multilingual_v2 4 of 10. With 10 clips each, flash vs multilingual_v2 isn't settled.
- **Labeler notes match the automatic findings:**
  - Phone numbers in Chinese: "really bad, read the numbers super fast" (flash), "really bad" (v3).
  - A code read in English: "missed some numbers" (flash, K7Q29B).
  - A serial number: "seems like it was pronouncing the letters" (multilingual_v2).
  - Spelled-out K七Q二九B: "it pronounces 七 wrong" (flash).

  Speed came up twice. Our scores don't measure it, but it seems to be part of why long numbers fail.

```sh
python3 analyze.py labels-score     # agreement, kappa, and the refusal-as-abstention check
```

## Rerun

```sh
python3 sentences.py                # numbers.csv (checks each sentence passes its own spans)
python3 build_tasks.py              # tasks/
valk dataset push codeswitch/tts-numbers tasks
valk run start --agent tts-agent --dataset codeswitch/tts-numbers --provider modal \
    -k voice_id EXAVITQu4vr4xnSDxMaL --model eleven_v3          # and eleven_multilingual_v2, eleven_flash_v2_5
python3 analyze.py report v3=RUN_ID multilingual-v2=RUN_ID flash-v2.5=RUN_ID
```

| Run | ID |
|---|---|
| eleven_v3 | `55c68712-854a-4c63-b8e9-83a05ebde093` |
| eleven_multilingual_v2 | `00a6016f-175c-4e50-a42f-4058b127528c` |
| eleven_flash_v2_5 | `355c9416-a080-4dcc-86cf-23775f821dd3` |

Grader changes made for this test (in `codeswitch-asr/grader/grade.py`, with tests): numbers like
"one thousand four hundred fifty" and "eight thousand three hundred fifteen" now parse, "oh" counts as zero
between number words, and 幺 (used for 1 in phone numbers) counts as 1. Re-scoring all saved Test 1
transcripts gave identical scores.
