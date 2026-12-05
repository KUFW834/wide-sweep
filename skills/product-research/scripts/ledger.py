#!/usr/bin/env python3
"""候选池台账：给 product-research 技能用的确定性记账工具。

解决的问题：模型搜到第一批产品后容易把它们当成整个市场，后续只在这几个里
反复比较。台账把「候选池覆盖度」变成可计算的指标，并强制用缺口驱动下一轮。

用法（无第三方依赖）：
  python3 ledger.py init  --file research/x-ledger.json --category "降噪耳机" \
                          --mode standard --budget 300-3000 --scenarios "通勤,游戏" \
                          --brands "Sony,Bose,Apple,漫步者"
  python3 ledger.py add   --file research/x-ledger.json --batch batch.json [--round 2]
  python3 ledger.py report --file research/x-ledger.json [--md]
  python3 ledger.py gaps  --file research/x-ledger.json
  python3 ledger.py shortlist --file research/x-ledger.json --models "Sony WH-1000XM6,Bose QC Ultra"

batch.json 格式（list 或 {"candidates": [...], "queries": "q1;q2"}）：
  [{"model": "Sony WH-1000XM6", "brand": "Sony", "price": 2999,
    "scenario": ["通勤", "降噪"], "sources": ["https://..."], "notes": "..."}]

台账是唯一事实来源：每轮先 gaps，再搜缺口，再 add，再 report，
report 说 SATURATED 才允许进入对比和短名单。
"""
import argparse
import json
import os
import re
import sys
from datetime import date

MODES = {
    "quick": {"models": 12, "brands": 5, "bands": 3, "per_scenario": 2, "marginal": 0.25, "stable": 2},
    "standard": {"models": 30, "brands": 8, "bands": 4, "per_scenario": 3, "marginal": 0.20, "stable": 2},
    "deep": {"models": 50, "brands": 12, "bands": 5, "per_scenario": 4, "marginal": 0.15, "stable": 2},
}
BAND_MIN_COVER = 3  # 一个价位段至少 3 个候选才算覆盖


def norm(text):
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (text or "").lower())


def model_key(brand, model):
    """品牌 + 型号去噪后比较：型号里重复写了品牌前缀不算新型号。"""
    nb, nm = norm(brand), norm(model)
    if nb and nm.startswith(nb) and len(nm) > len(nb):
        nm = nm[len(nb):]
    return nb + "|" + (nm or norm(model))


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def make_bands(lo, hi, n=5):
    lo, hi = int(lo), int(hi)
    if hi <= lo:
        return []
    span = hi - lo
    step = max(1, span // n + (1 if span % n else 0))
    bands, cur = [], lo
    for i in range(n):
        nxt = hi if i == n - 1 else cur + step
        bands.append({"label": f"{cur}-{nxt}", "min": cur, "max": nxt})
        cur = nxt
    return bands


def band_of(price, bands):
    if price is None or not bands:
        return ""
    try:
        price = float(price)
    except (TypeError, ValueError):
        return ""
    for b in bands:
        if b["min"] <= price <= b["max"]:
            return b["label"]
    return bands[-1]["label"] if price > bands[-1]["max"] else bands[0]["label"]


def parse_range(text):
    if not text:
        return None, None
    m = re.match(r"^\s*(\d+)\s*-\s*(\d+)\s*$", text)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def split_list(text):
    return [x.strip() for x in re.split(r"[,，;；]", text or "") if x.strip()]


# ---------------------------------------------------------------- commands
def cmd_init(args):
    lo, hi = parse_range(args.budget)
    bands = make_bands(lo, hi) if lo is not None else []
    ledger = {
        "category": args.category,
        "mode": args.mode,
        "created": str(date.today()),
        "budget": {"min": lo, "max": hi},
        "bands": bands,
        "scenarios": split_list(args.scenarios),
        "brands": split_list(args.brands),
        "rounds": [],
        "candidates": [],
    }
    save(args.file, ledger)
    print(f"created {args.file}: {args.category} / {args.mode}")
    if bands:
        print("bands: " + " | ".join(b["label"] for b in bands))
    return 0


def cmd_add(args):
    ledger = load(args.file)
    batch = load(args.batch)
    if isinstance(batch, dict):
        candidates = batch.get("candidates") or []
        queries = batch.get("queries") or []
        if isinstance(queries, str):
            queries = split_list(queries)
    else:
        candidates, queries = batch, []

    known = {model_key(c.get("brand"), c.get("model")): c for c in ledger["candidates"]}
    added, skipped = 0, 0
    for raw in candidates:
        model = (raw.get("model") or "").strip()
        if not model:
            continue
        key = model_key(raw.get("brand"), model)
        if key in known:
            dup = known[key]
            if raw.get("price") not in (None, "") and dup.get("price") in (None, ""):
                try:
                    dup["price"] = float(raw["price"])
                except (TypeError, ValueError):
                    pass
            for url in raw.get("sources") or []:
                if url and url not in dup["sources"]:
                    dup["sources"].append(url)
            for sc in raw.get("scenario") or []:
                if sc not in dup["scenario"]:
                    dup["scenario"].append(sc)
            skipped += 1
            continue
        price = raw.get("price")
        try:
            price = float(price) if price not in (None, "") else None
        except (TypeError, ValueError):
            price = None
        cand = {
            "model": model,
            "brand": (raw.get("brand") or "").strip(),
            "price": price,
            "currency": raw.get("currency") or "CNY",
            "band": raw.get("band") or band_of(price, ledger.get("bands")),
            "scenario": [s for s in (raw.get("scenario") or [])],
            "sources": [u for u in (raw.get("sources") or []) if u],
            "notes": raw.get("notes") or "",
            "round": int(raw.get("round") or args.round or (len(ledger["rounds"]) + 1)),
        }
        ledger["candidates"].append(cand)
        known[key] = cand
        added += 1

    round_no = args.round or (len(ledger["rounds"]) + 1)
    rec = next((r for r in ledger["rounds"] if r["n"] == round_no), None)
    if rec is None:
        rec = {"n": round_no, "date": str(date.today()), "queries": [], "added": 0, "total": 0}
        ledger["rounds"].append(rec)
        ledger["rounds"].sort(key=lambda r: r["n"])
    rec["queries"] = list(dict.fromkeys(rec.get("queries", []) + list(queries)))
    rec["added"] = int(rec.get("added") or 0) + added
    rec["total"] = len(ledger["candidates"])

    save(args.file, ledger)
    stats = coverage(ledger)
    print(f"round {round_no}: +{added} new, {skipped} dup skipped, "
          f"pool={stats['models']} models / {stats['brands']} brands")
    return 0


def brand_covered(label, brands):
    names = [norm(x) for x in label.split("=") if x.strip()]
    return any(n in brands or any(n in b or b in n for b in brands) for n in names)


def coverage(ledger):
    cands = ledger["candidates"]
    brands = {norm(c["brand"]) for c in cands if c.get("brand")}
    brand_label = {b: norm(b) for b in (ledger.get("brands") or [])}
    bands = {c["band"] for c in cands if c.get("band")}
    per_scenario = {}
    for s in ledger.get("scenarios") or []:
        per_scenario[s] = sum(1 for c in cands if s in (c.get("scenario") or []))
    # 每轮新增率
    rates = []
    for r in ledger.get("rounds") or []:
        if int(r.get("n") or 1) < 2:
            continue  # 第 1 轮是播种，边际递减从第 2 轮才有意义
        before = max(1, int(r.get("total") or 0) - int(r.get("added") or 0))
        rates.append((int(r.get("n") or 2), int(r.get("added") or 0) / before))
    target = MODES.get(ledger.get("mode") or "standard", MODES["standard"])
    models_ok = len(cands) >= target["models"]
    brands_ok = len(brands) >= target["brands"]
    bands_ok = len(bands) >= target["bands"]
    scen_ok = all(v >= target["per_scenario"] for v in per_scenario.values()) if per_scenario else True
    tail = rates[-target["stable"]:]
    marginal_ok = len(tail) == target["stable"] and all(x[1] < target["marginal"] for x in tail)
    saturated = models_ok and brands_ok and bands_ok and scen_ok and marginal_ok
    return {
        "models": len(cands), "brands": len(brands), "bands": len(bands),
        "per_scenario": per_scenario, "rates": rates,
        "target": target, "checks": {
            "models": models_ok, "brands": brands_ok, "bands": bands_ok,
            "scenarios": scen_ok, "marginal": marginal_ok,
        },
        "saturated": saturated,
        "declared_brands": [b for b in (ledger.get("brands") or [])
                            if not brand_covered(b, brands)],
        "band_counts": {b["label"]: sum(1 for c in cands if c.get("band") == b["label"])
                        for b in (ledger.get("bands") or [])},
    }


def fmt_gaps(ledger, stats):
    lines = []
    if stats["declared_brands"]:
        lines.append("品牌缺口（0 候选）：" + "、".join(stats["declared_brands"]))
    thin = [f"{label}({n})" for label, n in stats["band_counts"].items() if n < BAND_MIN_COVER]
    if thin:
        lines.append("价位段覆盖不足：" + "、".join(thin))
    thin_sc = [f"{s}({n})" for s, n in stats["per_scenario"].items()
               if n < stats["target"]["per_scenario"]]
    if thin_sc:
        lines.append("场景覆盖不足：" + "、".join(thin_sc))
    return lines


def next_queries(ledger, stats):
    cat = ledger.get("category") or "产品"
    qs = []
    for b in stats["declared_brands"][:4]:
        qs.append(f"{b} {cat} 评测 2026")
    for label in [l for l, n in stats["band_counts"].items() if n < BAND_MIN_COVER][:3]:
        qs.append(f"{label}元 {cat} 推荐")
    for s, n in stats["per_scenario"].items():
        if n < stats["target"]["per_scenario"]:
            qs.append(f"{s} {cat} 推荐 评测")
    qs.append(f"{cat} 差评 翻车 退货")
    qs.append(f"best {cat} 2026 reddit")
    return qs


def cmd_report(args):
    ledger = load(args.file)
    stats = coverage(ledger)
    t = stats["target"]
    print(f"# {ledger['category']} — 候选池")
    print(f"模式 {ledger['mode']} · 目标 ≥{t['models']} 型号 / ≥{t['brands']} 品牌 / "
          f"≥{t['bands']} 价位段 · 场景每项 ≥{t['per_scenario']}")
    print(f"现状 {stats['models']} 型号 · {stats['brands']} 品牌 · "
          f"{stats['bands']} 价位段" +
          (" · " + "、".join(f"{s} {n}" for s, n in stats["per_scenario"].items())
           if stats["per_scenario"] else ""))
    if stats["rates"]:
        print("轮次新增率：" + " → ".join(f"R{n} {r*100:.0f}%" for n, r in stats["rates"]))
    checks = stats["checks"]
    print("饱和判据：" + " | ".join(
        f"{k} {'✓' if v else '✗'}" for k, v in checks.items()))
    print("SATURATED ✓ 可以收敛对比" if stats["saturated"]
          else "NOT SATURATED ✗ 继续补缺口，不要下结论")

    lines = fmt_gaps(ledger, stats)
    if lines:
        print("\n缺口：")
        for ln in lines:
            print(" - " + ln)

    if args.md and ledger["candidates"]:
        print("\n| 产品 | 品牌 | 价格 | 价位段 | 场景 | 来源 | 轮次 |")
        print("|---|---|---|---|---|---|---|")
        for c in sorted(ledger["candidates"], key=lambda x: (x.get("price") or 0)):
            prices = f"{c['price']:g}" if isinstance(c.get("price"), (int, float)) else "?"
            scenarios = "/".join(c.get("scenario") or [])
            print(f"| {c['model']} | {c['brand'] or '?'} | {prices} | {c['band'] or '?'} | "
                  f"{scenarios} | {len(c['sources'])}源 | R{c['round']} |")
    return 0


def cmd_gaps(args):
    ledger = load(args.file)
    stats = coverage(ledger)
    if stats["saturated"]:
        print("SATURATED ✓ 没有必须补的缺口，可以收敛对比")
    else:
        lines = fmt_gaps(ledger, stats)
        for ln in lines or ["没有结构性缺口，但边际新增未连续下降——换角度再搜一轮"]:
            print("- " + ln)
    print("\n建议下一轮 query：")
    for q in next_queries(ledger, stats):
        print(f"  {q}")
    return 0


def tokens(text):
    return [norm(t) for t in re.split(r"\s+", text or "") if norm(t)]


def cmd_shortlist(args):
    ledger = load(args.file)
    wanted = split_list(args.models)
    hits, misses = [], []
    for name in wanted:
        toks = tokens(name)
        match = [c for c in ledger["candidates"]
                 if all(t in (norm(c.get("brand")) + "|" + norm(c.get("model"))) for t in toks)]
        (hits.extend(match[:1]) if match else misses.append(name))
    if misses:
        print("台账里没有这些型号（没搜到就别说短名单）：" + "、".join(misses), file=sys.stderr)
    if hits:
        r1 = sum(1 for c in hits if c.get("round") == 1)
        print(f"短名单 {len(hits)} 个，其中第一轮就出现的 {r1} 个"
              f"（{r1 / len(hits) * 100:.0f}%）")
        if r1 / len(hits) > 0.7:
            print("⚠ 第一轮型号占比 >70%：仍在第一轮结果里打转，回去补缺口")
        elif len(hits) - r1 < 2:
            print("⚠ 非第一轮型号少于 2 个：至少留 2 个后补搜得到的候选，证明不是只看头条")
        for c in hits:
            print(f" - R{c['round']} {c['model']} ({c['brand']}) {c.get('price') or '?'}")
    return 0


def main():
    p = argparse.ArgumentParser(description="product-research candidate ledger")
    sub = p.add_subparsers(dest="cmd", required=True)

    i = sub.add_parser("init")
    i.add_argument("--file", required=True)
    i.add_argument("--category", required=True)
    i.add_argument("--mode", default="standard", choices=list(MODES))
    i.add_argument("--budget", help="价格区间，如 300-3000")
    i.add_argument("--scenarios", help="场景，逗号分隔")
    i.add_argument("--brands", help="预期品牌，逗号分隔（用于缺口检查）")

    a = sub.add_parser("add")
    a.add_argument("--file", required=True)
    a.add_argument("--batch", required=True)
    a.add_argument("--round", type=int)

    r = sub.add_parser("report")
    r.add_argument("--file", required=True)
    r.add_argument("--md", action="store_true")

    g = sub.add_parser("gaps")
    g.add_argument("--file", required=True)

    s = sub.add_parser("shortlist")
    s.add_argument("--file", required=True)
    s.add_argument("--models", required=True)

    args = p.parse_args()
    return {"init": cmd_init, "add": cmd_add, "report": cmd_report,
            "gaps": cmd_gaps, "shortlist": cmd_shortlist}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
