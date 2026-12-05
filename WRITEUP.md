# CodeSwitch-Bench: Evaluating Bilingual ASR and TTS on English–Mandarin Code-Switched Speech

**Team:** Mindi Hu, Cynthia Zheng, Summer Shen

**Can voice AI keep up when a sentence changes language?** Scribe v3 with a Chinese + English hint
kept 94.4% of key phrases, ahead of Scribe v3 auto (93.3%) and Scribe v2 (90.6%). In the speaking
direction, `eleven_v3` was understood better than `eleven_multilingual_v2` (88.9% vs 77.8%).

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

## Question

Bilingual speakers often switch between English and Mandarin in the middle of a sentence. We test
whether voice models keep the words that matter (names, numbers, codes, the words at a switch) in
the language they were said in.

- **Test 1 (speech to text):** can models transcribe human recordings?
- **Test 2 (text to speech):** can voices read the same kind of sentences so they are understood?

## Method

**Data.** We wrote 30 sentences, 5 in each category: alternating clauses, critical entities,
numbers, near-homophones, loanwords and brands, and polyphonic characters. Three team members
recorded them, each reading different sentences.

**Test 1.** Six models and settings transcribed all 30 recordings: ElevenLabs Scribe v3 (auto language),
Scribe v3 (Chinese + English hint), Scribe v2, Inkling, Muse Spark Open and SenseVoice Small. Muse and Inkling were
prompted to transcribe exactly as spoken; the Scribe settings had no prompt.

**Test 2.** ElevenLabs voice models read 24 of the sentences using one voice. Three listeners
(Scribe v3, Muse Spark Open, SenseVoice Small) transcribed each clip, and a key phrase passed if
at least 2 of the 3 caught it. We kept only sentences where at least 2 of the 3 had caught every
key phrase on the human recording.

**Grading.** All grading is code, with no model judge.

- **Critical spans (headline):** share of each sentence's key phrases found in the transcript.
- **Mixed error rate (MER):** errors per Chinese character or English word. Lower is better.
- **Switch-point accuracy:** share of language switches where the words on both sides are exact.

Digits match number words (`fifteen` = `15`), but translations do not count (`thirty` is not `三十`).
Pinyin is accepted only for an approved list of nouns.

Each run is a Valkyrie evaluation on Modal.

## Results: Test 1 (speech to text)

*Both Scribe v3 settings lead; they are too close to separate on 30 clips.*

| Setting | Critical spans | MER | Switch points |
|---|---|---|---|
| Scribe v3, zh + en hint | 94.4% | 3.9% | 96.7% |
| Scribe v3, auto | 93.3% | 3.5% | 95.6% |
| Scribe v2 | 90.6% | 8.4% | 83.2% |
| Inkling, simplified-characters prompt | 84.4% | 7.9% | 84.8% |
| Muse Spark Open | 78.9% | 36.5% | 73.9% |
| SenseVoice Small | 66.7% | 22.8% | 56.7% |
| Inkling, first prompt | 66.7% | 20.4% | 70.3% |

Critical spans by category:

*No setting passed 83% on numbers or 90% on critical entities.*

| Category | v3 auto | v3 zh+en | v2 | Inkling | Muse | SenseVoice |
|---|---|---|---|---|---|---|
| Alternating clauses | 100% | 100% | 93% | 87% | 100% | 80% |
| Critical entities | 90% | 90% | 90% | 63% | 70% | 57% |
| Numbers | 83% | 83% | 77% | 83% | 77% | 47% |
| Near-homophones | 100% | 100% | 90% | 93% | 80% | 77% |
| Loanwords and brands | 87% | 93% | 93% | 93% | 80% | 47% |
| Polyphonic characters | 100% | 100% | 100% | 87% | 67% | 93% |

## How models fail

*Models translate, romanize, drop, refuse and reverse.*

| Failure | Spoken | Transcribed | Model |
|---|---|---|---|
| Translated | 重要的事说三遍 | important things say three times | Muse |
| Romanized the whole sentence | 你先 check 一下 email 再说 | Nǐ xiǎng chī k xī yā email zài shuō | Muse |
| Dropped words | 这个 case 我们明天再 follow up | This case we will follow up | Muse |
| Refused | 我的验证码是 8315 | (declined to transcribe a verification code) | Muse |
| Wrong name | 王丽华 | 王怡华, 王奕华, 王亦华, 王一华 or Wang Yihua | All six |
| Chinese heard as English | 三份 | 3 phone | Both Scribe v3 settings |
| Chinese written as pinyin | 两片 | Nan Pian | Scribe v3 and v2 |
| Meaning reversed | less ice | plus ice | Inkling |
| Traditional characters | 長輩 for 长辈 | counted wrong by our grader | Inkling, first prompt |
| Brand-like swap | sprint board | Springboard | All but Inkling |

One prompt sentence mattered: asking Inkling for Simplified characters raised critical spans from 66.7%
to 84.4%. Scores also vary by reader: with that prompt, Inkling kept 64% to 93% across our three readers
(who read different sentences, so reader and sentence effects are mixed).

## Results: Test 2 (text to speech)

*The newer voice model was understood more often.*

| Voice model | Clips | Passed (2 of 3 listeners) | Scribe | Muse | SenseVoice |
|---|---|---|---|---|---|
| eleven_v3 | 24 | 88.9% | 93.1% | 78.5% | 68.8% |
| eleven_multilingual_v2 | 24 | 77.8% | 87.5% | 71.5% | 64.6% |

### Human check of the automatic grader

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

## Takeaways

1. Scribe v3 kept the most key phrases. The language hint made little difference.
2. Numbers were hard for every setting (47% to 83%).
3. Models fail in different ways: Muse sometimes translates, romanizes or refuses, which a single
   error rate does not explain.
4. The newer voice model did better: with eleven_v3 the panel caught every key phrase in 18 of 24
   clips, against 14 of 24 for eleven_multilingual_v2.

5. Voices stumbled on context-dependent readings (还, 乐) and on a mixed letter-number code. The
   automatic grader agreed with human listeners on most clips (kappa 0.86).

## Limitations

- Small set: 30 recordings, 5 per category. Differences of a few points are not meaningful.
- The approved noun list, six added key phrases and the revised grading rules were chosen after
  seeing first results. Scores rose for the five settings we had scored under both rule sets.
- Key phrases cover only chosen words, so errors elsewhere can still pass.
- Inkling's first run scored 66.7% mainly because 17 of 30 transcripts used Traditional characters, which
  the grader counts as wrong (converted to Simplified it scores 82.8%). Adding one prompt sentence asking
  for Simplified characters gave 84.4%. That sentence was added after seeing results, and Muse's prompt lacks it.
- The grader does not convert Traditional characters; this also slightly lowers eleven_multilingual_v2
  (77.8% -> 79.9% if converted).
- The grader only sees transcripts, so it cannot judge tone or pronunciation directly.
- Test 2 uses one voice, and one of its listeners (Scribe) comes from the same company as the
  voices. Failures can come from the listener as well as the voice.
- Test 2 skips the sentences that were hardest for the listeners, so it is an easier set.

## Next steps

More speakers and sentences, a second bilingual reviewer for the key phrases, more voices and
voice providers, and other language pairs.
