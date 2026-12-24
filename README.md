# 批量视频转文字：小红书、B 站、抖音、快手、视频号、TikTok、YouTube

**Bulk video transcripts for YouTube, TikTok, Bilibili, Douyin, Xiaohongshu (RedNote), Kuaishou and WeChat Channels.** [English guide below](#english)

贴一批视频链接，几个平台混着也行；或者给一个博主，取他最近 N 条。每条视频出一份带时间的逐字稿（Markdown），另有一张总表：标题、链接、时长、字数、有没有稿、为什么没有。

一个 Python 文件，不用装别的包，不用下载视频，也不用登录平台、扫码或 Cookie。先报价再转，花多少有上限，断了接着跑，同一条不扣两次。数据来自 [DataXAPI](https://dataxapi.com/zh/?ref=gh-bulk-video-transcripts)，按次付费，失败不收费。

[免费拿 Key：试用最多 333 次，不用绑卡](https://dataxapi.com/zh/signin/?button=gh-bulk-video-transcripts) · [各平台对照](#各平台能不能转多少钱) · [多少钱](#多少钱) · [English](#english)

## 跑出来是这样

2026-12-24 真跑的一批：[examples/links.txt](examples/links.txt) 里六个平台各一条，用了 1 分 44 秒，一共 $0.0654。

| 平台 | 标题 | 时长 | 字数 | 有没有稿 | 稿子来源 |
|---|---|---:|---:|---|---|
| 抖音 | SpaceX星舰实现一塔双捕 | 0:26 | 101 | 有 | 识别语音 |
| 小红书 | 一个月40，还听不了一首完整的歌？ | 3:33 | 1081 | 有 | 识别语音 |
| B站 | 请注意，这不是科幻片，这是真实世界的下一个版本.... | 1:47 | 94 | 有 | 识别语音 |
| 快手 | 宝爸宝妈们申领2026年度育儿补贴了吗？ | 0:37 | 187 | 有 | 识别语音 |
| TikTok | Another huge week of discovery and progress at @NASA! | 1:51 | 313 | 有 | 平台字幕 |
| YouTube | Who Can Be a NASA Astronaut? Myth or Fact | 1:04 | 128 | 有 | 平台字幕 |

小红书那一条的稿子，开头是这样：

```text
# 一个月40，还听不了一首完整的歌？

小红书 · 36氪 · 2026-12-17 18:13 · 3:33 · 1081 字 · 识别语音
https://www.xiaohongshu.com/explore/6b23b5c9000000001201f528

[0:00] 音乐吃相太难看了，一首歌只能听个10秒钟。要不是周杰伦在，音乐128我开它。……

[0:41] 根据艾媒咨询的调查，音乐平台24%的用户长期付费。58%的用户按需付费，……
```

没有稿的也在表里，写明原因，比如“TikTok 上这条视频没有字幕”“没人说话（只有音乐或环境声）”“不是视频，是图文”。

## 三步跑起来

**让 AI 替你跑**（Claude Code、Codex、WorkBuddy 都行），把这句话发给它，方括号里换成你的：

> 把 https://github.com/data-x-api/bulk-video-transcripts 下载到我的用户目录，读它的 README。我要把这些视频转成文字：［贴链接，或一个博主的主页链接加“最近 20 条”］。先加 `--plan` 告诉我最多花多少，我同意了再跑。命令被掐断就原样再跑一次，会接着来。跑完给我看总表，没有稿的说明原因。

**自己跑**，Python 3.9 以上（Windows 把 `python3` 换成 `py`，`cp` 换成 `copy`）：

```bash
git clone https://github.com/data-x-api/bulk-video-transcripts && cd bulk-video-transcripts
cp .env.example .env                                     # 填 Key：https://dataxapi.com/zh/signin/?button=gh-bulk-video-transcripts
python3 transcripts.py --plan --file examples/links.txt  # 最多花多少，不转
python3 transcripts.py --file examples/links.txt         # 转
```

不想下载代码，装了 [uv](https://docs.astral.sh/uv/) 的一条命令就能跑，`.env` 和输出都在当前文件夹：

```bash
uvx bulk-video-transcripts --plan "https://www.douyin.com/video/7722296509961620770"   # 最多花多少，不转
uvx bulk-video-transcripts --creator "主页链接" --latest 20                             # 也可以 pipx install bulk-video-transcripts
```

换成你自己的：

```bash
# 直接贴链接，几个平台混着；链接两边加英文引号，带 ? 的才不会被终端认错
python3 transcripts.py 'https://www.xiaohongshu.com/explore/…' 'https://www.bilibili.com/video/BV…' 'https://v.douyin.com/…'

# 链接多，写进一个文件，一行一条；App 里“分享”复制出来的整段文字也认
python3 transcripts.py --file links.txt --out 十月选题

# 一个博主最近 20 条：给主页链接，或他任意一条视频的链接
python3 transcripts.py --creator 'https://space.bilibili.com/8047632' --latest 20 --out B站弹幕网
```

## 各平台能不能转，多少钱

2026-12-24 每个平台都拿真视频试过，价格是当天的，每次运行时从[线上目录](https://dataxapi.com/zh/pricing/?ref=gh-bulk-video-transcripts)读现价。

| 平台 | 稿子从哪来 | 一条的价格 | 3 分钟的视频 | 链接长什么样 | 给一个博主取最近 N 条 |
|---|---|---|---:|---|---|
| 小红书 | 笔记自带字幕就用字幕，没有就识别语音 | $0.02；识别语音每分钟另加 $0.0038 | 最多 $0.0314 | `xiaohongshu.com/explore/…`、`xhslink.com/…` | 主页链接 |
| B 站 | 识别语音 | $0.004，每分钟加 $0.0038 | $0.0154 | `bilibili.com/video/BV…`、`b23.tv/…` | `space.bilibili.com/数字` |
| 抖音 | 识别语音 | $0.002，每分钟加 $0.0038 | $0.0134 | `douyin.com/video/…`、`v.douyin.com/…` | 主页链接 |
| 快手 | 识别语音 | $0.002，每分钟加 $0.0038 | $0.0134 | `kuaishou.com/short-video/…`、`v.kuaishou.com/…` | 他任意一条视频的链接 |
| 视频号 | 识别语音 | $0.02，每分钟加 $0.0038 | $0.0314 | `weixin.qq.com/sph/…` | 他任意一条视频的分享链接，或 `v2_…@finder` 编号 |
| TikTok | 平台字幕 | $0.002，单条链接查标题另加 $0.002 | $0.004 | `tiktok.com/@…/video/…`、`vm.tiktok.com/…` | `tiktok.com/@名字` |
| YouTube | 平台字幕，自动生成的也算 | $0.002，单条链接查标题另加 $0.001 | $0.003 | `youtube.com/watch?v=…`、`youtu.be/…`、`/shorts/…` | `youtube.com/@名字`，加 `/shorts` 取 Shorts |

不到一分钟按一分钟算。列一个博主的作品，每页另算：抖音、B 站、TikTok、YouTube $0.002，小红书、快手、视频号 $0.02。

### 小红书视频怎么转文字

把笔记链接或整段分享文字贴进去就行，图文笔记会写明“不是视频，是图文”。实测 36氪 一条 3 分 33 秒的视频，转出 1,081 字，$0.0352。

### B 站视频怎么提取文案

贴 BV 链接。长视频也能转，最长 2 小时：先交上去，工具接着转别的，好了自己来取。实测一条 11 分钟的，4,347 字。多 P 视频只转第 1 P。

### 抖音、快手视频批量提取文案

贴 App 里复制出来的分享文字。要一个博主的全部作品，抖音给主页链接，快手给他任意一条视频的链接。只做抖音、还要点赞评论收藏这些数字的，用 [douyin-user-videos-export](https://github.com/data-x-api/douyin-user-videos-export)。

### 视频号视频转文字

视频号里点“分享”复制链接，`weixin.qq.com/sph/` 开头。实测上海博物馆最近 4 条：3 条有稿（503、611、458 字），1 条是图文，已写明，一共 $0.1218。

### TikTok、YouTube 字幕批量导出

取的是平台自己的字幕，视频没有字幕就没有稿。要指定语言加 `--captions en`；要英文的表头和提示加 `--en`。

## 出来的文件

都在 `out/`（用 `--out` 换）：

| 文件 | 是什么 |
|---|---|
| `index.csv` | 总表，Excel 直接双击打开。平台、作者、标题、链接、发布时间、时长、字数、有没有稿、为什么没有、稿子来源、字幕语言、文件名 |
| `平台-编号.md` | 每条视频一份，标题、作者、时间、链接在上面，正文每半分钟左右一段，带时间 |
| `all.md` | 全部合在一起，适合直接交给 AI |
| `平台-编号.srt` | 加了 `--srt` 才有，字幕文件 |

交给 AI 可以这样说：“读 `out/all.md`，把每条的开头 3 句、讲了哪几个点、结尾怎么收，各列一行；再挑出至少三条里都出现的说法，标明是哪几条。”

## 断了、没转完怎么办

用同一条命令再跑一次。

- 每个请求发出前，先在 `out/.progress.sqlite3` 里记下编号和最高价；断线、关机、被掐断，下次用同一个编号去取回，不会扣两次。隔天再跑，取过的也不再花钱。
- 2026-12-24 从这个仓库重新下载试过：另外六条视频，中途强行掐断两次，第三次补完，一共 $0.0654，正好是六条各转一次的钱，逐个请求核对过扣费。
- 总表里“这次没取到”“还没取”的，再跑就补；写着“没有”的不会重问，确实想再问一遍加 `--refresh`。
- 博主发了新视频，加 `--refresh` 再跑，只转新的。

## 多少钱

| 要转的 | 最多 |
|---|---:|
| 抖音或快手 100 条，每条 3 分钟 | $1.34 |
| B 站 100 条，每条 3 分钟 | $1.54 |
| 小红书或视频号 100 条，每条 3 分钟 | $3.14 |
| TikTok 或 YouTube 一个账号最近 100 条 | $0.20，加列作品 |

- `--plan` 只报价，一分钱不花。没加它直接跑的，也先打印最多花多少，再开始列作品、转文字。给了博主的，写明列作品每页多少、最近 N 条最多多少；作品多长要跑起来才知道，先按 5 分钟以内算，更长的按实际分钟数。已经取过的算 0。
- Key 只发给 `api.dataxapi.com`。
- `--max-spend` 是这个输出文件夹一共最多花多少美元，默认 0.50，重跑多少次都算在一起。到了就停，写明还差哪几条。
- 每次跑完，屏幕上写着这次花了多少、这个文件夹一共多少。

## 全部参数

| 参数 | 默认 | 意思 |
|---|---|---|
| `--file links.txt` | | 链接写在文件里，`#` 开头的行不算 |
| `--creator 链接` | | 一个博主，可以写几次 |
| `--latest 20` | 10 | 每个博主取最近几条，图文不算 |
| `--out 文件夹` | `out` | 换一批视频就换一个文件夹 |
| `--max-spend 2` | 0.50 | 这个文件夹最多花多少美元 |
| `--plan` | | 只报价 |
| `--refresh` | | 重新看主页有没有新视频，没有稿的再问一遍 |
| `--srt` | | 另存 SRT 字幕 |
| `--captions en` | | YouTube、TikTok 要哪种语言的字幕 |
| `--parallel 4` | 2 | 同时转几条，充过值的账户可以到 8 |
| `--en` | | 英文的提示和表头 |

## 常见问题

**语音识别准吗？** 口播、讲解类的基本能直接用；人名、品牌名、方言和背景音乐很响的地方会有错字，引用前对一眼原视频，稿子里带着时间，好找。

**没有字幕的视频能转吗？** 小红书、B 站、抖音、快手、视频号都能，直接识别语音。TikTok、YouTube 用平台自己的字幕。

**能不能只转本地的视频文件？** 这个工具只收平台链接。

**转出来的文案能直接发吗？** 文案的版权归作者。拿来研究选题、结构、说法没问题，要转载或改写发布，先问作者。

**加一个平台？** 在 `transcripts.py` 开头的 `PLATFORMS` 里照样子加一段。改完跑 `python3 test_transcripts.py`，全在本机，不连外网、不花钱，半分钟以内。

每天盯同行发了什么：[social-media-monitor](https://github.com/data-x-api/social-media-monitor)。各平台全部接口：[DataXAPI](https://dataxapi.com/zh/apis/?ref=gh-bulk-video-transcripts)。

## English

Paste a batch of video links, from several platforms at once, or name a creator and take their latest N videos. You get one Markdown transcript per video, with timestamps, and one table: title, link, length, words, whether there is a transcript and, if not, why.

One Python file, 3.9+, standard library only. Nothing is downloaded and no platform login or cookies are needed. It quotes before it spends, stops at a limit you set, and picks up where it stopped without paying twice. Data comes from [DataXAPI](https://dataxapi.com/?ref=gh-bulk-video-transcripts): pay per call, failed calls are not charged.

```bash
git clone https://github.com/data-x-api/bulk-video-transcripts && cd bulk-video-transcripts
cp .env.example .env      # your key: https://dataxapi.com/signin/?button=gh-bulk-video-transcripts
python3 transcripts.py --en --plan --file examples/links.txt     # the most it can cost
python3 transcripts.py --en --file examples/links.txt            # run it
```

[Get a key: free trial, up to 333 calls, no card](https://dataxapi.com/signin/?button=gh-bulk-video-transcripts). On Windows use `py` for `python3` and `copy` for `cp`.

### A real run

`python3 transcripts.py --en --creator https://www.tiktok.com/@nasa --latest 5 --out nasa`, December 24, 2026:

```text
3 with a transcript, 2 without.
  TikTok · What does a star being born sound like? : TikTok has no captions for this video
  TikTok · 2026 is one for the history books 🥹💫 #NA: TikTok has no captions for this video
This run cost $0.012; this folder $0.012 in all. In nasa/: index.csv is the table, all.md has everything.
```

The table it wrote:

| published (UTC) | title | length | words | transcript | why not |
|---|---|---:|---:|---|---|
| 2026-12-22 22:32 | 2026 was one for the history books. Astronauts around the M… | 2:24 | 325 | yes | |
| 2026-12-21 22:30 | What does a star being born sound like? ✨ We turned X-ray d… | 0:36 | | no | TikTok has no captions for this video |
| 2026-12-18 18:54 | NASA is closing out 2026 with plenty to celebrate! 🌌 James … | 1:52 | 294 | yes | |
| 2026-12-14 16:31 | This year, we went farther into space than ever before. Art… | 0:46 | 108 | yes | |
| 2026-12-14 15:15 | 2026 is one for the history books 🥹💫 #NASA #2026recap #year… | 1:13 | | no | TikTok has no captions for this video |

The mixed batch in [examples/links.txt](examples/links.txt), one video from each of six platforms, took 1 minute 44 seconds and cost $0.0654; all six came back with a transcript.

### Platforms and prices

Every platform was tried on real videos on December 24, 2026. The script reads the current price from the [live catalog](https://dataxapi.com/pricing/?ref=gh-bulk-video-transcripts) on each run.

| Platform | Where the text comes from | Price per video | Links | A creator's latest N |
|---|---|---|---|---|
| YouTube | Captions, auto-generated ones included | $0.002; +$0.001 for the title of a single link | `watch?v=`, `youtu.be/`, `/shorts/` | `youtube.com/@name`, or `/@name/shorts` |
| TikTok | Captions | $0.002; +$0.002 for the title of a single link | `tiktok.com/@…/video/…`, `vm.tiktok.com/…` | `tiktok.com/@name` |
| Bilibili | Speech recognition | $0.004 + $0.0038 a minute | `bilibili.com/video/BV…`, `b23.tv/…` | `space.bilibili.com/<number>` |
| Douyin | Speech recognition | $0.002 + $0.0038 a minute | `douyin.com/video/…`, `v.douyin.com/…` | Profile link |
| Kuaishou | Speech recognition | $0.002 + $0.0038 a minute | `kuaishou.com/short-video/…` | A link to any of their videos |
| Xiaohongshu (RedNote) | The note's own captions, else speech recognition | $0.02; + $0.0038 a minute when speech is recognized | `xiaohongshu.com/explore/…`, `xhslink.com/…` | Profile link |
| WeChat Channels | Speech recognition | $0.02 + $0.0038 a minute | `weixin.qq.com/sph/…` | A share link of any of their videos |

A part of a minute counts as one. Listing a creator's videos costs $0.002 a page on YouTube, TikTok, Bilibili and Douyin, and $0.02 on the other three. Speech recognition takes videos up to 2 hours long.

### Common jobs

```bash
# YouTube: transcripts of a channel's latest 50 videos, with SRT files
python3 transcripts.py --en --creator https://www.youtube.com/@NASA --latest 50 --srt --out nasa-youtube

# TikTok: a list of links in a file, one per line
python3 transcripts.py --en --file links.txt --out october

# Captions in a given language. Keep the quotes: many terminals trip over a ? in a link
python3 transcripts.py --en --captions es 'https://www.youtube.com/watch?v=…'
```

### What to know

- **If it is cut off**, run the same command again. Every request's ID and top price are saved before it is sent, so an answer that was lost is fetched again and not charged twice. On December 24 we killed a run of six videos twice; the third run finished it at $0.0654, the price of doing each once.
- **`--max-spend`** is the most the output folder may cost over all runs, $0.50 by default. When it is reached, the videos left are named.
- **`--plan`** quotes and spends nothing. A run without it also prints the most it can cost before it starts. For a creator it gives the price of a page of the list and the most the latest N videos can cost. How long they are is only known once it runs, so speech recognition is quoted for up to 5 minutes a video; longer ones are charged by the minute. What this folder already has counts as $0.
- **Your key** is sent to `api.dataxapi.com` only.
- **`--refresh`** looks for the creator's new videos and asks again for those without a transcript.
- **YouTube and TikTok** transcripts are the platforms' own captions: a video without captions has no transcript, and the table says so.
- **Files**: `index.csv`, one `.md` per video, `all.md` with everything for an AI to read, `.srt` with `--srt`.
- **Tests**: `python3 test_transcripts.py`, offline, half a minute.
- The words belong to whoever said them: ask before you republish.

## License

MIT
