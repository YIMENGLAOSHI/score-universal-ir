# 《潮生》v2：谱面返工与音频链路的经验沉淀

> 适用范围：`compositions/chaosheng_v2.py` → `artifacts/chaosheng-v2/` 这条线，
> 以及所有「score.txt → MIDI → 采样音源 → 母带」的管弦作品。
> 记录的是 v2 返工（v1 → v5）里**实际踩到并修掉的坑**，不是设计宣言。

## 0. 链路一张图

```
compositions/chaosheng_v2.py          生成谱面（曲式/调性/配器/动作层）
        │  scoreir/action.py          动作层：小节内音型、对位、打击乐型
        ▼
artifacts/chaosheng-v2/score.txt      唯一事实源（309 小节 / 55 声部）
        │  tools/chaosheng_v2_midi.py
        ▼
artifacts/chaosheng-v2/master/midi/   每乐章 4 份单端口 MIDI + channels.json
        │  tools/chaosheng_sf_render.py   （tinysoundfont + GeneralUser-GS.sf2）
        ▼
/tmp/.../raw/chaosheng-mv{1..3}-raw.wav   每乐章 4 个 port stem 按块相加
        │  tools/chaosheng_master_stream.py
        ▼
mastered/chaosheng-mv{1..3}-master.wav    分块 EQ → 增益 → 真峰值限幅
        │  ffmpeg concat + libmp3lame -b:a 192k
        ▼
chaosheng-v2-master.mp3
```

依赖：`tinysoundfont` 用 `pip install --no-deps tinysoundfont` 装（带依赖会把
numpy 一起换掉），`soundfile` 直接 `pip install soundfile`。渲染全程单进程
（`workers=1`），4.3G 内存下逐 port、逐乐章跑，峰值内存不随曲长增长。

## 1. 音频断断续续：`d=` 的单位是全音符

**症状**：整曲每 ~2 秒断一次，每次 0.3–0.7 秒；第一乐章 4/4 ♩=120 一小节正好
2 秒 —— 也就是**每小节线处声音就没了**。

**定位**：`ffmpeg -af silencedetect=noise=-50dB:d=0.3` 数出 221 处静音；
再看 MIDI 事件，第 1 小节所有 note-off 都在 476 tick 内（小节长 1920 tick），
即一小节的音全挤在第 1 拍。

**根因**：`score.txt` 里 `d=` 以**全音符**为单位（`d=1/8` 是八分音符，
`d=1` 是全音符），`tools/chaosheng_v2_midi.py` 却直接把它当「四分音符数」用，
音符时值和小节内时间推进都只有正确值的 1/4。

**修法**：解析时 `dur_q = Fraction(d) * 4.0`（换算成四分音符数，1 个四分音符
= PPQ tick）。修完每小节音符覆盖到 1902/1920 tick。

**教训**：任何把 `score.txt` 转成时间轴的脚本，都要先确认 `d=` 的单位；
仓库里 `score_lint.py` 的 `_bar_length` 也按全音符算，可以对照。

## 2. 连奏音符不要按比例截短

原实现 `dur = round(d * PPQ * 0.94)`：短音无所谓，长音（全音符、附点二分）
会被砍掉 6% —— 在慢乐章里就是每小节尾巴上露白。改成**固定气口**：
连奏 `dur = max(full - 18, full * 0.88)`（18 tick ≈ 19 ms，够分句又不吞音），
断音仍保留 `0.45` 的比例。长音要「连」就让它真的连到下一拍。

## 3. 采样渲染与母带不是嫌疑犯

`chaosheng_sf_render.py` 按 port 渲染 stem 再按块相加，块边界在 4096 帧处
无缝；`chaosheng_master_stream.py` 只有 EQ、线性增益和 tanh 软膝限幅，没有
噪声门。排查时先看 MIDI 时间轴，别一上来改母带。

复测口径（交付前必跑）：

```bash
ffmpeg -i out.mp3 -af silencedetect=noise=-50dB:d=0.3 -f null - 2>&1 | grep -c silence_start
ffmpeg -i out.mp3 -filter_complex ebur128=peak=true -f null - 2>&1 | tail -12
```

正常音乐里不该每小节都有 ≥0.3s 静音；剩下的静音只应是乐章结尾的余音。

## 4. 谱面侧：评审指出的五处真问题

| 问题 | 根因 | 修法 |
| :--- | :--- | :--- |
| 弱音器记号只印出 `con` / `senza` | `scoreir/engine.py` 的 `split_events` 用 `line.split()`，`text="con sord."` 被空格拆成两个 token，`sord.` 当成新 surface | 引号感知分词 `_TOKEN_RE`，并剥掉属性值两端引号；全谱 69 处完整印出 `con sord.` / `senza sord.` |
| 低音提琴几乎每页一条跨两小节长连线 | 连线按小节硬套模板，还跨休止符 | 只在慢板与 pp 尾声的长音上按乐句连，遇休止就断；全曲 41 处 |
| m.93 乐队 fff、合唱只有 mf | 合唱力度没跟着全奏段走 | 合唱提到 ff；m.99–100 标 `dim.` 接 m.101 的 pp 尾声 |
| m.101 从 fff 直接跳 pp | 缺渐弱过渡 | 同上，补 2 小节 dim. |
| 合唱四部齐唱像「集体朗诵」 | 四部同节奏同歌词 | 男女声按四小节乐句轮唱：一方唱词，另一方整小节长音铺底（铺底不配歌词），尾声保留四部轻声齐唱 |

另外两项是「减法」而不是「加东西」：全奏段砍掉 12 个声部、第一乐章中段加 p
级喘息、第二乐章中段让内声部走动、色彩乐器只在再现与尾声保留、第三乐章
fff 之后加 8 小节 pp 尾声（弦乐 + 合唱 + 管钟 + 一记单响的锣）。

## 5. v5 交付实测

| 项 | 数值 |
| :--- | :--- |
| 总谱 | 3 册 47 页（19 / 12 / 16） |
| 分谱 | 55 份 455 页（上一版 511 页） |
| 审计 | 6 条告警（齐唱写法留下的平行五八度） |
| 音频 | 13 分 50 秒，192k MP3 |
| 响度 | -16.3 LUFS，真峰值 -1.2 dBTP，LRA 12.5 LU |
| 三乐章 | -14.8 / -17.7 / -15.4 LUFS |
| 静音段（-50dB/0.3s） | 3 处（仅乐章结尾余音） |

## 6. 复现命令

```bash
python compositions/chaosheng_v2.py
python tools/chaosheng_v2_midi.py --score artifacts/chaosheng-v2/score.txt \
    --out artifacts/chaosheng-v2/master/midi
python tools/chaosheng_sf_render.py --sf soundfonts/GeneralUser-GS.sf2 \
    --midi-dir artifacts/chaosheng-v2/master/midi --out /tmp/cs/raw
python tools/chaosheng_master_stream.py --raw-dir /tmp/cs/raw \
    --out-dir /tmp/cs/mastered --target -16 --ceiling -1.0
```
