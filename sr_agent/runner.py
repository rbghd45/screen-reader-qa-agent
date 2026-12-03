"""시나리오 실행기: YAML로 적은 과제를 "들리는 것만으로" 수행하고 결과와 낭독 로그를 남긴다.

시나리오 단계
- go_to:  {role, name}   들리는 이름에 name이 포함된 항목이 나올 때까지 오른쪽으로 쓸기
- tap: true              지금 항목 두 번 탭
- type: "글자"           지금 편집창에 입력
- hear: "글자"           직전 동작 뒤 안내(aria-live, 포커스 이동)로 이 말이 들렸는지 확인
- focus_on: {role, name} 직전 동작 뒤 스크린리더 커서가 이 항목에 와 있는지 확인
- check: "글자"          지금 항목을 다시 읽었을 때 이 말(예: 켜짐)이 들리는지 확인
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from playwright.sync_api import Page

from sr_agent.reader import ROLE_KO, Item, ScreenReader

MAX_SWIPES_PER_TARGET = 120


@dataclass
class Issue:
    kind: str
    detail: str


@dataclass
class Result:
    task_id: str
    title: str
    passed: bool = True
    swipes: int = 0
    budget: int = 0
    failed_step: str = ""
    log: list[tuple[str, str]] = field(default_factory=list)  # (동작, 들린 말)
    issues: list[Issue] = field(default_factory=list)

    @property
    def over_budget(self) -> bool:
        return self.budget > 0 and self.swipes > self.budget


def load_tasks(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["tasks"]


def _matches(item: Item, target: dict) -> bool:
    role_ok = "role" not in target or item.role == target["role"]
    return role_ok and target.get("name", "") in item.name


class TaskRunner:
    def __init__(self, page: Page, base_url: str, observer=None):
        self.page = page
        self.base_url = base_url
        # observer(동작, 들린 말, 노드): 영상 녹화 때 화면에 자막과 커서 상자를 그리는 데 쓴다
        self.observer = observer or (lambda *a: None)

    def _say(self, res: Result, action: str, speech: str, node_id=None) -> None:
        res.log.append((action, speech))
        self.observer(action, speech, node_id)

    def run(self, task: dict) -> Result:
        res = Result(task["id"], task["title"], budget=task.get("budget", 0))
        self.page.goto(self.base_url + task.get("url", "/"))
        self.page.wait_for_selector(".job-card")
        sr = ScreenReader(self.page)
        heard_since_action: list[str] = []
        unlabeled_seen: set[int] = set()

        for step in task["steps"]:
            label = next(iter(step))
            try:
                if "go_to" in step:
                    target = step["go_to"]
                    found = False
                    heard_texts = []
                    # 한 바퀴(전체 항목 수)를 다 돌아도 없으면 "찾을 수 없음"
                    for _ in range(min(len(sr.items()) + 1, MAX_SWIPES_PER_TARGET)):
                        item, wrapped = sr.swipe_next()
                        res.swipes += 1
                        speech = item.speech()
                        heard_texts.append(speech)
                        self._say(res, "쓸기", speech, item.node_id)
                        if item.unlabeled and item.node_id not in unlabeled_seen:
                            unlabeled_seen.add(item.node_id)
                            res.issues.append(Issue("이름 없는 컨트롤", f'무엇을 하는 버튼인지 없이 \"{speech}\" 한 마디만 읽힘'))
                        if _matches(item, target):
                            found = True
                            break
                    if not found:
                        near = list(dict.fromkeys(t for t in heard_texts if any(s in t for s in ("별", "×"))))[:3]
                        if "버튼" in heard_texts:
                            near.append('이름 없는 "버튼"')
                        hint = f" (대신 들린 말: {', '.join(near)})" if near else ""
                        role_ko = ROLE_KO.get(target.get("role", ""), "항목")
                        raise AssertionError(f'"{target.get("name")}" {role_ko}을 한 바퀴 돌아도 찾지 못함{hint}')
                elif "tap" in step:
                    before_live = sr.live_text()
                    before_cursor = sr.cursor
                    sr.double_tap()
                    self.page.wait_for_timeout(350)
                    heard_since_action = self._after_action(sr, before_live, before_cursor, res)
                elif "type" in step:
                    sr.type_text(step["type"])
                    self._say(res, "입력", step["type"], sr.cursor)
                elif "hear" in step:
                    if not any(step["hear"] in h for h in heard_since_action):
                        raise AssertionError(f'"{step["hear"]}" 안내가 들리지 않음 (들린 말: {heard_since_action or "없음"})')
                elif "check" in step:
                    item = sr.find(sr.cursor)
                    now = item.speech() if item else ""
                    if step["check"] not in now:
                        raise AssertionError(f'"{step["check"]}" 상태가 읽히지 않음 (현재: {now})')
                    self._say(res, "확인", now, sr.cursor)
                elif "focus_on" in step:
                    item = sr.find(sr.cursor)
                    if item is None or not _matches(item, step["focus_on"]):
                        now = item.speech() if item else "문서 처음"
                        raise AssertionError(f'커서가 "{step["focus_on"]["name"]}"에 오지 않음 (현재: {now})')
            except AssertionError as e:
                res.passed = False
                res.failed_step = f"{label}: {e}"
                self._say(res, "실패", str(e))
                break

        if res.passed and res.over_budget:
            res.passed = False
            reason = " (포커스 유실로 처음부터 다시 탐색)" if any(i.kind == "포커스 유실" for i in res.issues) else ""
            res.failed_step = f"스와이프 {res.swipes}회로 예산 {res.budget}회 초과{reason}"
        return res

    def _after_action(self, sr: ScreenReader, before_live: str, before_cursor: int | None, res: Result) -> list[str]:
        heard: list[str] = []
        # 1) 포커스가 옮겨졌으면 스크린리더 커서도 따라가서 그 항목을 읽는다
        focused = sr.focused_node()
        if focused and focused != before_cursor and sr.find(focused):
            sr.cursor = focused
            heard.append(sr.find(focused).speech())
        # 2) 누른 항목이 사라지고 포커스도 갈 곳을 잃으면 문서 맨 처음부터 다시 듣게 된다
        elif sr.find(sr.cursor) is None and focused is None:
            sr.cursor = None
            heard.append("(포커스 유실: 문서 처음으로 이동)")
            res.issues.append(Issue("포커스 유실", "동작 후 누른 버튼이 사라져 처음부터 다시 탐색해야 함"))
        # 3) aria-live 안내
        after_live = sr.live_text()
        if after_live and after_live != before_live:
            new = after_live.replace(before_live, "").strip(" /")
            heard.append(f"알림: {new or after_live}")
        for h in heard:
            self._say(res, "두 번 탭 후", h, sr.cursor)
        return heard
