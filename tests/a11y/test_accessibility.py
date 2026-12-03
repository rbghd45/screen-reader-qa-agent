"""접근성 테스트 (TC-A11Y-xxx)

시각장애인용 기기 QA를 하며 확인하던 기준(스크린리더가 읽는 이름, 포커스 이동, 상태 안내)을
웹 자동화로 옮긴 것. axe-core 자동 점검과 사람이 정한 체크를 같이 돌린다.
"""
import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect

from pages.job_board_page import JobBoardPage

axe = Axe()
BLOCKING = {"critical", "serious"}


def blocking_violations(page):
    results = axe.run(page)
    return [
        f"{v['id']} ({v['impact']}): {v['help']}"
        for v in results.response["violations"]
        if v["impact"] in BLOCKING
    ]


@pytest.mark.tc("TC-A11Y-001")
def test_main_page_has_no_blocking_violations(page):
    JobBoardPage(page).open()
    assert blocking_violations(page) == []


@pytest.mark.tc("TC-A11Y-002")
@pytest.mark.xfail(strict=True, reason="BUG-002: 다이얼로그 닫기 버튼에 접근 가능한 이름 없음")
def test_apply_dialog_has_no_blocking_violations(page):
    JobBoardPage(page).open().open_apply("웹/앱 QA 엔지니어")
    assert blocking_violations(page) == []



@pytest.mark.tc("TC-A11Y-004")
def test_result_count_is_announced(page):
    """검색 결과 건수는 aria-live 영역에 바뀌어야 스크린리더가 읽어 준다."""
    board = JobBoardPage(page).open()
    expect(board.result_count).to_have_attribute("aria-live", "polite")
    board.search("QA")
    expect(board.result_count).to_have_text("검색 결과 2건")


@pytest.mark.tc("TC-A11Y-005")
def test_apply_buttons_say_which_job(page):
    """같은 '지원하기' 버튼이 여러 개라도 어떤 공고인지 구분되어 읽혀야 한다."""
    board = JobBoardPage(page).open()
    names = [b.get_attribute("aria-label") for b in page.locator(".apply-btn").all()]
    assert len(names) == len(set(names)) == 8
    assert all(n.endswith("지원하기") for n in names)


@pytest.mark.tc("TC-A11Y-006")
def test_validation_errors_are_alerts(page):
    dialog = JobBoardPage(page).open().open_apply("웹/앱 QA 엔지니어")
    dialog.fill(consent=False)
    dialog.submit()
    expect(page.locator("#apply-errors")).to_have_attribute("role", "alert")
    expect(dialog.errors.first).to_be_visible()
