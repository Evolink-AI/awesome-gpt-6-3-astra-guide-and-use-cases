#!/usr/bin/env python3
"""EvoLink CLI 的薄封装：报价 → 生成 → 等任务 → 下载，每一步写进工程的 gen/ledger.jsonl。

只用已登录的 `evolink` 命令（Passport 登录，不碰 Key）。被 gen_images / gen_videos / gen_music 引用。
"""
import json
import random
import os
import subprocess
import time
import uuid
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
    f = work_dir / f"in-{model}-{uuid.uuid4().hex[:12]}.json"  # 并发时不能撞名（毫秒时间戳会撞）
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


def _not_submitted(d):
    """生成被拒但明确没提交、没扣费（例如限流导致报价规则验证失败）：可以重新报价再试。"""
    det = (d.get("error") or {}).get("details") or {}
    return det.get("submission_state") == "not_submitted" or det.get("charged") == "no"


def run_job(project, model, kind, payload, out_path, label, index=None, tries=5):
    """一条完整任务：报价后立即生成（报价 15 分钟过期，必须连着跑）。返回 (报价 usd, task_id, 文件)。

    报价失败（免费）和「生成被拒、没提交」都会退避重试；一旦拿到 task_id 就不再重提，免得重复扣费。
    """
    qdir = Path(project) / "gen" / "quotes"
    tid = None
    for k in range(tries):
        qid, usd, q = estimate(model, payload, qdir)
        if not qid:
            if k == tries - 1:
                raise RuntimeError(f"[{label}] estimate failed: {json.dumps(q, ensure_ascii=False)[:300]}")
            time.sleep(4 * (k + 1) + random.random() * 3)
            continue
        d = _run(["generate", kind, "--quote", qid, "--confirm"])
        tid = d.get("task_id") or (d.get("task") or {}).get("id")
        if tid:
            break
        if not _not_submitted(d) or k == tries - 1:
            raise RuntimeError(f"[{label}] generate failed: {json.dumps(d, ensure_ascii=False)[:300]}")
        time.sleep(4 * (k + 1) + random.random() * 3)
    w = wait(tid)
    charged = w.get("charged_usd")
    ledger(project, {"label": label, "model": model, "quote": qid, "task": tid, "usd": usd,
                     "charged_usd": charged, "results": len(w.get("results") or []), "out": str(out_path)})
    outs = []
    res = w.get("results") or []
    # 只下和任务同类的结果：配乐任务会连带返回封面图（kind=image），不能存成 .mp3
    idx = [i for i, r in enumerate(res, 1) if r.get("kind") in (None, kind)] or [1]
    if index is None and len(idx) > 1:
        # 多个结果（比如配乐一次出两首）：<stem>-1, <stem>-2
        out_path = Path(out_path)
        for n, i in enumerate(idx, 1):
            outs.append(download(tid, out_path.with_name(f"{out_path.stem}-{n}{out_path.suffix}"), i))
    else:
        outs.append(download(tid, out_path, index or idx[0]))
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
