"""로그인 시나리오 (TC-LOGIN-xxx)"""
import pytest
from playwright.sync_api import expect

from pages.job_board_page import JobBoardPage


@pytest.mark.tc("TC-LOGIN-001")
def test_login_success_shows_welcome(page, demo_user):
    board = JobBoardPage(page).open()
    board.login(demo_user["email"], demo_user["password"])
    expect(board.welcome).to_have_text(f"{demo_user['name']}님, 환영합니다")
    expect(board.login_button).to_be_hidden()


@pytest.mark.tc("TC-LOGIN-002")
@pytest.mark.parametrize(
    "email, password, message",
    [
        ("tester@example.com", "wrong-pass", "이메일 또는 비밀번호가 올바르지 않습니다."),
        ("nobody@example.com", "Passw0rd!", "이메일 또는 비밀번호가 올바르지 않습니다."),
        ("", "Passw0rd!", "이메일과 비밀번호를 모두 입력해 주세요."),
        ("tester@example.com", "", "이메일과 비밀번호를 모두 입력해 주세요."),
    ],
    ids=["wrong-password", "unknown-user", "empty-email", "empty-password"],
)
def test_login_failure_messages(page, email, password, message):
    board = JobBoardPage(page).open()
    board.login(email, password)
    expect(board.login_error).to_have_text(message)
    expect(board.welcome).to_be_hidden()


@pytest.mark.tc("TC-LOGIN-003")
def test_login_email_with_spaces_is_trimmed(page, demo_user):
    """사용자가 복사/붙여넣기로 공백이 섞인 이메일을 넣어도 로그인되어야 한다."""
    board = JobBoardPage(page).open()
    board.login(f"  {demo_user['email']} ", demo_user["password"])
    expect(board.welcome).to_be_visible()
