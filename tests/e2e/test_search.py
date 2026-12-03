"""공고 검색 시나리오 (TC-SEARCH-xxx)"""
import pytest
from playwright.sync_api import expect

from pages.job_board_page import JobBoardPage


@pytest.mark.tc("TC-SEARCH-001")
@pytest.mark.parametrize(
    "keyword, category, expected",
    [
        ("QA", "ALL", 2),
        ("누리랩스", "ALL", 2),
        ("", "CS", 3),
        ("브릿지", "CS", 1),
    ],
    ids=["keyword", "company", "category-only", "keyword+category"],
)
def test_search_result_count(page, keyword, category, expected):
    board = JobBoardPage(page).open()
    board.search(keyword, category)
    expect(board.result_count).to_have_text(f"검색 결과 {expected}건")
    expect(board.cards).to_have_count(expected)


@pytest.mark.tc("TC-SEARCH-002")
def test_search_no_result_message(page):
    board = JobBoardPage(page).open()
    board.search("존재하지않는직무")
    expect(board.result_count).to_have_text("검색 결과가 없습니다.")
    expect(board.cards).to_have_count(0)



@pytest.mark.tc("TC-SEARCH-004")
@pytest.mark.xfail(strict=True, reason="BUG-001: 검색어 앞뒤 공백 미처리로 결과 0건")
def test_search_trims_whitespace(page):
    board = JobBoardPage(page).open()
    board.search("  누리랩스  ")
    expect(board.cards).to_have_count(2, timeout=2000)
