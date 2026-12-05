# CodeSwitch-Bench: Evaluating Bilingual ASR and TTS on English–Mandarin Code-Switched Speech

**Team:** Cynthia Zheng, Mindi Hu, Summer Shen

**Can voice AI keep up when a sentence changes language?** Scribe v3 with a Chinese + English hint
kept 94.4% of key phrases, ahead of Scribe v3 auto (93.3%) and Scribe v2 (90.6%). In the speaking
direction, `eleven_v3` was understood better than `eleven_multilingual_v2` (88.9% vs 77.8%). Numbers are
the hardest part for voices: `eleven_v3` got 81% of numbers across, `eleven_flash_v2_5` only 50%, and
Chinese context, not the language switch itself, causes most of the errors.

Can voice AI handle people who switch between English and Mandarin in the middle of a sentence?
We check whether the words that matter (names, numbers, codes, the words at a switch) survive, in
the language they were said in.

- **Test 1, speech to text:** models transcribe 30 human recordings.
- **Test 2, text to speech:** voice models read 24 of the sentences; three listeners transcribe them.
- **Test 3, numbers:** 84 controlled sentences find exactly which numbers voices get wrong, and why.

Results page: [`docs/index.html`](docs/index.html)

## Rerun our results

```sh
python3 reproduce.py
```

One command, no API keys: re-grades the saved transcripts and human check for Tests 1 and 2.
For Test 3 (numbers), see [`codeswitch-numbers/README.md`](codeswitch-numbers/README.md). To rerun the models
themselves, see [Reproduce](#reproduce).

## Why we picked this

As second-generation Chinese Americans, we realized that
Chinglish, mixing Chinese and English, is very common in our lives. We speak it with our parents and watch
social media content in it. Then Summer tried Spira's text-to-speech on a script written in both Chinese
and English, and it said it wrong. So we built a benchmark to test it.

## Key findings

| What went wrong | What we saw | Examples |
|---|---|---|
| **1. Letter-number codes break** | Voices mixed languages and garbled characters; transcripts dropped or swapped them. | K7Q29B: the 7 read in Chinese and the Q garbled. CA981 heard as “CA1” and “CA1231”. Code 8315 written as “AC315”. |
| **2. Tones and readings go wrong** | Voices got intonation and context-dependent readings wrong. Transcribers sometimes wrote Chinese as pinyin, often without tones. | 还 read as hái instead of huán; wrong sound for 乐. 两片 written as “Nan Pian”. |
| **3. Models translate instead of transcribing** | This happened in both directions, sometimes for part of a sentence and sometimes all of it. | 重要的事说三遍 became “important things say three times”. “My mom keeps asking” became 我妈一直在问我. |

We suspect, but have not tested, that converting to pinyin loses tone information, and that a sentence’s
dominant language pulls models into translating. Our few examples do not show a consistent majority-language pattern.

**Prompting mattered:** Inkling first wrote 17 of 30 transcripts in Traditional Chinese, which our grader counts as wrong. After we told it to write all Chinese in Simplified characters, it rose from 66.7% to 84.4% of key phrases.

## Results

### Test 1: speech to text (30 recordings)

*Both Scribe v3 settings lead; they are too close to separate on 30 clips.*

| Setting | Critical spans | MER (lower is better) | Switch points |
|---|---|---|---|
| Scribe v3, zh + en hint | 94.4% | 3.9% | 96.7% |
| Scribe v3, auto | 93.3% | 3.5% | 95.6% |
| Scribe v2 | 90.6% | 8.4% | 83.2% |
| Inkling, simplified-characters prompt | 84.4% | 7.9% | 84.8% |
| Muse Spark Open | 78.9% | 36.5% | 73.9% |
| SenseVoice Small | 66.7% | 22.8% | 56.7% |
| Inkling, first prompt | 66.7% | 20.4% | 70.3% |

Per category and every missed phrase: [`codeswitch-asr/results/comparison.md`](codeswitch-asr/results/comparison.md).

### Test 2: text to speech (24 clips per voice model, one voice)

*The newer voice model was understood more often.*

| Voice model | Panel (2 of 3) | Clips with every phrase | Scribe | Muse | SenseVoice |
|---|---|---|---|---|---|
| eleven_v3 | 88.9% | 18/24 | 93.1% | 78.5% | 68.8% |
| eleven_multilingual_v2 | 77.8% | 14/24 | 87.5% | 71.5% | 64.6% |

Per-clip transcripts and scores: `codeswitch-tts/results_eleven_v3.json` and
`codeswitch-tts/results_eleven_multilingual_v2.json`.

### Test 3: numbers in text to speech (84 sentences, 252 clips)

*Long numbers and codes fail, mostly in Chinese context.*

Test 2's voices stumbled on numbers, so we built 84 sentences that change one thing at a time: 7 kinds
of number (one short number up to a 12-character code) × 4 language contexts (English only and Chinese
only as controls, plus mixed sentences in both directions) × digits or spelled out. Three ElevenLabs voice
models read them, and the same 2-of-3 listener panel scored each number by value, in either language.

| Voice model | Numbers understood | Sentences fully right |
|---|---|---|
| eleven_v3 | 81% | 63/84 |
| eleven_multilingual_v2 | 56% | 41/84 |
| eleven_flash_v2_5 | 50% | 33/84 |

- **Length and letters drive errors:** one short number 88%, a 4-digit amount 46%, a phone number 25%,
  a 10–12 character letter-and-digit code 21% (digits, all models).
- **Chinese context, not code-switching alone:** English only 78%, Chinese only 46%, Chinese with English
  words 33%, English with Chinese words 59%.
- **Spelling out separates two failures.** Written as words, every English number passed for all three
  models, and every `eleven_v3` Chinese number passed (44% → 100%), so v3's errors come from converting
  digits into Chinese words. The other two models still failed Chinese numbers when spelled out (39%, 33%),
  so they mispronounce them; `flash` also drops digits in plain English ("extension 2706" → "276").
- **Human check:** 80% agreement with the grader on 30 blind clips (kappa 0.61). The grader is stricter;
  most disagreements came from Muse refusing phone numbers. Counting refusals as abstentions gives 90%
  (kappa 0.79) and moves scores by at most 3 points.

Full analysis: [`codeswitch-numbers/README.md`](codeswitch-numbers/README.md); every failed number with
transcripts: [`codeswitch-numbers/results/report.md`](codeswitch-numbers/results/report.md).

### Human check of the automatic grader (Test 2)

*Humans and code agreed on most clips.*

Our team labeled 30 of the 48 clips, picked at random, from a sheet that hid the voice model and the
automatic score. **Agreement with the automatic grader: 93% (28 of 30). Cohen's kappa: 0.86.**
Human and grader each passed 63% of clips; by voice, the human passed 11 of 16 `eleven_v3` clips and
8 of 14 `eleven_multilingual_v2` clips.

The two disagreements, both `eleven_multilingual_v2`:

| Sentence | Human | Grader | What happened |
|---|---|---|---|
| My mom keeps asking 你什么时候回家过年… | pass | fail | All three listeners missed the phrase starting with 你 |
| 我们组一共 fifteen people… | fail | pass | At least 2 of 3 listeners caught each key phrase |

What the labelers heard going wrong:

| Sentence | Problem |
|---|---|
| 订单号是 K7Q29B | Letters and numbers read wrong; "7" read in Chinese and "Q" garbled |
| the 乐队 is new to me | 乐 read with the wrong sound, not *yuè* |
| 还你钱 | 还 read as *hái* instead of *huán* (wrong reading for the context) |
| My 长辈 always say 重要的事说三遍 | Wrong intonation |
| The 重庆 trip… 背包太重了 | Wrong intonation |

## What this adds

The recent code-switching benchmarks we surveyed mostly grade transcription only, often of single
English words inserted into Chinese, or on synthetic audio. We use real recordings, switch whole clauses, and also test
the speaking direction.

## Grading

Code only, no model judge. Details: [`codeswitch-asr/README.md`](codeswitch-asr/README.md) and
[`codeswitch-asr/GRADER_CHANGES.md`](codeswitch-asr/GRADER_CHANGES.md).

- **Critical spans (headline):** share of each sentence's key phrases found in the transcript.
- Digits match number words (`fifteen` = `15`), but translations fail (`thirty` is not `三十`).
- Pinyin is accepted only for nouns listed in `codeswitch-asr/pinyin_nouns.json`.
- **Test 2:** a phrase passes if at least 2 of 3 listeners (Scribe v3, Muse, SenseVoice) catch it.
- **Test 3:** the key phrases are the numbers' values, accepted in either language (`8315` = `eight three one five`
  = `八三一五`). For this test the grader also reads `one thousand four hundred fifty`, `oh` as zero, and `幺` as one;
  re-scoring every Test 1 transcript with these changes gave identical scores.

## Reproduce

You need the [Valkyrie CLI](https://docs.valkyrie.vals.ai/get-started/quickstart) (`valk`) set up with Modal, and these
organization secrets: `ELEVENLABS_API_KEY`, `modal-model-key` (Modal proxy token) and
`modal-credentials`. The Muse endpoint and SenseVoice service URLs in the agent contracts are our
own deployments: deploy yours (`codeswitch-asr/modal_services/sensevoice.py`) and pass the URLs
with `-k`.

### Test 1

```sh
cd codeswitch-asr
python3 grader/test_grade.py
python3 build_tasks.py
valk dataset check tasks
valk agent push agent
valk agent push muse-agent
valk agent push agent-sensevoice
valk agent push agent-inkling
valk dataset push codeswitch/asr tasks
valk run start --agent scribe-agent --dataset codeswitch/asr --provider modal          # Scribe v3, auto
valk run start --agent scribe-agent --dataset codeswitch/asr --provider modal --model scribe_v2
valk run start --agent scribe-agent --dataset codeswitch/asr --provider modal -k language_code zh -k secondary_language_codes en
python3 compare_runs.py --name NAME LABEL=RUN_ID ...   # writes results/NAME.md
python3 append_run.py LABEL RUN_ID                    # adds one run to the end of comparison.md
```

Run `muse-agent`, `inkling-agent` (in `agent-inkling/`) and the SenseVoice agent the same way, using the agent name in each `contract.yaml`.

### Test 2

```sh
cd codeswitch-tts
python3 build_tasks.py
valk agent push agent
valk dataset push codeswitch/tts tasks
valk run start --agent tts-agent --dataset codeswitch/tts --provider modal -k voice_id VOICE_ID
valk run start --agent tts-agent --dataset codeswitch/tts --provider modal -k voice_id VOICE_ID --model eleven_multilingual_v2
python3 labels.py make v3=RUN_ID v2=RUN_ID    # blind human labeling sheet
python3 labels.py score                       # agreement and Cohen's kappa
```

We used voice ID `EXAVITQu4vr4xnSDxMaL`.

### Test 3

```sh
cd codeswitch-numbers
python3 sentences.py                 # numbers.csv; checks every sentence passes its own key phrases
python3 build_tasks.py
valk dataset push codeswitch/tts-numbers tasks
valk run start --agent tts-agent --dataset codeswitch/tts-numbers --provider modal -k voice_id EXAVITQu4vr4xnSDxMaL --model eleven_v3
#   ...and --model eleven_multilingual_v2, --model eleven_flash_v2_5
python3 analyze.py report v3=RUN_ID multilingual-v2=RUN_ID flash-v2.5=RUN_ID
python3 analyze.py labels-make 30    # blind human labeling sheet
python3 analyze.py labels-score      # agreement and Cohen's kappa
```

### Run IDs

| Run | ID |
|---|---|
| Scribe v3, auto | `7a05872c-564c-4401-a1fd-a30bbfb1a743` |
| Scribe v3, zh + en | `c4290ab2-e1f7-4abe-8330-57cf07fbd92b` |
| Scribe v2 | `e7748590-d15f-41f3-9a34-ca6efde0452a` |
| Muse Spark Open | `d9c2b693-5574-4b67-9889-80a66ef8ba64` |
| Inkling, simplified prompt | `f4440c38-592a-44df-b7c9-7cef2f51aaac` |
| Inkling, first prompt | `965a2566-8c9d-40dd-8711-f3abd6461d7c` |
| SenseVoice Small | `c6b28cdf-fc6b-463b-ac66-2e737be41e1c` |
| TTS eleven_v3 | `5955a1b3-0001-41ce-84be-1c06cab4c64f` |
| TTS eleven_multilingual_v2 | `12f2c37d-cb4d-438f-af17-89af98abc365` |
| Numbers eleven_v3 | `55c68712-854a-4c63-b8e9-83a05ebde093` |
| Numbers eleven_multilingual_v2 | `00a6016f-175c-4e50-a42f-4058b127528c` |
| Numbers eleven_flash_v2_5 | `355c9416-a080-4dcc-86cf-23775f821dd3` |

Test 1 numbers above are the saved transcripts from these runs re-scored with the current grader,
so the scores shown on the Valkyrie dashboard for them are older and lower.

## Folders

| Folder | Contents |
|---|---|
| `codeswitch-asr/` | Test 1: sentences, recordings, agents, grader, results |
| `codeswitch-tts/` | Test 2: voice agent, panel grader, human-check script |
| `codeswitch-numbers/` | Test 3: number sentences, tasks, analysis, human-check sheet |
| `docs/` | One-page results site |
| `first-eval/` | Setup smoke test |

## Limitations

- 30 recordings, 5 per category: differences of a few points are not meaningful.
- The noun list, six added key phrases and revised grading rules were chosen after seeing first results.
- Key phrases cover only chosen words, so errors elsewhere can still pass.
- Inkling's first run scored 66.7% mainly because 17 of 30 transcripts used Traditional characters, which
  the grader counts as wrong (converted to Simplified it scores 82.8%). Adding one prompt sentence asking
  for Simplified characters gave 84.4%. That sentence was added after seeing results, and Muse's prompt lacks it.
- The grader does not convert Traditional characters; this also slightly lowers eleven_multilingual_v2
  (77.8% -> 79.9% if converted).
- Muse and Inkling were prompted to transcribe as spoken; the Scribe settings had no prompt.
- Test 2 uses one voice. A miss can come from the voice or the listeners; some listeners wrote pinyin,
  and Muse sometimes replied that it could not hear audio.
- Test 2 omits sentences the listeners struggled with on human audio, and Scribe comes from the same
  company as the voices.
- Test 3 has 6–9 numbers per cell, so only large gaps are meaningful. It has no human recordings as a
  baseline; listeners are weaker on Chinese, and Muse refuses some phone numbers. The refusal-as-abstention
  check was chosen after seeing the human labels.
