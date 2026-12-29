"""今日新增：把「前一個交易日的篩選清單」寫進 site/screener.json 的 prev，網站用它找出今天才出現的股票。

用法：python screener/mark_new.py            （每日流程，在 RS 與型態篩選都跑完之後）
      python screener/mark_new.py --backfill （從 git 歷史補建清單紀錄，只需要跑一次）

- 清單＝必要條件全過（含 RS 門檻），和網站的判斷相同；型態從 VCP 變成 COH 不算新增
- 紀錄存在 screener/cache/listed_history.json：{資料日: {代號: 型態}}
- 同一天重跑不會拿自己當前一天；RS 與篩選資料日不同時不寫入紀錄
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
HIST = ROOT / "screener" / "cache" / "listed_history.json"
KEEP = 60


def listed(sc, data):
    out = {}
    for it in sc["items"]:
        s = data["stocks"].get(it["code"])
        if s and s.get("rs") is not None and s["rs"] > sc["rs_min"] and all(r[1] for r in it["req"]):
            out[it["code"]] = it["pattern"]
    return out


def load(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def backfill(hist):
    def git(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    for h in git("log", "--reverse", "--format=%h", "--", "site/screener.json").split():
        try:
            sc, d = (json.loads(git("show", f"{h}:site/{f}.json")) for f in ("screener", "data"))
        except (subprocess.CalledProcessError, ValueError):
            continue
        if sc["as_of"] == d["as_of"]:
            hist[sc["as_of"]] = listed(sc, d)


def main():
    hist = load(HIST, {})
    if "--backfill" in sys.argv:
        backfill(hist)
    sc, d = load(SITE / "screener.json"), load(SITE / "data.json")
    day = sc["as_of"]
    if d["as_of"] == day:
        hist[day] = listed(sc, d)
    else:
        print(f"[今日新增] RS {d['as_of']} 與篩選 {day} 資料日不同，今天不寫入清單紀錄")
    before = [k for k in sorted(hist) if k < day]
    sc["prev"] = {"as_of": before[-1], "listed": hist[before[-1]]} if before else None
    HIST.write_text(json.dumps({k: hist[k] for k in sorted(hist)[-KEEP:]}, ensure_ascii=False, indent=0), encoding="utf-8")
    (SITE / "screener.json").write_text(json.dumps(sc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    new = [c for c in hist.get(day, {}) if before and c not in hist[before[-1]]]
    print(f"[今日新增] {day} 比 {before[-1] if before else '（無前一日）'}：{len(new)} 檔 {' '.join(new)}")


if __name__ == "__main__":
    main()
