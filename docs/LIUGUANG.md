# 《鎏光》—— 101 小节钢琴小品（D♭ 大调 · 修订版）

“优雅华丽”的一次尝试：声乐化的长线条、延伸和弦、半音中音、装饰音与宽琶音、
内声部对位。单乐章，**5 分 52 秒**，不靠加快与加音量制造高潮。

本版是按评审意见做的修订：**先修播放卡顿的根因，再把篇幅压进 5:30–6:00**，
高潮改用前面出现过的材料变形，混音加了一层厅堂混响。

## 1. 播放“一卡一卡”的根因与修复

### 诊断（样本级）

| 检查 | 结果 |
|---|---|
| `silencedetect`（−60 dB / 0.5 s） | 只有 347.9 s 之后的收尾静音；曲中无断口 |
| 逐样本跳变 | 旧成品 >0.25 的跳变 13 处，全部落在强起音（158/185/197/253/256/274/277/281/284/298/302/306/309 s），不是拼接点 |
| 三格式对比 | WAV / FLAC / MP3 解码后同一位置、同一形态 ⇒ 与编码无关 |
| 削波 / DC | 0 个削波样本；DC ≈ −2.7e−6（可忽略） |
| MIDI | note_on 1058 / note_off 1058，零长度 0，最大复音 6，452 个 tempo 事件，相邻速度比 ≤1.046 |
| 渲染日志 | 无丢音、无缓冲告警 |

三格式都卡、且不在文件层面留断口 ⇒ 问题在**渲染**，不在母带、编码或播放器。

### 根因

`perform.py` 在小节线上把 CC64 写成 **同一 tick 的 0 与 127**（换踏板），
旧版 `render_sampler` 把它当成“抬起再踩下”：凡起音落在换踏板前 0–30 ms 的音
（演奏层左手有 −19…−5 ms 的提前量），拿到的踏板区间是 `[旧 down, 换踏板 tick]`，
于是**起音后 15–28 ms 就开始 0.30 s 淡出**——每个小节线一道“缝”，听感就是卡顿。

同时旧模型只要踏板抬起就淡出，哪怕键还按着；这让跨小节的长音也被闷掉。

实测：**326/1058 个音**的尾巴在起音后 0.35 s 内被截断（3.56 s、7.12 s、10.75 s…
每个小节线两个音，左手低音 + 右手高音）。7.15 s 处的包络：−25 dB 起音 → 0.29 s 后
−53 dB → 再跳回 −31 dB。

### 修复（`tools/render_piano.py`）

1. **解析成踏板区间**：同一 tick 的 0→127 视为“换踏板”，不产生阻尼；
   只有真正的抬起才收尾。
2. **起音吸附**：起音落在换踏板前 60 ms 内时归入新区间（微时差不是换和声）。
3. **止音取较晚者**：`ring_end = max(键离时刻, 踏板抬起时刻)`——键还按着，抬踏板不该闷音。

### 修复前后（同一份演奏 MIDI，旧 113 小节版本）

| 指标 | 修复前 | 修复后 |
|---|---|---|
| 起音后 0.35 s 内被截断的音 | **326 / 1058** | **0** |
| 换踏板后 60 ms 的包络跌幅（中位） | −3.61 dB | −1.90 dB |
| 小节中部 60 ms 跌幅（中位，对照） | −0.35 dB | −0.43 dB |
| 10 ms 内包络跌 >8 dB 的“洞” | 37 处 | 7 处 |
| 7.15 s 处的包络 | −25 → −53 → −31 dB | −34 → −40 dB 平滑 |

新渲染器下“换踏板后 60 ms 仍有 −1.9 dB”是**真踏板动作**（旧和声在小节线被制音器收掉），
不是断口：同一位置小节中部只有 −0.4 dB，且没有任何音在起音后被截断。

A/B 试听：`liuguang-ab-before.mp3` / `liuguang-ab-after.mp3`（同一份 MIDI、同一段 6.5–14.5 s、
同一归一化电平）。

## 2. 曲式与调性

| 段 | 小节 | 时间 | 调性 | 织体 | 力度 |
|---|---|---|---|---|---|
| Intro | 1–6 | 0:00–0:21 | D♭ | 高音区落下的琶音 | pp |
| A | 7–22 | 0:21–1:14 | D♭ | 左手十度琶音 + 长线条 | p → mp |
| A′ | 23–36 | 1:14–1:58 | D♭ → B♭m | 八度低音 + 内声部三/六度 | mp → mf |
| B | 37–52 | 1:58–2:58 | B♭ 小调 | 合唱式和弦，旋律压低 | mp → f |
| Development | 53–72 | 2:58–4:01 | G♭ → **B（半音中音）** → D♭ | 八度四分推进 → 全宽八度 | mf → ff 前 |
| Climax | 73–84 | 4:01–4:43 | D♭（maj9 / ♭9 属） | A 主题扩大 + B 六度下行 | ff → mf |
| A″ | 85–94 | 4:43–5:18 | D♭ | 加厚柱式，主题安静回来 | mp → p |
| Coda | 95–101 | 5:18–5:52 | D♭ | 收束和弦 | p → pp |

调性弧：D♭ → B♭m（vi）→ G♭（IV）→ **B（♭VI，下方小三度的半音中音）** → D♭。
第 57–60 小节是全曲最亮的四小节：B 大调主七和弦，随后经 F♯7 回到 D♭。

修订相对上一版的删减：Intro 8→6，A′ 16→14，Development 24→20，A″ 12→10，Coda 9→7；
A 与 B 原样保留。总长 113→101 小节，404 s→351.6 s。

## 3. 动机

- **M1「鎏」**：上行三度后回落（F–A♭–G♭），第 1 小节交代，A 段每句开头都用；
- **M2「垂」**：六度下行（A♭–C / B♭–D♭），负责句尾落下；
- **M3「绕」**：B♭–A♭–G♭–A♭ 的回旋三音，只在中段与尾声做装饰性回旋。

动机覆盖 88/101 小节 = 87%（结构审计按“叹息/呼唤”两种音程型统计，
延伸和弦的跳进不进分子，所以比上一版的 90% 略低，不是材料变少）。

## 4. 高潮：旧材料的变形，不是新堆素材

| 小节 | 旋律来源 | 和声 | 手法 |
|---|---|---|---|
| 73 | **A 主题头 F–E♭–D♭** | D♭maj9 | 扩大时值、移高八度，F6 是全曲最高音，只出现一次 |
| 74 | A 续句轮廓 | G♭maj7 | 八度旋律 + 全宽左手 |
| 75 | A 句尾上行 | B♭m9 | 加九音，张力抬一级 |
| 76 | A 的回落 | **E♭7♭9** | 属功能上加 ♭9 |
| 77 | A 第二句头 | A♭7 | 半终止，留悬念 |
| 78–82 | **B 段六度下行** | D♭maj9 / B♭m9 / G♭maj7 / A♭7sus→A♭7 | 两段旧材料在这里合流；挂留解决再推一层 |
| 83–84 | M2「垂」 | D♭maj9 → D♭ | 退潮，交给 A″ |

和声上比 A 段多出的东西：maj9、m9、♭9 属和弦、sus4→3 的挂留解决，
以及 69–72 的 A♭ 属持续（四小节不换根音，只换色彩）。

分段实测响度（母带后）：−25.6 / −21.1 / −18.9 / −17.6 / −18.5 / **−13.6** / −21.2 / −25.2 LUFS。
climax 比发展段高约 5 dB，退潮干净。

## 5. 演奏层（`tools/perform.py` + `corpus/performance/liuguang-tempo.json`）

| 项 | 值 |
|---|---|
| tempo map | **42 个控制点**，逐拍写入 **404 个 `set_tempo`**，50.8–84.4 BPM，相邻速度比 ≤1.042 |
| 速度 | ♩=68–74（A）→ 78–80（A′）→ 65（B）→ 72–86（发展段加速）→ 74（climax 放宽）→ 70（A″）→ 50（尾声） |
| rubato | ±2.5%，4 小节周期 |
| velocity | 旋律 ×1.30、内声部 ×0.88、左手 ×0.79（跟随右手当小节力度）；小节重音 + 乐句弧 + ±4% 抖动 |
| 实测 | 右手 330 音：均值 79.2 / 35–126 / σ21.2；左手 630 音：均值 48.0 / 24–90 / σ14.4 |
| CC64 | **372 个事件**（每小节换踏板，抬起晚 25 ms） |
| 微时差 | 左手 −19…−5 ms、旋律 +10 ms、和弦 11 ms 滚奏 |
| 确定性 | 同一份输入跑两次逐字节一致 |

旋律与内声部的电平差从上一版的 ×1.22 / ×0.95 改为 ×1.30 / ×0.88，
右手均值从 74.7 提到 79.2，内声部让出约 1.3 dB。

## 6. 音频与母带

| 项 | 值 |
|---|---|
| 音源 | Salamander Grand Piano（CC-BY 3.0，16 锚点，tonejs mp3 镜像） |
| 渲染 | `tools/render_piano.py --backend sampler --pedal-from-midi`，48 kHz float，踏板区间模型 |
| 混响 | `tools/hall_reverb.py`：合成厅堂 IR，RT60 1.6 s，预延迟 22 ms，湿声 −18 dB，湿声高通 180 Hz |
| 母带 | `tools/master.py --lufs -18 --ceiling -1.0 --high-shelf 1.0 --mid-cut -0.5` → −19.29 LUFS；再 +1.3 dB + ffmpeg `alimiter`(0.880, 5 ms/40 ms) |
| 成品 | **−18.08 LUFS / −1.07 dBTP / LRA 18.1 LU**，48 kHz / 24-bit，351.6 s |
| 频谱 | 谱心 453 Hz，95% 滚降 934 Hz；6–12 kHz −64.9 dB（受 mp3 采样源限制） |
| 立体声 | 相关度 0.045（混响把干声的单声道感拉开了） |

## 7. 试听说明

| 时间 | 听什么 |
|---|---|
| 0:00–0:21 | 引子：高音区琶音与 M1，pp |
| 0:21–1:14 | A 主题第一次完整出现，左手十度琶音 |
| 1:14–1:58 | A′：长音下多出三/六度内声部，第 34 小节 F7 的 A♮ 拧一下色彩 |
| 1:58–2:58 | B：B♭ 小调，旋律压低，合唱式和弦 |
| 2:58–4:01 | 发展段：G♭ → **B 大调（57 小节，全曲最亮）** → 上升模进，69–72 停在 A♭ 属持续 |
| 4:01–4:43 | 高潮：A 主题头变成 F6，74–77 走 A 的续句，78–82 换成 B 的六度下行 |
| 4:43–5:18 | A″：主题安静回来，和声加九音 |
| 5:18–5:52 | 尾声：收束到 pp 的 D♭ |

30 秒试听 `liuguang-30s.mp3` 取 3:58–4:28：属持续 → 高潮第一句。

## 8. 验证

```
python -m scoreir.cli sem corpus/scores/piano/liuguang.txt        → 101 小节 / 667 事件，硬 0 警 0
python -m scoreir.cli structure corpus/scores/piano/liuguang.txt  → OK nocturne-medium，硬 0 警 0
python -m scoreir.cli motifs   corpus/scores/piano/liuguang.txt   → 覆盖 88/101 = 87%
python -m scoreir.cli roundtrip corpus/scores/piano/liuguang.txt --system piano → ok，fallback 0
python -m scoreir.cli playability corpus/scores/piano/liuguang.txt → 通过
python -m unittest tests.test_composition_liuguang                → 10 tests OK
```

## 9. 仍存在的限制

1. **单力度层采样**：Salamander 16 锚点、每锚点一份录音；层次靠 velocity 曲线、
   分声部力度、EQ 与踏板做出来，不是多力度采样。
2. **mp3 采样源**：6–12 kHz 只有 −64.9 dB，泛音不如无损库。
3. **踏板只有二态**：CC64 0/127，没有半踏板；本曲靠“每小节换得勤”。
4. **换踏板仍是一次 0.30 s 的线性淡出**：真实制音器不是线性，这一步是模型简化。
5. **rubato 是设计出来的**：正弦 + 控制点，可复现但没有真人演奏的不对称。
6. **混响是合成 IR**：不是真实厅堂测量，左右声道用不同噪声种子去相关。
7. **母带两段式**：`master.py` + ffmpeg `alimiter`，不是单链一次成型。
8. **PDF/PNG 由 headless Chrome 从 SVG 转换**，不是 LilyPond/MuseScore 刻版。
9. **结构审计的两条提示**：顶点按小节算 72.3%，略高于 55–72% 的推断窗口
   （按时间算 68.6%，在窗口内）；动机覆盖 87%，低于 90% 的推断阈值。
   两者都是“推断档位仅供参考”，本曲没有声明 form-spec。

## 10. 复现

```bash
python compositions/liuguang.py
python -m scoreir.cli compile corpus/scores/piano/liuguang.txt --system piano \
    --out corpus/ir/piano__liuguang.json
python -m scoreir.cli midi corpus/ir/piano__liuguang.json \
    -o examples/rendered_scores/liuguang/liuguang.mid
python tools/perform.py --midi examples/rendered_scores/liuguang/liuguang.mid \
    --score corpus/scores/piano/liuguang.txt \
    --tempo-json corpus/performance/liuguang-tempo.json \
    --out examples/rendered_scores/liuguang/liuguang-perform.mid \
    --map-json artifacts/liuguang/tempo-map.json
python tools/render_piano.py --backend sampler --samples /tmp/salamander/wav \
    --midi examples/rendered_scores/liuguang/liuguang-perform.mid --pedal-from-midi \
    --stem liuguang-piano-48k24 --out artifacts/liuguang/piano
python tools/hall_reverb.py artifacts/liuguang/piano/liuguang-piano-48k24.wav \
    artifacts/liuguang/reverb/liuguang-wet-48k24.wav --wet-db -18 --rt60 1.6
python tools/master.py artifacts/liuguang/reverb/liuguang-wet-48k24.wav artifacts/liuguang/master \
    --lufs -18 --ceiling -1.0 --high-shelf 1.0 --mid-cut -0.5
ffmpeg -i artifacts/liuguang/master/liuguang-wet-48k24-master-24bit.wav \
    -af "volume=1.3dB,alimiter=limit=0.880:level=disabled:attack=5:release=40" \
    -c:a pcm_s24le liuguang.wav
```
