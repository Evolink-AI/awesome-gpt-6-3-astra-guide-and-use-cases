#!/usr/bin/env python3
"""检查城市清单 plan/list.json 合不合规矩。规矩的出处：references/structure.md。

用法: python3 plan_check.py <工程目录>
退出码 0 = 没有 ERROR（WARN 要看一眼再决定）。最后打印一张给用户确认的表。

list.json 每一项：
  id        两位数字，"01"…
  label     片里的标签字（中文 ≤ 6 字；英文 ≤ 18 个字母）
  chapter   章：地理 / 物产 / 吃食 / 礼俗 / 戏曲节庆 / 手艺 / 建筑 / 饮品 / 收尾 …（按城市增删）
  subject_en  给图像模型的英文主体描述（具体：什么东西、什么样子）
  arc       object（本身是圆的）/ container（盛在器里，器沿是弧）/ horizon（地平线：山、海、屋顶）
  material  材质和颜色，英文
  bg        上方背景，英文（例 deep oxblood red / clear pale blue sky）
  tone      light / dark（上方背景的亮暗）
  motion    "" 或一句英文：画面里什么会动（浪、热气、沸腾）。有值的会去做图生视频
  link      和上一镜的关系：cause（因果）/ material（同材质）/ color（同色）/ cluster（亮底成簇）/ chapter（换章）
  why       一句话说明 link
  source    出处链接（查到这个东西属于这个城市的地方）
最后一项 role = "ending"：容器 + 液体（liquid 字段），label = 片名（例 一盏潮汕）。
顶层 process = 收尾前 6 镜的 id，是一道通向容器的工序。
"""
import json
import sys
from pathlib import Path

LINKS = {"cause", "material", "color", "cluster", "chapter"}
ARCS = {"object", "container", "horizon"}


def main():
    proj = Path(sys.argv[1])
    d = json.loads((proj / "plan/list.json").read_text())
    items = d.get("items", [])
    zh = d.get("lang", "zh") == "zh"
    err, warn = [], []
    E, W = err.append, warn.append

    n = len(items)
    if not 36 <= n <= 40:
        E(f"总数 {n}，要 36–40（含收尾那一镜）。潮汕片是 38")
    if not items:
        print("\n".join("ERROR " + e for e in err))
        sys.exit(1)

    ids = [it.get("id") for it in items]
    labels = [it.get("label", "") for it in items]
    if len(set(ids)) != n:
        E("id 有重复")
    if len(set(labels)) != n:
        E("标签有重复：" + ", ".join(sorted({x for x in labels if labels.count(x) > 1})))

    end = items[-1]
    if end.get("role") != "ending":
        E("最后一项要 role=ending（容器）")
    if not end.get("liquid"):
        W("收尾容器没写 liquid（落进去的那一滴是什么）")
    title = d.get("title") or ""
    if title != end.get("label"):
        E(f"title「{title}」要和最后一项的 label「{end.get('label')}」一致：片名就是最后一个标签")
    if zh and not title.startswith("一"):
        W(f"片名「{title}」不是「一 + 量词 + 城市」的格式（一盏潮汕）")

    proc = d.get("process", [])
    if len(proc) != 6:
        E(f"process 要 6 步，现在 {len(proc)}")
    elif proc != ids[-7:-1]:
        E(f"process {proc} 要正好是收尾前的 6 镜 {ids[-7:-1]}")

    body = items[:-1]
    for i, it in enumerate(items):
        tag = f"{it.get('id')} {it.get('label')}"
        for k in ("label", "chapter", "subject_en", "arc", "material", "bg", "tone"):
            if not it.get(k):
                E(f"{tag} 缺 {k}")
        if it.get("arc") and it["arc"] not in ARCS:
            E(f"{tag} arc 要是 {sorted(ARCS)}")
        if it.get("tone") and it["tone"] not in ("light", "dark"):
            E(f"{tag} tone 要是 light / dark")
        lab = it.get("label", "")
        if zh and len(lab) > 6 and i < n - 1:
            E(f"{tag} 标签超过 6 个字")
        if not zh and len(lab) > 18:
            E(f"{tag} label longer than 18 characters")
        if i < n - 1 and not str(it.get("source", "")).startswith("http"):
            E(f"{tag} 没有出处链接（查不到就删掉，不编）")
        if i > 0:
            if it.get("link") not in LINKS:
                E(f"{tag} link 要是 {sorted(LINKS)}")
            elif not it.get("why"):
                W(f"{tag} 没写 why（和上一镜为什么接得上）")

    first = items[0]
    if first.get("arc") != "horizon" or not first.get("motion"):
        W("第一镜最好是会动的自然景（地平线 + motion），用来撑住慢的开头（潮汕片是南澳海潮）")

    chap = sum(1 for it in body[1:] if it.get("link") == "chapter")
    if chap > 0.4 * (len(body) - 1):
        W(f"{chap} 处相邻关系只是换章，太多。尽量让相邻两镜有因果 / 同材质 / 同色")

    light = [i for i, it in enumerate(body) if it.get("tone") == "light"]
    ratio = len(light) / max(1, len(body))
    if not 0.18 <= ratio <= 0.38:
        W(f"亮底占 {ratio:.0%}，潮汕片是 10/37 ≈ 27%（暗底为主、亮底成簇）")
    isolated = [i for i in light if (i - 1 not in light) and (i + 1 not in light)]
    if len(isolated) > 4:
        W(f"孤立的亮底有 {len(isolated)} 个，亮底最好一簇一簇出现")

    mot = [it for it in body if it.get("motion")]
    if not 4 <= len(mot) <= 8:
        W(f"标了 motion 的有 {len(mot)} 镜，建议 4–8（每镜一条 4 秒图生视频，480p 约 $0.36）")

    # 给用户确认的表
    print(f"\n{d.get('city')} · 片名「{title}」 · {n} 镜 · 亮底 {len(light)} · 要动 {len(mot)}\n")
    print("| # | 标签 | 章 | 弧面 | 底 | 动 | 和上一镜 | 出处 |")
    print("|---|---|---|---|---|---|---|---|")
    for it in items:
        src = it.get("source", "")
        host = src.split("/")[2] if src.startswith("http") else ""
        print(f"| {it.get('id')} | {it.get('label')} | {it.get('chapter')} | {it.get('arc')} | "
              f"{'亮' if it.get('tone') == 'light' else '暗'} | {'✓' if it.get('motion') else ''} | "
              f"{it.get('link', '')}：{it.get('why', '')} | {host} |")
    print()
    for e in err:
        print("ERROR", e)
    for w in warn:
        print("WARN ", w)
    print(f"\n{len(err)} 个错误，{len(warn)} 个提醒")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
