# AI 검수 게이트 (work-gate)

유튜브 채널 **일하는 ai (@easyworkingai)** 영상
"AI한테 회사 문서 맡길 때 제가 거는 검수 게이트"에서 약속한 자료입니다.

AI한테 회사 문서를 맡길 때, 맡기기 전에 한 번(사전 게이트), 받고 나서 한 번(사후 게이트) 걸러서 틀린 답이 그대로 제출되지 않게 하는 방법입니다. 기획안·제안서·보고서·경비 정산에 그대로 쓸 수 있습니다.

## 들어 있는 것

- [`work-gate-skill-package/`](work-gate-skill-package/) — 게이트 스킬 패키지 (11개 파일)
  - `SKILL.md` — 스킬 본문
  - `prompt-pack.md` — 바로 복사해 쓰는 프롬프트
  - `templates/` — 검수 기준 설계, 흐름 설계, 사전 검수, 감사 목록 양식
  - `examples/` — 기획안·제안서·경비 예시
  - `gate-verify.py` — 모델 밖 독립 검증기 (해시·원문 인용·독립 재계산·STOP)
- [`expense-experiment/`](expense-experiment/) — 영상 속 실험 파일 (33개 파일)
  - `files/` — 가상 상호·금액으로 만든 경비 파일 10개
  - `prompt-for-both-models.txt` — 두 AI에게 준 부탁 문장
  - `answer-key.json` — 정답표
  - `gate-verify.py` — 검증기

실험 파일은 가상 상호·금액으로 만든 파일입니다. 실제 개인정보는 없습니다.

## 전체 다운로드

[ZIP으로 받기](https://github.com/aieeiee/ai-work-gate/archive/refs/heads/main.zip)

## 라이선스

MIT
