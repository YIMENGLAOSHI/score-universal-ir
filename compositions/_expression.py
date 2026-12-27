# -*- coding: utf-8 -*-
"""乐谱表情/踏板记号的确定性净化（compositions 生成层专用）。

生成器容易把「力度每小节重写一遍」「渐强线收到同一档」「踏板抬了却没踩」这类
**记谱噪音 / 自相矛盾**写进谱面。`audit_sem` 把这些都算缺陷（连续同力度、方向
相反的发卡线、悬空/不配对的踏板……）。本模块只做**不碰音高与节奏**的清理：

* ``dynamic_repeat``        删掉与上一小节完全相同的 `dyn=`；
* ``hairpin_inverted``      删掉起点与落点同档（或反向）的 cresc/dim 与其 hairpinEnd；
* ``hairpin_without_target`` 删掉没有落点的 cresc/dim（及孤立的 hairpinEnd）；
* 同行同时写 cresc 与 dim  → 矛盾，两个都删；
* ``pedal_repeat``          删掉「踩着没抬又踩一次」的重复 down；
* ``pedal_unmatched``       删掉没踩着却抬/换的 pedal（含 SERIOUS 级）；
* ``pedal_dangling``        删掉全曲结尾还悬着的最后一次 down。

反复套用直到不再变化（删除会牵动后续判读，定点迭代一次到位）。只动 `dyn=` /
`cresc=` / `dim=` / `hairpinEnd=` / `ped=` 这些 token，音高、`d=`、小节线、声部结构
逐字节保留。
"""
from __future__ import annotations

import re

_DYN_ORDER = {"ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7}
_EXPR_KEYS = ("dyn", "cresc", "dim", "hairpinEnd", "crescendo", "decresc",
              "diminuendo", "hairpinClose")


def _dur(d):
    if not d:
        return 0.0
    if "/" in d:
        try:
            a, b = d.split("/", 1)
            return float(a) / float(b)
        except (ValueError, ZeroDivisionError):
            return 0.0
    try:
        return float(d)
    except ValueError:
        return 0.0


def _split(text: str):
    """把谱面文本切成事件行，镜像 audit_sem.parse 的小节/声部口径。"""
    events = []            # dict: lineno, raw, voice, measure, keys
    by_voice: dict[str, list] = {}
    voice = ""
    bar = 0
    idx = 0
    for lineno, raw in enumerate(text.split("\n")):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            body = line.lstrip("#").strip()
            if ":" in body:
                k, v = body.split(":", 1)
                if k.strip() == "voice":
                    voice = v.strip()
                    bar = 0
                    by_voice.setdefault(voice, [])
            continue
        if line == "|":
            bar += 1
            continue
        keys = {}
        for tok in line.split():
            if "=" in tok:
                k, v = tok.split("=", 1)
                keys[k.strip()] = v.strip()
        ev = {"lineno": lineno, "raw": raw, "voice": voice, "measure": bar,
              "keys": keys, "index": idx, "dur": _dur(keys.get("d"))}
        idx += 1
        by_voice.setdefault(voice, []).append(ev)
        events.append(ev)
    return events, by_voice


def _one_pass(text: str):
    events, by_voice = _split(text)
    drop: dict[int, set] = {}

    def mark(ev, key):
        drop.setdefault(ev["lineno"], set()).add(key)

    def truthy(keys, *names):
        false = {"0", "false", "no", "off", "none", "-"}
        return any(n in keys and str(keys[n]).strip().lower() not in false for n in names)

    # pass 1: dynamic_repeat
    for evs in by_voice.values():
        last_dyn, last_meas = "", -10
        for ev in evs:
            d = ev["keys"].get("dyn")
            if not d:
                continue
            if d == last_dyn and ev["measure"] - last_meas == 1:
                mark(ev, "dyn")
            else:
                last_dyn, last_meas = d, ev["measure"]

    def dyn_after_removal(ev):
        return None if "dyn" in drop.get(ev["lineno"], set()) else ev["keys"].get("dyn")

    # pass 2: hairpins (含同行 cresc+dim 矛盾)
    for evs in by_voice.values():
        def last_dyn_upto(pos):
            for e in reversed(evs[:pos + 1]):
                v = dyn_after_removal(e)
                if v:
                    return v
            return ""
        def dyn_at_bar(bar):
            hit = ""
            for e in evs:
                if e["measure"] == bar and dyn_after_removal(e):
                    hit = dyn_after_removal(e)
            return hit
        def next_dyn_after(pos, within=1):
            if pos >= len(evs):
                return ""
            limit = evs[pos]["measure"] + within
            for e in evs[pos:]:
                if e["measure"] > limit:
                    return ""
                v = dyn_after_removal(e)
                if v:
                    return v
            return ""
        open_at = None
        for i, ev in enumerate(evs):
            k = ev["keys"]
            is_c = truthy(k, "cresc", "crescendo")
            is_d = truthy(k, "dim", "decresc", "diminuendo")
            if is_c and is_d:               # 同行既渐强又渐弱 = 矛盾
                mark(ev, "cresc"); mark(ev, "dim")
                continue
            kind = "cresc" if is_c else ("dim" if is_d else None)
            if kind:
                open_at = (ev, kind)
            if open_at and truthy(k, "hairpinEnd", "hairpinClose"):
                start, kd = open_at
                open_at = None
                before = last_dyn_upto(i)
                after = dyn_at_bar(ev["measure"]) or next_dyn_after(i, within=1)
                bad = not after
                if not bad and before and after:
                    b, a = _DYN_ORDER.get(before, 3), _DYN_ORDER.get(after, 3)
                    bad = (kd == "cresc" and a <= b) or (kd == "dim" and a >= b)
                if bad:
                    mark(start, kd); mark(ev, "hairpinEnd")
        if open_at:
            start, kd = open_at
            mark(start, kd)

    # pass 3: pedal（整曲一条线，按 measure, dur 累计时刻, voice 排序）
    marks = []
    for voice, evs in by_voice.items():
        t = 0.0
        for e in evs:
            raw = e["keys"].get("ped")
            if raw:
                a = str(raw).strip().lower()
                a = "down" if a in ("down", "1", "true", "") else (
                    "up" if a in ("up", "release") else
                    "change" if a in ("change", "half") else None)
                if a:
                    marks.append((e["measure"], t, voice, e, a))
            t += e["dur"]
    marks.sort(key=lambda m: (m[0], m[1], m[2]))
    down = None
    for _measure, _t, _voice, e, action in marks:
        if action == "down":
            if down is not None:
                mark(e, "ped")
            else:
                down = e
        elif action == "up":
            if down is None:
                mark(e, "ped")
            else:
                down = None
        elif action == "change":
            if down is None:
                mark(e, "ped")
                continue
            down = e
        # 结尾悬空的 down 不在此删（会改变踏板意图）；交给下面收尾一次
    if down is not None and marks and marks[-1][3] is down:
        mark(down, "ped")

    if not drop:
        return text, False
    out = []
    for lineno, raw in enumerate(text.split("\n")):
        rm = drop.get(lineno)
        if not rm:
            out.append(raw)
            continue
        toks = raw.split()
        kept = [t for t in toks
                if not ("=" in t and t.split("=", 1)[0].strip() in rm)]
        lead = raw[:len(raw) - len(raw.lstrip())]
        out.append(lead + " ".join(kept) if kept else "")
    return "\n".join(out), True


def normalize(text: str) -> str:
    prev = text
    for _ in range(12):
        nxt, changed = _one_pass(prev)
        if not changed or nxt == prev:
            return nxt
        prev = nxt
    return prev


# ---------------------------------------------------------------- 交叉关系修正

_PITCH = re.compile(r"^([A-G])([#b]?)(-?\d+)$")


def fix_cross_relations(text: str) -> str:
    """修掉同一字母、不同升降、且**同时发声**的两个音。

    `audit_sem._cross_relation` 判的正是这个（本项目规则：一律修掉）。这里按「旋律
    声部定义拼写」的编辑惯例：把**较低的音**改成与较高音同一个升降。只动音名字符，
    不改节奏、八度、时值、结构，且只在两条事件落在同一小节、时间上有重叠时生效。

    这是**会改一个音级**的编辑，因此与只做记号清理的 normalize() 分开命名、单独调用。
    """
    events, by_voice = _split(text)
    # 需要每个事件的音高与它在声部内的起止时刻（复用 _timeline 口径）
    def timeline(evs):
        out, t = [], 0.0
        for e in evs:
            start = t
            end = t + (4.0 if e["dur"] >= 1 else max(e["dur"] * 4.0, 0.0))  # 归一化相对时长即可
            # 直接用 dur 做相对时间轴（与 audit 同源：t += dur）
            out.append((start, start + e["dur"], e))
            t += e["dur"]
        return out
    # 重新按 audit 口径：dur 用分数值本身累加（与 _timeline 一致）
    tl = {v: timeline(evs) for v, evs in by_voice.items()}
    voices = list(tl.keys())
    change: dict[int, tuple[str, str]] = {}   # lineno -> (old_pitch, new_pitch)

    for i in range(len(voices)):
        for j in range(i + 1, len(voices)):
            for s1, e1t, ev1 in tl[voices[i]]:
                for s2, e2t, ev2 in tl[voices[j]]:
                    if ev1["measure"] != ev2["measure"]:
                        continue
                    if not ev1 or not ev2:
                        continue
                    if min(e1t, e2t) - max(s1, s2) <= 1e-9:
                        continue
                    for p1 in _pitches(ev1):
                        m1 = _PITCH.match(p1)
                        if not m1:
                            continue
                        for p2 in _pitches(ev2):
                            m2 = _PITCH.match(p2)
                            if not m2 or m1.group(1) != m2.group(1):
                                continue
                            if m1.group(2) == m2.group(2):
                                continue
                            # 同字母不同升降且重叠：把音高**更低**的那个改成较高的拼写
                            o1, o2 = int(m1.group(3)), int(m2.group(3))
                            if o1 <= o2:
                                low_m, high_m, low_ev = m2, m1, ev2   # 改 ev2 的 p2
                            else:
                                low_m, high_m, low_ev = m1, m2, ev1   # 改 ev1 的 p1
                            newp = low_m.group(1) + high_m.group(2) + low_m.group(3)
                            change[low_ev["lineno"]] = (low_m.group(0), newp)
    if not change:
        return text
    out = []
    for lineno, raw in enumerate(text.split("\n")):
        c = change.get(lineno)
        out.append(raw.replace(c[0], c[1], 1) if c else raw)
    return "\n".join(out)


def _pitches(ev):
    for tok in ev["raw"].split():
        if "=" in tok:
            continue
        for p in tok.split("+"):
            if _PITCH.match(p):
                yield p


def _pitches_iter(ev):
    return iter(list(_pitches(ev)))


def clean(text: str) -> str:
    """生成层统一出口：先清记号噪音/踏板配对，再修交叉关系。幂等。"""
    return fix_cross_relations(normalize(text))
