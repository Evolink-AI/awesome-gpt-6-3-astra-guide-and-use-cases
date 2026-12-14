#!/usr/bin/env python3
"""EvoLink CLI 的薄封装：报价 → 生成 → 等任务 → 下载，每一步写进工程的 gen/ledger.jsonl。

只用已登录的 `evolink` 命令（Passport 登录，不碰 Key）。被 gen_images / gen_videos / gen_music 引用。
"""
import json
import os
import subprocess
import time
from pathlib import Path


def _run(args, timeout=1200):
    p = subprocess.run(["evolink", *args, "--json"], capture_output=True, text=True, timeout=timeout)
    out = p.stdout.strip()
    try:
        return json.loads(out, strict=False)
    except json.JSONDecodeError:
        return {"ok": False, "error": {"message": (out or p.stderr)[:500]}}


def estimate(model, payload, work_dir):
    """返回 (quote_id, usd, 原始返回)。payload 写成文件再报价。"""
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    f = work_dir / f"in-{model}-{int(time.time() * 1000)}.json"
    f.write_text(json.dumps(payload, ensure_ascii=False, indent=1))
    d = _run(["estimate", "--model", model, "--input-file", str(f)])
    usd = float((d.get("amounts") or {}).get("usd") or 0)
    return d.get("quote_id"), usd, d


def generate(kind, quote_id):
    d = _run(["generate", kind, "--quote", quote_id, "--confirm"])
    tid = d.get("task_id") or (d.get("task") or {}).get("id")
    if not tid:
        raise RuntimeError(f"generate failed: {json.dumps(d, ensure_ascii=False)[:400]}")
    return tid, d


def wait(task_id, timeout=1500):
    d = _run(["tasks", "wait", task_id, "--timeout", str(timeout)], timeout=timeout + 60)
    st = (d.get("task") or d).get("status") or d.get("status")
    if st not in ("completed", "succeeded", "success"):
        raise RuntimeError(f"task {task_id} status={st}: {json.dumps(d, ensure_ascii=False)[:400]}")
    return d


def download(task_id, out_path, index=None):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    args = ["download", task_id, "--output", str(out_path)]
    if index is not None:
        args += ["--index", str(index)]
    d = _run(args, timeout=600)
    if not out_path.exists() or out_path.stat().st_size < 1000:
        raise RuntimeError(f"download failed {task_id}: {json.dumps(d, ensure_ascii=False)[:300]}")
    return out_path


def upload(path):
    d = _run(["upload", str(Path(path).resolve())], timeout=600)
    url = d.get("file_url") or (d.get("upload") or {}).get("file_url") or (d.get("data") or {}).get("file_url")
    if not url:
        raise RuntimeError(f"upload failed {path}: {json.dumps(d, ensure_ascii=False)[:300]}")
    return url


def ledger(project, rec):
    p = Path(project) / "gen" / "ledger.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    rec = {"at": time.strftime("%F %T"), **rec}
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_job(project, model, kind, payload, out_path, label, index=None):
    """一条完整任务：报价后立即生成（报价 15 分钟过期，必须连着跑）。返回实际报价 usd。"""
    qid, usd, q = estimate(model, payload, Path(project) / "gen" / "quotes")
    if not qid:
        raise RuntimeError(f"[{label}] estimate failed: {json.dumps(q, ensure_ascii=False)[:400]}")
    tid, _ = generate(kind, qid)
    w = wait(tid)
    charged = w.get("charged_usd")
    ledger(project, {"label": label, "model": model, "quote": qid, "task": tid, "usd": usd,
                     "charged_usd": charged, "results": len(w.get("results") or []), "out": str(out_path)})
    outs = []
    n = len(w.get("results") or []) or 1
    if index is None and n > 1:
        # 多个结果（比如配乐一次出两首）：<stem>-1, <stem>-2
        out_path = Path(out_path)
        for i in range(1, n + 1):
            outs.append(download(tid, out_path.with_name(f"{out_path.stem}-{i}{out_path.suffix}"), i))
    else:
        outs.append(download(tid, out_path, index))
    return usd, tid, outs


def spent(project):
    p = Path(project) / "gen" / "ledger.jsonl"
    if not p.exists():
        return 0.0
    tot = 0.0
    for line in p.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            tot += float(r.get("charged_usd") or r.get("usd") or 0)
    return tot


if __name__ == "__main__":
    import sys
    print(f"{spent(sys.argv[1]):.2f}")
