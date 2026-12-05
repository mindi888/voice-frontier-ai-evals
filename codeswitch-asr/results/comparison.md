# Code-switching ASR results

| Setting | Tasks run | Critical spans | MER (lower is better) | Switch points |
|---|---|---|---|---|
| v3-auto | 30/30 | 90.0% | 8.1% | 84.4% |
| v3-zh-en | 30/30 | 90.6% | 8.1% | 87.8% |
| v2-auto | 30/30 | 84.4% | 13.8% | 69.3% |

## By category (critical spans)

| Category | v3-auto | v3-zh-en | v2-auto |
|---|---|---|---|
| alternational | 100% | 100% | 93% |
| critical-entity | 90% | 80% | 80% |
| numbers | 83% | 83% | 77% |
| near-homophone | 100% | 100% | 90% |
| loanword-brand | 77% | 90% | 77% |
| polyphonic | 90% | 90% | 90% |

## Missed critical spans

**alt04**: 我修了一个晚上， and it turns out the config file was wrong, 真的气死我了。

- **v2-auto** missed 修了一个晚上: `我修了一个网站，And it turns out the config file was wrong。真的气死我了。 嗯。`

**ent03**: 请把钱转到 the account ending in 4417, 收款人是王丽华。

- **v3-auto** missed 王丽华: `请把钱转到 the account ending in 4417，收款人是王怡华。`
- **v3-zh-en** missed 王丽华: `请把钱转到 the account ending in 4417，收款人是王怡华。`
- **v2-auto** missed 王丽华: `嗯哼。请把钱转到 the account ending in 4417，收款人是王奕华。`

**ent04**: Please email 张伟老师， his address is zhang.wei@cornell.edu.

- **v3-zh-en** missed 张伟: `Please email Zhang Wei老师。His address is zhang dot wei at cornell dot edu。`
- **v2-auto** missed 张伟: `Please email Zhang Wei 老师，his address is zhang.wei@cornell.edu。`

**hom01**: he said他是对的。

- **v2-auto** missed 他是对的: `He said tacitly the`

**loan01**: 帮我打开 Notion 里的 sprint board。

- **v3-auto** missed sprint board: `帮我打开 Notion 里的 Springboard。`
- **v3-zh-en** missed sprint board: `帮我打开 Notion 里的 Springboard。`
- **v2-auto** missed sprint board: `帮我打开 Notion 里的 Springboard。`

**loan05**: We should try 海底捞 this weekend, the one near 法拉盛。

- **v3-auto** missed 海底捞, 法拉盛: `We should try Haidilao this weekend, the one near Falashan.`
- **v2-auto** missed 海底捞, 法拉盛: `We should try Hai Di Lao this weekend, the one near Falasheng.`

**num01**: 我要三份，不是thirty。

- **v3-auto** missed 三份: `我要3 phone，不是30。`
- **v3-zh-en** missed 三份: `我要3 phone，不是 30。`

**num02**: The meeting moved to 下午三点半， room 402.

- **v2-auto** missed 下午三点半: `The meeting moved to Xiawu Sandian Ban, room 402.`

**num04**: Take 两片， every eight hours, 饭后吃。

- **v3-auto** missed 两片: `Take Nan Pian every 8 hours，饭后吃。`
- **v3-zh-en** missed 两片: `Take Nan Pian every 8 hours，饭后吃。`
- **v2-auto** missed 两片, 饭后: `Take Nan Pian every eight hours.`

**poly05**: The 重庆 trip was fun, but the 背包太重了。

- **v3-auto** missed 重庆: `The Chongqing trip was fun, but the背包太重了。`
- **v3-zh-en** missed 重庆: `The Chongqing trip was fun, but the背包太重了。`
- **v2-auto** missed 重庆: `The Chongqing trip was fun, but the背包太重了。`

