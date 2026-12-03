# 스크린리더 과제 테스트: axe는 0건, 그런데 시각장애인은 1/4만 성공

![QA](https://github.com/rbghd45/screen-reader-qa-agent/actions/workflows/qa.yml/badge.svg)

접근성 자동 점검(axe-core)을 통과한 화면에서도 스크린리더 사용자가 실제로 일을 끝내지 못하는 경우를 잡는 테스트 도구입니다.
브라우저의 접근성 트리를 **스크린리더처럼 한 칸씩 쓸어 넘기며 읽고**, 사람이 쓴 과제 시나리오("관심 공고로 저장하기")를 끝까지 수행할 수 있는지 판정합니다.

작성: 황규홍 (Kyu Hong Whang) | QA 엔지니어 4년 9개월 | 시각장애인용 보조공학기기 QA 경력

## 결과

같은 데모 서비스(JobBoard Lite)를 결함이 있는 버전과 수정 버전으로 돌린 결과입니다.

| 지표 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| axe-core 메인 화면 critical/serious 위반 | **0건** | 0건 |
| 스크린리더 과제 성공 | **1/4** | **4/4** |

| 과제 | 수정 전 | 수정 후 | 수정 전에 막힌 이유 |
| --- | --- | --- | --- |
| SR-01 검색해서 공고에 지원하기 | 통과 18회 | 통과 18회 | - |
| SR-02 공고 두 개에 연달아 지원하기 | 실패 36회 / 예산 30 | 통과 25회 | 지원 직후 포커스가 사라져 맨 위부터 다시 읽음 ([BUG-003](docs/bug_reports/BUG-003.md)) |
| SR-03 관심 공고로 저장하기 | 실패 43회 / 예산 25 | 통과 20회 | 별표가 버튼이 아니라 "흰 별"로만 읽힘 ([BUG-004](docs/bug_reports/BUG-004.md)) |
| SR-04 지원 창 열었다가 닫기 | 실패 40회 / 예산 45 | 통과 37회 | 닫기 버튼이 이름 없이 "버튼"으로만 읽힘 ([BUG-002](docs/bug_reports/BUG-002.md)) |

숫자는 과제를 끝내기까지의 스와이프 수입니다. 예산은 결함 없는 버전 실측치의 1.2배를 5 단위로 올린 값이고, 넘으면 "기능은 되지만 쓰기 어렵다"로 보고 실패 처리합니다.
전체 낭독 로그: [reports/screen_reader/report.md](reports/screen_reader/report.md)

### 화면을 보지 않고 테스트하는 모습

초록 상자가 스크린리더 커서, 아래 자막이 실제로 읽히는 말, 오른쪽 위가 스와이프 수입니다.

**SR-03 수정 전**: 별표가 "흰 별"로만 읽혀 저장 버튼을 끝내 찾지 못함

![SR-03 before](docs/images/SR-03_before.gif)

| SR-02 수정 전: 지원 후 맨 위로 튕김 | SR-02 수정 후: 지원한 공고에서 바로 이어 읽음 |
| --- | --- |
| ![SR-02 before](docs/images/SR-02_before.gif) | ![SR-02 after](docs/images/SR-02_after.gif) |

## 왜 만들었나

시각장애인용 스마트폰(엠블루)을 QA하면서 가장 많이 들은 사용자 불편은 "버튼이 뭔지 모르겠다", "누르고 나니 어디 있는지 모르겠다"였습니다.
이런 결함은 규칙 검사 도구로는 잘 안 잡힙니다. 클릭 핸들러가 붙은 `<span>`은 검사 대상이 아니고, 화면을 다시 그린 뒤 포커스가 어디로 갔는지는 규칙으로 정의되지 않기 때문입니다.
그래서 "속성이 붙어 있는가" 대신 **"이 사람이 이 일을 끝낼 수 있는가"**를 자동으로 확인하도록 만들었습니다.

## 어떻게 동작하나

```yaml
# sr_agent/tasks.yaml: 과제는 사람이 읽는 말로만 쓴다 (선택자, 좌표 없음)
- id: SR-03
  title: 관심 공고로 저장하기
  budget: 25
  steps:
    - go_to: {role: button, name: AI 서비스 QA 관심 공고}
    - tap: {}
    - hear: 켜짐
```

1. Chrome DevTools Protocol로 접근성 트리를 받아 스크린리더 읽기 순서대로 펼침
2. 한 항목씩 "다음으로 쓸기"하며 TalkBack 말투(`AI 서비스 QA 관심 공고, 버튼, 꺼짐`)로 읽음
3. 찾는 항목이 나오면 두 번 탭, 입력, 들린 말 확인
4. 동작 뒤 포커스가 사라지면 "포커스 유실"로 기록하고 실제처럼 처음부터 다시 탐색
5. aria-live 안내 문구 변화도 "알림"으로 기록
6. 수정 전/후를 같은 과제로 돌려 표, 낭독 로그, GIF로 비교

pytest에도 연결되어 있어 CI에서 매번 돌아갑니다. 알려진 결함은 `xfail(strict=True)`로 버그 리포트와 묶여 있어, 결함이 고쳐지면 테스트가 먼저 알려 줍니다.

## 실행

```bash
pip install -r requirements.txt
python -m playwright install chromium

pytest                                 # 전체 66개: 60 passed, 6 xfailed
pytest tests/sr                        # 스크린리더 과제만
python -m sr_agent.run                 # 수정 전/후 비교 리포트 -> reports/screen_reader/
python -m sr_agent.run --gif SR-03     # 과제 녹화 GIF (수정 버전은 --fixed)
python -m demo_app.server [--fixed]    # 데모 서비스 직접 열기
python -m tools.make_media             # README 이미지/GIF 다시 만들기 (CI media 워크플로가 자동 실행)
```

## 함께 들어 있는 것

과제 테스트를 받쳐 주는 기본 자동화입니다. 짧게만 적습니다.

| 경력에서 하던 일 | 이 저장소의 자동화 |
| --- | --- |
| 이커머스 주문/결제 E2E, 매주 배포 전 회귀 | Playwright E2E 20개 (Page Object, 모바일 375px 포함) |
| 운영 중 API 연동 점검 | API 계약 테스트 20개 (JSON Schema, 상태 코드, 오류 응답) |
| 다국가 VOC triage, 주 1회 전주 대비 증감 보고 | VOC 분류와 주간 리포트 생성 도구 ([예시](reports/voc/weekly_report.md)) |
| 재현 경로와 완료 조건을 넣은 개발 요청서 | 버그 리포트 4건, TC ID와 테스트 추적표 자동 생성 |

```
demo_app/      테스트 대상 데모 서비스 (--fixed로 수정 버전 실행)
sr_agent/      스크린리더 시뮬레이터, 과제 실행기, 리포트/GIF 생성
tests/         sr(스크린리더 과제), e2e, api, a11y(axe), tools
tools/         VOC 리포트, TC 추적표 생성
docs/          테스트 계획서, TC 추적표, 버그 리포트
```

## 한계

- 실제 TalkBack/VoiceOver가 아니라 Chromium 접근성 트리를 기준으로 한 시뮬레이션입니다. 기기별 읽기 순서나 음성 차이는 실기기 확인이 필요하고, 각 버그 리포트의 완료 조건에 수동 확인 항목으로 남겨 두었습니다.
- 스와이프 예산은 사용자 피로도를 숫자로 근사한 값이라, 실제 사용자 테스트로 보정이 필요합니다.

## AI 활용에 대해

Claude Code와 함께 만들었습니다. 어떤 결함을 문제로 볼지, 과제와 스와이프 예산, 통과 기준은 접근성 기기 QA 경험을 바탕으로 직접 정했고, 코드는 AI와 같이 작성한 뒤 전부 실행해 확인했습니다.

---

### English summary

**axe-core reports 0 violations, yet a screen reader user completes only 1 of 4 tasks.**
This repo walks the browser accessibility tree the way a screen reader does (swipe by swipe, spoken in TalkBack-style Korean) and checks whether a person can actually finish real tasks written in plain language, such as "save this job to favorites".

- Before fix: 1/4 tasks passed. After fix: 4/4. axe-core: 0 blocking issues in both.
- Catches what rule checkers miss: a clickable `<span>` star read as "white star", focus lost after a list re-render, an unnamed close button.
- Each task has a swipe budget (1.2x the clean run); going over means "works, but too tiring to use".
- Produces a before/after report, full speech logs and GIF recordings; runs in pytest and GitHub Actions, with known defects tracked as `xfail(strict=True)` linked to bug reports.
- Also includes Playwright E2E, API contract tests and a VOC weekly report tool.

Built from my experience as a QA engineer for assistive devices for blind users. Developed with Claude Code; task design, budgets and pass/fail criteria are my own.
