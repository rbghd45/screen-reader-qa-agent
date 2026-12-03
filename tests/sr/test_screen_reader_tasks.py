"""스크린리더 사용자 과제 테스트

axe 같은 규칙 검사는 "속성이 붙어 있는가"만 본다. 여기서는 접근성 트리를 스와이프로
한 칸씩 읽어 가며 실제 과제(검색, 지원, 관심 저장, 팝업 닫기)를 끝낼 수 있는지 본다.

- 수정 전 버전: 알려진 버그에 막히는 과제는 xfail(strict)로 묶어 버그 리포트와 연결
- 수정 버전(--fixed): 모든 과제가 스와이프 예산 안에서 끝나야 통과
"""
from __future__ import annotations

import threading

import pytest

from demo_app.server import create_server
from sr_agent.run import TASKS
from sr_agent.runner import TaskRunner, load_tasks

TASK_LIST = {t["id"]: t for t in load_tasks(TASKS)}
KNOWN_BUGS = {
    "SR-02": "BUG-003: 지원 직후 화면을 다시 그리며 포커스가 사라져 처음부터 다시 탐색",
    "SR-03": "BUG-004: 관심 공고 별표가 버튼이 아니라 '흰 별'로만 읽힘",
    "SR-04": "BUG-002: 팝업 닫기 버튼이 이름 없이 '버튼'으로만 읽힘",
}


@pytest.fixture(scope="module")
def fixed_url():
    server = create_server(port=0, fixed=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


def _run(page, url, task_id):
    result = TaskRunner(page, url).run(TASK_LIST[task_id])
    detail = result.failed_step or "; ".join(i.detail for i in result.issues)
    return result, f"{task_id} 스와이프 {result.swipes}/{result.budget} {detail}"


def _tc(task_id):
    return pytest.mark.tc("TC-" + task_id)


@pytest.mark.parametrize(
    "task_id",
    [
        pytest.param(t, marks=[_tc(t)] + ([pytest.mark.xfail(strict=True, reason=KNOWN_BUGS[t])] if t in KNOWN_BUGS else []))
        for t in TASK_LIST
    ],
)
def test_task_on_current_version(page, app_url, task_id):
    """현재 버전에서 스크린리더 과제 수행 (막히는 과제는 버그 리포트와 연결)"""
    result, msg = _run(page, app_url, task_id)
    assert result.passed and not result.over_budget, msg


@pytest.mark.parametrize("task_id", [pytest.param(t, marks=_tc(t)) for t in TASK_LIST])
def test_task_on_fixed_version(page, fixed_url, task_id):
    """수정 버전에서 같은 과제가 예산 안에 끝나는지 확인"""
    result, msg = _run(page, fixed_url, task_id)
    assert result.passed and not result.over_budget, msg
    assert not any(i.kind == "포커스 유실" for i in result.issues), msg
