"""지원서 제출 시나리오 (TC-APPLY-xxx)"""
import re

import pytest
from playwright.sync_api import expect

from pages.job_board_page import JobBoardPage

JOB = "웹/앱 QA 엔지니어"


@pytest.mark.tc("TC-APPLY-001")
def test_apply_happy_path(page, unique_email):
    board = JobBoardPage(page).open()
    dialog = board.open_apply(JOB)
    dialog.fill("황규홍", unique_email, "010-1234-5678", consent=True)
    dialog.submit()
    expect(dialog.root).to_be_hidden()
    expect(dialog.toast).to_have_text(re.compile(r"지원이 완료되었습니다 \(지원번호 A-\d{4}\)"))


@pytest.mark.tc("TC-APPLY-002")
@pytest.mark.parametrize(
    "name, email, phone, consent, message",
    [
        ("", "a@example.com", "010-1234-5678", True, "이름을 입력해 주세요."),
        ("홍길동", "not-an-email", "010-1234-5678", True, "이메일 형식이 올바르지 않습니다."),
        ("홍길동", "a@example.com", "02-123-4567", True, "휴대폰 번호 형식이 올바르지 않습니다."),
        ("홍길동", "a@example.com", "010-1234-5678", False, "개인정보 수집에 동의해 주세요."),
    ],
    ids=["no-name", "bad-email", "landline-phone", "no-consent"],
)
def test_apply_validation(page, name, email, phone, consent, message):
    board = JobBoardPage(page).open()
    dialog = board.open_apply(JOB)
    dialog.fill(name, email, phone, consent)
    dialog.submit()
    expect(dialog.errors).to_have_text([message])
    expect(dialog.root).to_be_visible()


@pytest.mark.tc("TC-APPLY-003")
def test_apply_duplicate_is_blocked(page, unique_email):
    """화면에서는 지원 완료로 막고, 새로고침 뒤 같은 이메일로 다시 내도 서버가 막는다."""
    board = JobBoardPage(page).open()
    dialog = board.open_apply(JOB)
    dialog.fill("황규홍", unique_email, "01012345678")
    dialog.submit()
    expect(dialog.root).to_be_hidden()
    expect(board.card(JOB).get_by_role("button", name=f"{JOB} 지원 완료")).to_be_disabled()

    board.open()  # 새로고침하면 화면 상태는 초기화되지만 서버 기록은 남아 있어야 함
    dialog = board.open_apply(JOB)
    dialog.fill("황규홍", unique_email, "01012345678")
    dialog.submit()
    expect(dialog.errors).to_have_text(["이미 지원한 공고입니다."])


@pytest.mark.tc("TC-APPLY-004")
def test_apply_with_keyboard_only(page, unique_email):
    """마우스 없이 Tab/Enter/Space만으로 지원을 끝낼 수 있어야 한다 (키보드 접근성)."""
    board = JobBoardPage(page).open()
    board.card(JOB).get_by_role("button").focus()
    page.keyboard.press("Enter")
    dialog_name = page.locator("#apply-name")
    expect(dialog_name).to_be_focused()  # 다이얼로그가 열리면 첫 입력칸으로 포커스 이동
    page.keyboard.type("황규홍")
    page.keyboard.press("Tab")
    page.keyboard.type(unique_email)
    page.keyboard.press("Tab")
    page.keyboard.type("010-2222-3333")
    page.keyboard.press("Tab")
    page.keyboard.press("Space")  # 동의 체크
    page.keyboard.press("Tab")
    expect(page.get_by_role("button", name="지원서 제출")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#toast")).to_contain_text("지원이 완료되었습니다")
