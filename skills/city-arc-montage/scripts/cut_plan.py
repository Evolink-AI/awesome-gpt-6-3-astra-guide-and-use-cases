#!/usr/bin/env python3
"""按音乐排时间轴、修配乐、把素材放进 Remotion 工程。整支片的节奏都在这里。

用法: python3 cut_plan.py <工程> --music gen/music/raw/a-1.mp3 [--bpm 113] [--offset 12.3]

做的事（数字出处：references/structure.md）：
 1. 量曲子：起音（频谱通量）、一拍多长（自相关，85–140 BPM；--bpm 可以直接给）。
 2. 找起播点：在曲子里找三个间隔约两拍、明显冒出来的音，让第一个落在片子 1.28 秒。
    → 前三刀落在这三个音上（原片差 2 / 17 / 19 ms）。
 3. 排切点（25 fps，按帧取整）：
      起   3 镜：切在三个音上（原片 1.28 / 1.04 / 1.04 秒）
      预演 3 镜：0.83 拍、6 帧、6 帧（原片 0.44 / 0.24 / 0.24）
      匀速 8 镜：一拍一镜（原片 0.52–0.60）
      加速 N−21 镜：原片 17 镜的帧数按速度缩放（多数 8 帧）
      冲刺 6 镜（工序）：7 7 7 6 5 5 帧
      收尾 1 镜：容器
    除了冲刺，每个切点 ±1 帧内有起音就贴上去。
 4. 收尾：切进容器后找 1.0–1.6 秒里最强的一个音当「重音」A；片名在 A 前 0.56 → 0.20 秒淡入；
    片子在 A 后 2.8 秒结束。
 5. 修配乐（ffmpeg）：开头低频从 0.6 秒慢慢涨到第三刀后 0.45 秒（原片 0.8→3.8 秒）；
    切进容器到 A 之间低频全抽、中高频压一半（原片抽 1.24 秒）；A 那一下低频回来；最后 0.7 秒淡出；
    响度调到 -14.5 LUFS，真峰值 -1 dBTP。
 6. 收尾视频：找落水那一下（画面中下部帧差最大的一帧），裁到切进来后 0.56 秒撞水面；不够长就定格最后一帧。
 7. 写 film/src/timeline.json，图和视频转成 1080p 放进 film/public/shots/，曲子 film/public/music/final.wav，
    排表 qa/cut_plan.md。
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 22050
N_FFT, HOP = 1024, 256
FPS = 25
ACCEL_REF = [8, 10, 8, 11, 12, 8, 10, 8, 8, 11, 7, 6, 8, 8, 7, 8, 6]  # 原片加速段 17 镜的帧数
SPRINT = [7, 7, 7, 6, 5, 5]
REF_BEAT = 0.531


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def flux(x, lo=None, hi=None):
    win = np.hanning(N_FFT).astype(np.float32)
    n = 1 + (len(x) - N_FFT) // HOP
    frames = np.lib.stride_tricks.as_strided(x, (n, N_FFT), (x.strides[0] * HOP, x.strides[0]))
    S = np.log1p(np.abs(np.fft.rfft(frames * win, axis=1)))
    f = np.fft.rfftfreq(N_FFT, 1 / SR)
    if lo is not None:
        S = S[:, (f >= lo) & (f < hi)]
    d = np.maximum(0, np.diff(S, axis=0)).sum(1)
    d = np.concatenate([[0], d])
    return d / (np.percentile(d, 99) + 1e-9)


def peaks(env, min_gap=0.07):
    t = np.arange(len(env)) * HOP / SR
    k = max(1, int(min_gap * SR / HOP))
    out = []
    thr = np.median(env) + 0.5 * np.std(env)
    for i in range(1, len(env) - 1):
        if env[i] >= thr and env[i] == env[max(0, i - k):i + k + 1].max():
            bed = np.median(env[max(0, i - int(0.5 * SR / HOP)):max(1, i - 2)])
            out.append((t[i], float(env[i]), float(env[i] / (bed + 0.02))))
    return out  # (时间, 强度, 比前 0.5 秒冒出多少)


def beat_period(env, bpm=None, prior=113.0):
    """一拍多少秒。用中频（150–3000 Hz）的起音包络做自相关，再按需求单写的 BPM 加一个先验，
    免得落到两倍、一倍半速上（原片全频自相关最高的是 152 BPM，中频是 112.3，实测 112–114）。"""
    if bpm:
        return 60.0 / bpm
    e = env - env.mean()
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    fr = SR / HOP
    lags = np.arange(int(60 / 150 * fr), int(60 / 80 * fr) + 1)
    w = np.exp(-0.5 * (np.log2((60 * fr / lags) / prior) / 0.25) ** 2)
    lag = lags[np.argmax(np.maximum(ac[lags], 0) * w)]
    return lag / fr


def near(pk, t, tol):
    c = [p for p in pk if abs(p[0] - t) <= tol]
    return max(c, key=lambda p: p[2]) if c else None


def q(t):
    return round(t * FPS) / FPS


def find_offset(pk, b, need, track_len, forced=None):
    if forced is not None:
        o1 = near(pk, forced + 1.28, 0.15)
        return forced, [o1[0] if o1 else forced + 1.28]
    strong = np.percentile([p[2] for p in pk], 60) if pk else 0
    best = None
    for p1 in pk:
        if not 0.9 <= p1[0] <= 14 or p1[2] < strong:
            continue
        p2 = near(pk, p1[0] + 2 * b, 0.12)
        if not p2 or p2[2] < strong:
            continue
        p3 = near(pk, p2[0] + 2 * b, 0.12)
        if not p3 or p3[2] < strong:
            continue
        off = max(0.0, p1[0] - 1.28)
        if off + need > track_len - 0.3:
            continue
        sc = p1[2] + p2[2] + p3[2] - 0.05 * p1[0]  # 同样明显时取靠前的
        if best is None or sc > best[0]:
            best = (sc, off, [p1[0], p2[0], p3[0]])
    if best is None:
        return None, None
    return best[1], best[2]


def ending_impact(video):
    w, h = 160, 90
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={FPS},scale={w}:{h}",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.float32)
    reg = a[:, int(h * .35):, int(w * .25):int(w * .75)]
    d = np.abs(np.diff(reg, axis=0)).mean((1, 2))
    lim = max(2, len(d) - int(1.5 * FPS))
    i = int(np.argmax(d[:lim])) + 1
    return i / FPS, len(a) / FPS


def lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return float(m[-1]) if m else None


def carve(track, out, off, dur, c3, E, A):
    s1, s2, g1 = 0.6, c3 + 0.45, E + 0.05
    gap = f"clip((t-{g1:.3f})/0.04,0,1)*clip(({A:.3f}-t)/0.01,0,1)"
    low = (f"if(lt(t,{s1}),0.12,if(lt(t,{s2:.3f}),0.12+0.88*(t-{s1})/({s2:.3f}-{s1}),1))*(1-{gap})")
    high = f"1-0.5*{gap}"
    fc = (f"[0:a]atrim=start={off:.3f}:end={off + dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:"
          f"channel_layouts=stereo,asplit=2[l][h];"
          f"[l]lowpass=f=200,lowpass=f=200,volume='{low}':eval=frame[lo];"
          f"[h]highpass=f=200,highpass=f=200,volume='{high}':eval=frame[hi];"
          f"[lo][hi]amix=inputs=2:normalize=0,afade=t=in:d=0.02,afade=t=out:st={dur - 0.7:.3f}:d=0.7[o]")
    tmp = out.with_suffix(".tmp.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(track), "-filter_complex", fc, "-map", "[o]", str(tmp)],
                   check=True)
    li = lufs(tmp) or -16
    gain = -14.5 - li
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af",
                    f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false", str(out)], check=True)
    tmp.unlink()
    return li, lufs(out)


def to_1080(src, dst, video=False):
    vf = "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080"
    if video:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf, "-r", str(FPS), "-an",
                        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", str(dst)],
                       check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf, "-q:v", "2", str(dst)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--music", required=True)
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--offset", type=float, help="曲子从第几秒开始用（不写就自动找）")
    ap.add_argument("--no-media", action="store_true", help="只排表，不拷素材")
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    plan = json.loads((proj / "plan/list.json").read_text())
    items = plan["items"]
    n = len(items)
    K = n - 21
    if K < 10:
        sys.exit(f"清单只有 {n} 项，至少 31 项（建议 36–40）")
    music = (proj / a.music) if not Path(a.music).is_absolute() else Path(a.music)

    x = load(music)
    track_len = len(x) / SR
    env = flux(x)
    mid_env = flux(x, 150, 3000)
    low_env = flux(x, 20, 150)
    pk = peaks(mid_env)          # 旋律音（找前三刀、切点贴音）
    acc_pk = peaks(env) + peaks(low_env)  # 重音（收尾那一下）
    prior = 113.0
    mj = proj / "plan/music.json"
    if mj.exists():
        m = re.search(r"(\d{2,3})\s*BPM", json.loads(mj.read_text()).get("style_a", ""))
        prior = float(m.group(1)) if m else prior
    b = beat_period(mid_env, a.bpm, prior)
    est_len = 1.28 + 4 * b + (0.83 * b + 0.48) + 8 * b + sum(ACCEL_REF) / FPS * (b / REF_BEAT) * K / 17 + 1.48 + 4.2
    off, trio = find_offset(pk, b, est_len, track_len, a.offset)
    if off is None:
        sys.exit(f"曲子里找不到三个间隔约两拍（{2 * b:.2f}s）的明显音。换一首，或用 --offset 手动给起播点")
    tr = lambda t: t + off  # noqa: E731  片子时间 → 曲子时间
    fm = lambda t: t - off  # noqa: E731

    # ---- 切点 ----
    cuts = [0.0, q(fm(trio[0]))]
    if len(trio) == 3:
        cuts += [q(fm(trio[1])), q(fm(trio[2]))]
    else:
        cuts += [q(cuts[1] + 2 * b), q(cuts[1] + 4 * b)]
    plan_d = [max(9, round(0.83 * b * FPS)) / FPS, 6 / FPS, 6 / FPS] + [1.05 * b] * 8  # 原片匀速段平均 0.56s ≈ 1.05 拍
    scale = b / REF_BEAT
    idx = np.linspace(0, len(ACCEL_REF) - 1, K)
    plan_d += [max(5, round(np.interp(i, range(len(ACCEL_REF)), ACCEL_REF) * scale)) / FPS for i in idx]
    for d in plan_d:
        t = q(cuts[-1] + d)
        p = near(pk, tr(t), 1.0 / FPS)
        if p and q(fm(p[0])) - cuts[-1] >= 5 / FPS:
            t = q(fm(p[0]))
        cuts.append(t)
    for f in SPRINT:
        cuts.append(q(cuts[-1] + f / FPS))
    E = cuts[-1]  # 切进容器
    assert len(cuts) == n, (len(cuts), n)

    cand = [p for p in acc_pk if E + 1.0 <= fm(p[0]) <= E + 1.6]
    if cand:
        top = max(p[1] for p in cand)
        good = [p for p in cand if p[1] >= 0.7 * top]
        A = q(fm(min(good, key=lambda p: abs(fm(p[0]) - E - 1.29))[0]))
    else:
        A = q(E + 1.29)
    t_in, t_full = q(A - 0.56), q(A - 0.20)
    end = q(A + 2.8)
    if off + end > track_len:
        end = q(track_len - off - 0.05)
    total_frames = round(end * FPS)

    # ---- 素材 ----
    film = proj / "film"
    pub = film / "public"
    (pub / "shots").mkdir(parents=True, exist_ok=True)
    (pub / "music").mkdir(parents=True, exist_ok=True)
    shots = []
    for i, it in enumerate(items[:-1]):
        f0, f1 = round(cuts[i] * FPS), round(cuts[i + 1] * FPS)
        vid = proj / "gen/videos" / f"{it['id']}.mp4"
        img = proj / "gen/images" / f"{it['id']}.png"
        if vid.exists():
            src = f"shots/{it['id']}.mp4"
            if not a.no_media:
                to_1080(vid, pub / src, video=True)
            shots.append({"id": it["id"], "label": it["label"], "src": src, "kind": "video",
                          "from": f0, "dur": f1 - f0, "trimBefore": FPS, "tone": it.get("tone", "dark")})
        else:
            src = f"shots/{it['id']}.jpg"
            if not a.no_media:
                if not img.exists():
                    sys.exit(f"缺图 {img}")
                to_1080(img, pub / src)
            shots.append({"id": it["id"], "label": it["label"], "src": src, "kind": "image",
                          "from": f0, "dur": f1 - f0, "tone": it.get("tone", "dark")})

    last = items[-1]
    evid = proj / "gen/videos" / f"{last['id']}.mp4"
    eimg = proj / "gen/images" / f"{last['id']}.png"
    ending = {"id": last["id"], "from": round(E * FPS), "dur": total_frames - round(E * FPS),
              "title": plan.get("title") or last["label"], "tone": last.get("tone", "dark"), "titleIn": round(t_in * FPS) - round(E * FPS),
              "titleFull": round(t_full * FPS) - round(E * FPS)}
    impact_note = "收尾没有视频，用静图慢推"
    if evid.exists():
        hit, vlen = ending_impact(evid)
        trim = max(0.0, hit - 0.56)
        ending.update({"src": f"shots/{last['id']}.mp4", "kind": "video", "trimBefore": round(trim * FPS)})
        avail = vlen - trim
        if avail * FPS < ending["dur"]:
            ending["freezeAt"] = max(0, int(avail * FPS) - 2)
        impact_note = (f"收尾视频 {vlen:.2f}s，落水在 {hit:.2f}s，裁掉前 {trim:.2f}s → 切进来后 "
                       f"{hit - trim:.2f}s 撞水面" + ("，不够长、最后定格" if "freezeAt" in ending else ""))
        if not a.no_media:
            to_1080(evid, pub / ending["src"], video=True)
    else:
        ending.update({"src": f"shots/{last['id']}.jpg", "kind": "image"})
        if not a.no_media:
            to_1080(eimg, pub / ending["src"])

    # 低频几秒进满（片子时间）：原片 3.8 s，晚于 5 s 说明切快了音乐还没起来
    hop = int(0.1 * SR)
    lo_t = []
    xs = x[int(off * SR):int((off + end) * SR)]
    spec_f = np.fft.rfftfreq(4096, 1 / SR)
    for k in range(0, max(0, len(xs) - 4096), hop):
        sp = np.abs(np.fft.rfft(xs[k:k + 4096] * np.hanning(4096))) ** 2
        lo_t.append(10 * np.log10(sp[(spec_f >= 30) & (spec_f < 150)].sum() + 1e-12))
    lo_t = np.array(lo_t)
    ref = np.median(lo_t[int(5 / 0.1):int(min(E, len(lo_t) * 0.1) / 0.1)]) if len(lo_t) > 60 else lo_t.max()
    full_idx = np.where(lo_t >= ref - 6)[0]
    bass_in = (full_idx[0] * 0.1) if len(full_idx) else None

    li = lo = None
    if not a.no_media:
        li, lo = carve(music, pub / "music/final.wav", off, end, cuts[3], E, A)

    tl = {"fps": FPS, "width": 1920, "height": 1080, "durationInFrames": total_frames,
          "lang": plan.get("lang", "zh"), "music": "music/final.wav", "shots": shots, "ending": ending,
          "labelSize": 50, "titleSize": 76}
    (film / "src/timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))

    # ---- 排表 ----
    def sync(t):
        p = near(pk, tr(t), 0.1)
        return f"{(tr(t) - p[0]) * 1000:+.0f} ms" if p else "—"
    durs = [cuts[i + 1] - cuts[i] for i in range(n - 1)]
    lines = [f"# 时间轴：{plan.get('city')} · {plan.get('title')}", "",
             f"- 曲子 `{music.name}`，{track_len:.1f}s，一拍 {b:.3f}s（{60 / b:.1f} BPM），从第 {off:.2f}s 起用",
             f"- 片长 {end:.2f}s（{total_frames} 帧），{n} 镜，平均 {np.mean(durs):.2f}s，最短 {min(durs):.2f}s",
             f"- 前三刀对上的音：曲子 " + " / ".join(f"{t:.2f}s" for t in trio),
             f"- 切进容器 {E:.2f}s，重音 A {A:.2f}s（间隔 {A - E:.2f}s，原片 1.29s），片名淡入 {t_in:.2f}→{t_full:.2f}s",
             f"- {impact_note}",
             (f"- 低频 {bass_in:.1f}s 进满（原片 3.8s）" + ("  ⚠ 晚于 5s：切快了音乐还没起来，考虑换曲或改起播点" if bass_in and bass_in > 5 else "")
              if bass_in is not None else "- 低频没量到"),
             (f"- 配乐修完：{li:.1f} → {lo:.1f} LUFS" if lo else "- 配乐没修（--no-media）"), "",
             "| # | 标签 | 入点 s | 时长 s | 帧 | 离最近起音 |", "|---|---|---|---|---|---|"]
    for i, it in enumerate(items):
        d = (cuts[i + 1] - cuts[i]) if i < n - 1 else end - E
        lines.append(f"| {it['id']} | {it['label']} | {cuts[i]:.2f} | {d:.2f} | {round(d * FPS)} | "
                     f"{sync(cuts[i]) if i else ''} |")
    (proj / "qa/cut_plan.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:9]))
    print(f"排表 {proj / 'qa/cut_plan.md'}；timeline {film / 'src/timeline.json'}")


if __name__ == "__main__":
    main()
