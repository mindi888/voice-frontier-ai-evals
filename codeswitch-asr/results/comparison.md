# Code-switching ASR results

| Setting | Tasks run | Critical spans | MER (lower is better) | Switch points |
|---|---|---|---|---|
| v3-auto | 30/30 | 90.0% | 8.1% | 84.4% |
| v3-zh-en | 30/30 | 90.6% | 8.1% | 87.8% |
| v2-auto | 30/30 | 84.4% | 13.8% | 69.3% |
| sensevoice | 30/30 | 60.6% | 25.8% | 49.4% |

## By category (critical spans)

| Category | v3-auto | v3-zh-en | v2-auto | sensevoice |
|---|---|---|---|---|
| alternational | 100% | 100% | 93% | 80% |
| critical-entity | 90% | 80% | 80% | 47% |
| numbers | 83% | 83% | 77% | 47% |
| near-homophone | 100% | 100% | 90% | 70% |
| loanword-brand | 77% | 90% | 77% | 40% |
| polyphonic | 90% | 90% | 90% | 80% |

## Missed critical spans

**alt03**: Can you send me the slides, 就是昨天老板改过的那个版本， before lunch?

- **sensevoice** missed before lunch: `Can you send me the slides就是昨天老板改过的那个版本不 lunch.`

**alt04**: 我修了一个晚上， and it turns out the config file was wrong, 真的气死我了。

- **v2-auto** missed 修了一个晚上: `我修了一个网站，And it turns out the config file was wrong。真的气死我了。 嗯。`
- **sensevoice** missed 修了一个晚上, 气死我了: `Wasula Ikowaan, and it turns out the config file was wrong, Dun T Sua.`

**ent01**: 你的订单号是 K7Q29B, 请在 Friday 之前确认。

- **sensevoice** missed Friday: `你的订单号是 K7q29 B请在 fri之前确认。`

**ent02**: Your flight is CA981, 在二十三号登机口登机， boarding at 7:40.

- **sensevoice** missed 二十三号: `Your flight is C, A 9,8,1. Zi A Shi Shangha Denkiko Denki boarding at 7,40.`

**ent03**: 请把钱转到 the account ending in 4417, 收款人是王丽华。

- **v3-auto** missed 王丽华: `请把钱转到 the account ending in 4417，收款人是王怡华。`
- **v3-zh-en** missed 王丽华: `请把钱转到 the account ending in 4417，收款人是王怡华。`
- **v2-auto** missed 王丽华: `嗯哼。请把钱转到 the account ending in 4417，收款人是王奕华。`
- **sensevoice** missed 王丽华: `Qing把钱转到 the account ending in 4,4,1,7.收款人是 Wang Yihua.`

**ent04**: Please email 张伟老师， his address is zhang.wei@cornell.edu.

- **v3-zh-en** missed 张伟: `Please email Zhang Wei老师。His address is zhang dot wei at cornell dot edu。`
- **v2-auto** missed 张伟: `Please email Zhang Wei 老师，his address is zhang.wei@cornell.edu。`
- **sensevoice** missed 张伟, zhang.wei@cornell.edu: `Please email Zhang Wei La. His address is Zhang Dawei at Cor dot E, D U.`

**ent05**: 我的验证码是 8315, 你帮我输一下。

- **sensevoice** missed 8315: `我的验证码是A three onefi，你帮我输一下。`

**hom01**: he said他是对的。

- **v2-auto** missed 他是对的: `He said tacitly the`
- **sensevoice** missed 他是对的: `He said,他是对.`

**hom05**: 老师说这个 deadline 不能再 push 了。

- **sensevoice** missed deadline, push: `老师说这个单栏不能再破损。`

**loan01**: 帮我打开 Notion 里的 sprint board。

- **v3-auto** missed sprint board: `帮我打开 Notion 里的 Springboard。`
- **v3-zh-en** missed sprint board: `帮我打开 Notion 里的 Springboard。`
- **v2-auto** missed sprint board: `帮我打开 Notion 里的 Springboard。`
- **sensevoice** missed Notion, sprint board: `帮我打开no里的 springboard。`

**loan02**: Order me a 珍珠奶茶 from 喜茶， less ice.

- **sensevoice** missed 珍珠奶茶, 喜茶, less ice: `Order me a Zju奶茶 from Xica. Let's ice.`

**loan03**: 我在 Spotify 上听到一首歌，是 Taylor Swift 唱的。

- **sensevoice** missed Taylor Swift: `我在spotify上听到了一首歌是 Taylorylor swift唱的。`

**loan05**: We should try 海底捞 this weekend, the one near 法拉盛。

- **v3-auto** missed 海底捞, 法拉盛: `We should try Haidilao this weekend, the one near Falashan.`
- **v2-auto** missed 海底捞, 法拉盛: `We should try Hai Di Lao this weekend, the one near Falasheng.`
- **sensevoice** missed 海底捞, 法拉盛: `We should try Ha Di Lao this weekend. The one near Fasn.`

**num01**: 我要三份，不是thirty。

- **v3-auto** missed 三份: `我要3 phone，不是30。`
- **v3-zh-en** missed 三份: `我要3 phone，不是 30。`
- **sensevoice** missed 三份, 不是thirty: `我要 sun phone不是3hirty。`

**num02**: The meeting moved to 下午三点半， room 402.

- **v2-auto** missed 下午三点半: `The meeting moved to Xiawu Sandian Ban, room 402.`
- **sensevoice** missed 下午三点半: `The meeting moved to Xiau Sanyian B, room 4,02.`

**num04**: Take 两片， every eight hours, 饭后吃。

- **v3-auto** missed 两片: `Take Nan Pian every 8 hours，饭后吃。`
- **v3-zh-en** missed 两片: `Take Nan Pian every 8 hours，饭后吃。`
- **v2-auto** missed 两片, 饭后: `Take Nan Pian every eight hours.`
- **sensevoice** missed 两片, 饭后: `Take Nampian every8 hours. for Ho2.`

**num05**: 我们组一共 fifteen people, 但是只来了九个。

- **sensevoice** missed fifteen people: `我们组一共5 people，但是只来了9个。`

**poly05**: The 重庆 trip was fun, but the 背包太重了。

- **v3-auto** missed 重庆: `The Chongqing trip was fun, but the背包太重了。`
- **v3-zh-en** missed 重庆: `The Chongqing trip was fun, but the背包太重了。`
- **v2-auto** missed 重庆: `The Chongqing trip was fun, but the背包太重了。`
- **sensevoice** missed 重庆, 背包太重了: `The Chongqing trip was fun, but the背包太重.`

