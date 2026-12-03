"""모바일 화면 (TC-MOBILE-xxx): 375px 폭에서도 카드가 한 줄로 쌓이고 지원이 가능해야 한다."""
import pytest
from playwright.sync_api import expect

from pages.job_board_page import JobBoardPage


@pytest.fixture
def mobile_page(browser, base_url):
    context = browser.new_context(viewport={"width": 375, "height": 812}, base_url=base_url, is_mobile=True)
    page = context.new_page()
    yield page
    context.close()


@pytest.mark.tc("TC-MOBILE-001")
def test_cards_stack_in_one_column(mobile_page):
    board = JobBoardPage(mobile_page).open()
    first, second = board.cards.nth(0).bounding_box(), board.cards.nth(1).bounding_box()
    assert second["y"] > first["y"] + first["height"] - 1, "카드가 세로로 쌓이지 않음"
    assert abs(first["x"] - second["x"]) < 1, "카드 시작 위치가 다름"



@pytest.mark.tc("TC-MOBILE-003")
def test_apply_dialog_fits_screen(mobile_page):
    board = JobBoardPage(mobile_page).open()
    dialog = board.open_apply("VOC 분석 담당자")
    box = dialog.root.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 375
    expect(dialog.submit_button).to_be_in_viewport()
