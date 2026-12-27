# -*- coding: utf-8 -*-
"""变异对照（mutation control）：为判据健康度审计自动生成故障注入样本。

## 为什么需要它

`meta_audit` 判定「哑判据」需要**对照样本**——能证明判据在离谱谱面上真的会
报警。但 35 条判据若靠人工逐条编造故障谱，一是工作量爆炸，二是编出来的样本
天然贴着判据的阈值走（反而制造过拟合）。

这里换成**变异对照**：拿一部合格的真实作品，做确定性的结构性破坏，再跑同一
套审计。判据若对任何一种破坏毫无反应，说明它在任意谱面上都报同一个数——这才
是「没有判据」的客观证据。

## 判据与本模块的职责边界

- 本模块只生产**对照输入**，不判定、不改判据、不读期望值。
- 变异是纯文本变换：确定性、可复现、不引入随机数。
- 变异的合法性由 `--selftest` 检查（改完仍可被 parse，且确实改了内容）。

「变异后仍能 parse」是硬约束：若破坏到解析器都读不懂，审计会抛错，那不是
「判据没反应」，而是「样本无效」——两者必须区分，不能拿解析失败当证据。
"""
from __future__ import annotations

import re

# 音名：大写 A-G + 可选升降号 + 八度（必须带八度数字，避免把 dim/cresc 等
# 单词里的字母误当音符——这个坑在 seam-audit 里踩过一次）
PITCH = re.compile(r"\b([A-G])([#b]?)(-?\d{1,2})\b")
BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
PITCH_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# 表内键：这些不会被变异动（它们是元数据，不是音乐内容）
HEADER_KEYS = ("# title:", "# composer:", "# parts:", "# form-spec:", "# form:",
               "# key:", "# time:", "# movements:", "# part:", "# instrument:",
               "# name:", "# clef:", "# transpose:", "# voice:")


def _is_event(line: str) -> bool:
    s = line.strip()
    if not s or s.startswith("#") or s == "|":
        return False
    return True


def _is_rest(line: str) -> bool:
    return line.strip().startswith("R")


def _shift_pitch(tok: str, semitones: int) -> str:
    m = PITCH.fullmatch(tok)
    if not m:
        return tok
    step = BASE[m.group(1)]
    acc = {"#": 1, "b": -1}.get(m.group(2), 0)
    octv = int(m.group(3))
    midi = step + acc + (octv + 1) * 12 + semitones
    if midi < 0:
        midi = 0
    return f"{PITCH_NAMES[midi % 12]}{midi // 12 - 1}"


# ---------------------------------------------------------------- 变异算子

def drop_parts(text: str, keep: int = 4) -> str:
    """只保留前 keep 个声部：破坏编制完整性（blueprint / voices_match 等）。"""
    out, seen = [], 0
    for line in text.splitlines():
        if line.startswith("# part:"):
            seen += 1
            if seen > keep:
                break
        out.append(line)
    # 头部 # parts: 与实际声部数对齐，否则解析器可能直接拒收
    kept = [l.split(":", 1)[1].strip() for l in out if l.startswith("# part:")]
    res = []
    for line in out:
        if line.startswith("# parts:") and kept:
            res.append("# parts: " + ",".join(kept))
        else:
            res.append(line)
    return "\n".join(res) + "\n"


def no_dynamics(text: str) -> str:
    """剥掉全部力度/表情标记：dynamics_variety / timbre 类判据该有反应。"""
    out = []
    for line in text.splitlines():
        if not _is_event(line):
            out.append(line)
            continue
        toks = [t for t in line.split()
                if not (t.startswith("dyn=") or t.startswith("hairpin")
                        or t.startswith("cresc") or t.startswith("dim")
                        or t.startswith("artic="))]
        out.append(" ".join(toks) if toks else line)
    return "\n".join(out) + "\n"


def mono_pitch(text: str) -> str:
    """所有音高统一成 C4：破坏旋律/动机/调性/节奏轮廓。"""
    out = []
    for line in text.splitlines():
        if not _is_event(line):
            out.append(line)
            continue
        out.append(PITCH.sub("C4", line))
    return "\n".join(out) + "\n"


def octave_up(text: str) -> str:
    """整体上移两个八度：越出乐器音域（scale_in_range / register_range）。"""
    out = []
    for line in text.splitlines():
        if not _is_event(line):
            out.append(line)
            continue
        out.append(PITCH.sub(lambda m: _shift_pitch(m.group(0), 24), line))
    return "\n".join(out) + "\n"


def no_rests(text: str) -> str:
    """删掉全部休止行：一切变为连续发声（silence_streak / 呼吸长度）。"""
    return "\n".join(l for l in text.splitlines() if not _is_rest(l)) + "\n"


def all_rests(text: str) -> str:
    """把所有发声事件换成休止：整曲静默（density / motif_coverage / climax）。"""
    out = []
    for line in text.splitlines():
        if not _is_event(line):
            out.append(line)
            continue
        d = next((t for t in line.split() if t.startswith("d=")), "d=1/4")
        out.append(f"R {d}")
    return "\n".join(out) + "\n"


def drop_barlines(text: str) -> str:
    """删掉全部小节线：小节结构塌成一块（harmonic_grid / cadence / climax）。"""
    return "\n".join(l for l in text.splitlines() if l.strip() != "|") + "\n"


def uniform_dur(text: str) -> str:
    """时值全部改成四分音符：破坏节奏型与动机辨识（figure_persistence）。"""
    return "\n".join(
        re.sub(r"\bd=\S+", "d=1/4", l) if _is_event(l) else l
        for l in text.splitlines()) + "\n"


def shuffle_events(text: str, seed: int = 7) -> str:
    """每个声部内确定性地重排事件（不随机）：破坏进行逻辑与终止式。"""
    parts, cur, out = [], [], []
    for line in text.splitlines():
        if line.startswith("# part:") and cur:
            parts.append(cur)
            cur = [line]
        elif line.startswith("# part:"):
            cur = [line]
        else:
            cur.append(line)
    if cur:
        parts.append(cur)
    for blk in parts:
        head = [l for l in blk if not _is_event(l)]
        body = [l for l in blk if _is_event(l)]
        # 确定性洗牌：按 (i*seed) mod n 置换，避免依赖 random 状态
        n = len(body)
        idx = [(i * seed) % n for i in range(n)] if n else []
        seen, perm = set(), []
        for i in idx:
            while i in seen:
                i = (i + 1) % n
            seen.add(i)
            perm.append(body[i])
        out.extend(head)
        out.extend(perm)
    return "\n".join(out) + "\n"


def split_notes(text: str, factor: int = 4) -> str:
    """每个事件拆成 factor 个等分音符：密度与速度过载（density / tempo_density）。

    时值除以 factor，音高重复——总时长不变，单位时间音符数翻倍。
    """
    out = []
    for line in text.splitlines():
        if not _is_event(line) or _is_rest(line):
            out.append(line)
            continue
        toks = line.split()
        d = next((t for t in toks if t.startswith("d=")), None)
        if not d:
            out.append(line)
            continue
        frac = d[2:]
        try:
            num, den = frac.split("/")
            new = f"{int(num)}/{int(den) * factor}"
        except ValueError:
            new = "1/16"
        body = " ".join(t for t in toks if not t.startswith("d="))
        out.extend(f"{body} d={new}" for _ in range(factor))
    return "\n".join(out) + "\n"


def flatten_movements(text: str) -> str:
    """把多乐章压成单乐章：乐章级判据（movement_*）失去依据。"""
    out = []
    for line in text.splitlines():
        if line.startswith("# movements:"):
            out.append("# movements: 1|Flattened|C|4/4|♩=96|0")
        else:
            out.append(line)
    return "\n".join(out) + "\n"


FORM_ITEM = re.compile(r"([^-(]+)\((\d+)\)")


def skew_movements(text: str) -> str:
    """把最长乐章挪到开头（总小节数不变）：乐章篇幅判据的靶子。

    只改 `# form:` 里的篇幅声明，不动谱面内容——这样「末乐章最长」这条
    形态要求被直接违反，而全曲总长仍然一致，其它判据不受牵连。
    """
    out = []
    for line in text.splitlines():
        if not line.startswith("# form:"):
            out.append(line)
            continue
        items = FORM_ITEM.findall(line.split(":", 1)[1])
        if len(items) < 2:
            out.append(line)
            continue
        counts = sorted((int(b) for _, b in items), reverse=True)
        labels = [a for a, _ in items]
        rebuilt = "-".join(f"{lab}({n})" for lab, n in zip(labels, counts))
        out.append("# form: " + rebuilt)
    return "\n".join(out) + "\n"


def same_key_movements(text: str) -> str:
    """所有乐章声明同一个调：乐章调性弧判据的靶子。

    `# movements:` 每段形如 `序号|标签|调|拍号|速度|起始小节`。把各段调
    统一成第一段的调，末段「回归主调」也就无从谈起。
    """
    out = []
    for line in text.splitlines():
        if not line.startswith("# movements:"):
            out.append(line)
            continue
        body = line.split(":", 1)[1].strip()
        segs = [s for s in body.split(";") if s.strip()]
        rows = [s.split("|") for s in segs]
        if not rows or len(rows[0]) < 3:
            out.append(line)
            continue
        tonic = rows[0][2]
        for r in rows:
            if len(r) >= 3:
                r[2] = tonic
        out.append("# movements: " + ";".join("|".join(r) for r in rows))
    return "\n".join(out) + "\n"


ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]


def inject_movement_keys(text: str) -> str:
    """注入一条「各乐章同调」的 movement-keys 头：乐章调性弧判据的靶子。

    `movement_tonal_arc` 的设计是「没写这个头就不判」——没有事实不下判定。
    所以它的对照样本必须**先提供事实**，再让事实自相矛盾（四乐章同调）。
    """
    lines = text.splitlines()
    n = 0
    for line in lines:
        if line.startswith("# form:"):
            n = len(FORM_ITEM.findall(line.split(":", 1)[1]))
            break
    if n < 2:
        return text
    header = "# movement-keys: " + ", ".join(
        f"{ROMAN[i]}=C major" for i in range(n))
    out, inserted = [], False
    for line in lines:
        out.append(line)
        if not inserted and line.startswith("# movements:"):
            out.append(header)
            inserted = True
    if not inserted:
        return text
    return "\n".join(out) + "\n"


MUTATIONS = {
    "drop_parts": ("只留 4 个声部", drop_parts),
    "no_dynamics": ("剥除力度/表情标记", no_dynamics),
    "mono_pitch": ("音高全部统一为 C4", mono_pitch),
    "octave_up": ("整体上移两个八度", octave_up),
    "no_rests": ("删除全部休止", no_rests),
    "all_rests": ("全部换成休止", all_rests),
    "drop_barlines": ("删除全部小节线", drop_barlines),
    "uniform_dur": ("时值统一为四分音符", uniform_dur),
    "shuffle_events": ("声部内确定性重排事件", shuffle_events),
    "split_notes": ("每个音拆成四等分（密度翻倍）", split_notes),
    "flatten_movements": ("多乐章压成单乐章", flatten_movements),
    "skew_movements": ("最长乐章挪到开头（末乐章不再最长）", skew_movements),
    "same_key_movements": ("各乐章统一调性（末乐章不回归）", same_key_movements),
    "inject_movement_keys": ("注入四乐章同调的调性头", inject_movement_keys),
}


def mutate(text: str, name: str) -> str:
    if name not in MUTATIONS:
        raise KeyError(f"未知变异：{name}（可选 {sorted(MUTATIONS)}）")
    return MUTATIONS[name][1](text)


def mutate_all(text: str) -> dict[str, str]:
    return {name: fn(text) for name, (_, fn) in MUTATIONS.items()}


# ---------------------------------------------------------------- 自检

def _multi_movement(text: str) -> bool:
    """是否具备多乐章头（乐章类变异的前提）。"""
    form = next((l for l in text.splitlines() if l.startswith("# form:")), "")
    moves = next((l for l in text.splitlines() if l.startswith("# movements:")), "")
    return len(FORM_ITEM.findall(form)) >= 2 and moves.count(";") >= 1


def selftest() -> list[tuple[str, bool, str]]:
    """可证伪自检：变异必须真的改了内容，且改完仍可被解析器接受。"""
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from scoreir import audit_orch as AO

    base = None
    for f in sorted((root / "artifacts").glob("*/score.txt")):
        text = f.read_text(encoding="utf-8")
        # 选一部「多乐章头齐备」的作品当基线，否则乐章类变异会退化成
        # 空操作，自检会把「算子没生效」误报成「算子无效」
        if _multi_movement(text):
            base = text
            break
    out: list[tuple[str, bool, str]] = []
    if base is None:
        base = _inline_score()
    for name, (desc, _) in MUTATIONS.items():
        mutated = mutate(base, name)
        changed = mutated != base
        try:
            doc = AO.parse(mutated)
            # 判「仍可解析」要看全曲事件量，不能只看第一个声部（有的作品
            # 首声部是空表头，会被误判成解析失败）
            total = sum(len(p.events) for p in doc.parts)
            parsed = len(doc.parts) > 0 and total > 0
            info = f"{desc}：{len(doc.parts)} 声部 / {total} 事件"
        except Exception as e:  # 解析失败 = 样本无效，不能当证据
            parsed, info = False, f"{desc}：解析失败 {type(e).__name__}: {e}"
        out.append((f"变异 {name} 有效", changed and parsed, info))
    # 幂等性：同一变异跑两次结果一致（无随机状态泄漏）
    a, b = mutate(base, "shuffle_events"), mutate(base, "shuffle_events")
    out.append(("变异确定性", a == b, "两次重排结果逐字节相同"))
    return out


def _inline_score() -> str:
    """没有 artifacts 时的最小合法谱面（保证自检在干净环境也能跑）。

    必须自带 `# form:` 与多段 `# movements:`，否则乐章类变异会退化成空操作，
    自检会把「算子没生效」误报成「算子无效」。同理，干净克隆里没有
    `artifacts/*/score.txt`（已被 .gitignore 挡住），这部兜底谱面必须**逐个算子
    都留得住靶子**，否则同样把「样本没内容」误报成「算子无效」：

    * **≥5 个声部** —— `drop_parts(keep=4)` 才有声部可裁；
    * **含休止** —— `no_rests` 才有休止可删；
    * **含非 1/4 时值** —— `uniform_dur` 才有时值可改。
    """
    lines = ["# title: mut", "# parts: vln,vla,vc,fl,ob", "# key: C",
             "# time: 4/4",
             "# form: A(4)-B(4)",
             "# movements: 1|A|C|4/4|♩=96|0;2|B|G|4/4|♩=96|4"]
    parts = (("vln", "violin", "C5"), ("vla", "viola", "A4"),
             ("vc", "cello", "F3"), ("fl", "flute", "G5"),
             ("ob", "oboe", "D5"))
    for pi, (pid, inst, pitch) in enumerate(parts):
        lines += [f"# part: {pid}", f"# instrument: {inst}"]
        for i in range(8):
            dur = "1/2" if (pi + i) % 3 == 0 else "1/4"
            if pid == "vla" and i == 2:
                # 插入休止，保证 no_rests 有对象可删
                lines += [f"R d={dur}"]
            else:
                lines += [f"{pitch} d={dur} dyn={'f' if i % 2 else 'p'}"]
            lines += ["|"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    fails = 0
    for name, ok, detail in selftest():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}  —  {detail}")
        fails += 0 if ok else 1
    print(f"{len(selftest()) - fails}/{len(selftest())} 通过")
    raise SystemExit(1 if fails else 0)
