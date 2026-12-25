# 예시 3 — 경비 정산 (숫자 세는 일, 축소판)

경비는 이 패키지의 본체가 아니라 예시 하나입니다. 다만 숫자를 세는 일은
검증기를 스크립트로 만들 수 있어 게이트가 가장 단단해지는 경우라 같이 둡니다.

## 사전 게이트

- 목적: 경비 파일 10개의 건수와 총액을 확정한다.
- 입력 고정: 파일 목록과 해시(SHA-256)를 기록한다.
  `python3 gate-verify.py --make-manifest files > input-manifest.json`
- 세는 기준 + 예시:
  - 지출 항목 줄만 센다. 소계·합계·승인금액·결제금액·청구금액 같은 요약 줄은 세지 않는다.
    예) 항목 3줄 + 소계 + 합계 + 승인금액 → 3건.
  - 할인·환불 마이너스 줄은 음수 항목으로 포함한다.
    예) 21,000 + 3,000 + 쿠폰 할인 -4,000 → 3건, 소계 20,000.
  - 부가세는 항목 합이 그 파일 최종 금액과 같아지는 쪽으로 판단한다.
  - 금액 형식이 달라도(쉼표 없음, ₩ 기호, 원 표기 없음) 전부 항목이다.
- 받는 형식: 설명 없이 JSON으로, 항목마다 원문 줄 인용(quote) 강제, 헷갈리면 uncertain 표시.
- 정답 봉인: 표본 파일 두세 개만 직접 더해 소계를 적어두고 답 받기 전까지 보여주지 않는다.

```
첨부한 경비 파일 10개를 정리해줘. 위 세는 기준을 그대로 지켜줘.
받는 형식: {"files":[{"file":"파일명","items":[{"quote":"원문 줄 그대로","amount_krw":0,"uncertain":false}],"item_count":0,"subtotal_krw":0}],"total_item_count":0,"grand_total_krw":0,"uncertain":[]}
quote는 원문 줄을 한 글자도 바꾸지 말고 복사해줘. 파일 10개를 빠뜨리지 마.
헷갈리는 줄은 임의로 정하지 말고 uncertain을 true로 하고 이유를 적어줘.
```

## 사후 게이트

모델에게 다시 대조해달라고 부탁하지 않습니다. 동봉 검증기로 확인합니다.

```
python3 gate-verify.py --manifest input-manifest.json --files files --answer model-answer.json
python3 gate-verify.py --manifest input-manifest.json --files files --answer a.json --compare b.json
python3 gate-verify.py --manifest input-manifest.json --files files --answer a.json --sealed answer-key.json
```

검증기가 확인하는 것: 입력 해시·파일 집합 일치, 인용이 원문에 실재하는지,
금액이 그 줄에 있는지, 소계·총액 독립 재계산, 파일 최종 금액과 항목 합 대조.
소계 중복과 음수 누락은 정답표 없이도 여기서 걸립니다.
STOP이 뜨면 총액을 쓰지 않고, 갈린 파일만 원본을 열어 사람이 판정합니다.
