#!/usr/bin/env python3
"""앞뒤 검수 게이트 — 뒤 게이트 독립 검증기.

모델의 답(JSON)을 믿지 않고 기계로 다시 확인한다.
- 입력 파일 목록·해시가 매니페스트와 같은지
- 답의 파일 집합이 입력과 정확히 같은지 (누락·중복·추가)
- 항목마다 원문 줄 인용이 실제 파일에 그대로 있는지, 금액이 그 줄에 있는지
- 소계·총액을 항목 금액으로 독립 재계산해 모델이 쓴 숫자와 맞는지
- 파일 안 최종 금액(승인금액·결제금액·청구금액·합계·총액 등)과 소계가 같은지
- 불확실 표시가 있으면 무조건 중단(사람 판정)
- 선택: 봉인 정답표와 대조, 다른 모델 답과 교차 대조

사용법:
  python3 gate-verify.py --make-manifest files > input-manifest.json
  python3 gate-verify.py --manifest input-manifest.json --files files --answer model-answer.json
  python3 gate-verify.py --manifest input-manifest.json --files files --answer a.json --compare b.json --sealed answer-key.json

종료 코드: 0 = 통과, 2 = 중단(갈린 곳 있음, 사람 판정 필요)
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

FINAL_LABELS = ["승인금액", "결제금액", "청구금액", "환불 합계", "합계", "총액"]

def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def numbers_in(text):
    return [int(n.replace(",", "")) for n in re.findall(r"-?\d[\d,]*", text)]

def final_amount(text):
    """파일 안 최종 금액 줄의 마지막 값을 찾는다. 없으면 None."""
    found = None
    for line in text.splitlines():
        for label in FINAL_LABELS:
            if label in line:
                nums = numbers_in(line.split(label, 1)[1])
                if nums:
                    found = nums[-1]
    return found

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-manifest", metavar="DIR")
    ap.add_argument("--manifest"); ap.add_argument("--files")
    ap.add_argument("--answer"); ap.add_argument("--compare"); ap.add_argument("--sealed")
    a = ap.parse_args()

    if a.make_manifest:
        d = Path(a.make_manifest)
        files = sorted(p.name for p in d.iterdir() if p.is_file())
        print(json.dumps({"files": [{"file": f, "sha256": sha256(d / f)} for f in files]},
                         ensure_ascii=False, indent=2))
        return 0

    problems, rows = [], []
    manifest = load(a.manifest)["files"]
    man = {m["file"]: m["sha256"] for m in manifest}
    fdir = Path(a.files)

    # 1) 입력 고정 확인: 파일이 바뀌었거나 빠졌으면 여기서 중단
    for name, h in man.items():
        p = fdir / name
        if not p.exists(): problems.append(f"입력 파일 없음: {name}")
        elif sha256(p) != h: problems.append(f"입력 파일 해시 불일치(내용이 바뀜): {name}")
    extra = {p.name for p in fdir.iterdir() if p.is_file()} - set(man)
    if extra: problems.append(f"매니페스트에 없는 파일이 섞임: {sorted(extra)}")

    ans = load(a.answer)
    afiles = ans.get("files", [])
    names = [f.get("file") for f in afiles]
    if len(names) != len(set(names)): problems.append("답에 같은 파일이 중복됨")
    if set(names) != set(man):
        problems.append(f"답의 파일 집합이 입력과 다름. 누락={sorted(set(man)-set(names))} 추가={sorted(set(names)-set(man))}")
    if ans.get("uncertain"): problems.append(f"모델이 불확실로 표시한 항목 있음 → 사람 판정: {ans['uncertain']}")

    sealed = {f["file"]: f for f in load(a.sealed)["files"]} if a.sealed else {}
    compare = {f["file"]: f for f in load(a.compare)["files"]} if a.compare else {}

    recalc_total, recalc_count = 0, 0
    for f in afiles:
        name, items = f.get("file"), f.get("items", [])
        text = (fdir / name).read_text(encoding="utf-8") if (fdir / name).exists() else ""
        # 2) 원문 줄 인용 강제 + 금액이 그 줄에 실제로 있는지
        for it in items:
            q, amt = str(it.get("quote", "")).strip(), it.get("amount_krw")
            if it.get("uncertain"): problems.append(f"{name}: 불확실 항목 → 사람 판정: {q}")
            if not q or q not in text:
                problems.append(f"{name}: 원문에 없는 줄 인용: {q!r}")
            elif not isinstance(amt, int) or abs(amt) not in [abs(n) for n in numbers_in(q)]:
                problems.append(f"{name}: 금액 {amt}이 인용한 줄에 없음: {q!r}")
            elif amt < 0 and "-" not in q:
                problems.append(f"{name}: 음수 금액인데 원문 줄에 마이너스가 없음: {q!r}")
        # 3) 독립 재계산: 모델이 쓴 소계·건수를 믿지 않는다
        my_sum = sum(it["amount_krw"] for it in items if isinstance(it.get("amount_krw"), int))
        if my_sum != f.get("subtotal_krw"):
            problems.append(f"{name}: 소계 재계산 불일치. 항목 합={my_sum:,} 모델 표기={f.get('subtotal_krw')}")
        if len(items) != f.get("item_count"):
            problems.append(f"{name}: 건수 재계산 불일치. 항목 수={len(items)} 모델 표기={f.get('item_count')}")
        # 4) 파일 안 최종 금액과 소계 대조 (소계 중복·항목 누락을 정답표 없이도 잡는다)
        fin = final_amount(text)
        if fin is not None and fin != my_sum:
            problems.append(f"{name}: 파일 최종 금액 {fin:,}원과 항목 합 {my_sum:,}원이 다름 (요약 줄 중복 또는 항목 누락 의심)")
        # 5) 봉인 정답·다른 모델과 대조
        s = sealed.get(name)
        if s and (s["item_count"] != len(items) or s["subtotal_krw"] != my_sum):
            problems.append(f"{name}: 봉인 정답과 다름. 정답 {s['item_count']}건 {s['subtotal_krw']:,}원 / 답 {len(items)}건 {my_sum:,}원")
        c = compare.get(name)
        if c and (c.get("item_count") != len(items) or c.get("subtotal_krw") != my_sum):
            problems.append(f"{name}: 다른 모델 답과 갈림. 이 답 {len(items)}건 {my_sum:,}원 / 다른 답 {c.get('item_count')}건 {c.get('subtotal_krw')}원")
        recalc_total += my_sum; recalc_count += len(items)
        rows.append((name, len(items), my_sum, fin,
                     s["subtotal_krw"] if s else None,
                     c.get("subtotal_krw") if c else None))

    if recalc_total != ans.get("grand_total_krw"):
        problems.append(f"전체 총액 재계산 불일치. 파일 합={recalc_total:,} 모델 표기={ans.get('grand_total_krw')}")
    if recalc_count != ans.get("total_item_count"):
        problems.append(f"전체 건수 재계산 불일치. 파일 합={recalc_count} 모델 표기={ans.get('total_item_count')}")

    print("| 파일 | 건수 | 항목 합(재계산) | 파일 최종 금액 | 봉인 정답 | 다른 모델 |")
    print("|---|---|---|---|---|---|")
    for name, cnt, ssum, fin, seal, comp in rows:
        fmt = lambda v: f"{v:,}" if isinstance(v, int) else "-"
        print(f"| {name} | {cnt} | {ssum:,} | {fmt(fin)} | {fmt(seal)} | {fmt(comp)} |")
    print(f"\n재계산 전체: {recalc_count}건 {recalc_total:,}원")
    if problems:
        print("\nSTOP — 갈린 곳이 있어 멈춥니다. 총액을 쓰지 말고 아래부터 원본으로 판정하세요.")
        for p in problems: print(f"- {p}")
        return 2
    print("\nPASS — 독립 재계산·원문 인용·최종 금액 대조를 모두 통과했습니다.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
