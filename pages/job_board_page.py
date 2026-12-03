"""Page Object: 화면 구조가 바뀌면 이 파일만 고치면 되도록 선택자를 모아 둔다."""
from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class JobBoardPage:
    def __init__(self, page: Page):
        self.page = page
        # 로그인
        self.login_email = page.get_by_label("이메일").first
        self.login_password = page.get_by_label("비밀번호")
        self.login_button = page.get_by_role("button", name="로그인")
        self.login_error = page.locator("#login-error")
        self.welcome = page.locator("#welcome")
        # 검색
        self.search_input = page.get_by_role("searchbox", name="검색어")
        self.category = page.get_by_label("직무")
        self.search_button = page.get_by_role("button", name="검색", exact=True)
        self.result_count = page.locator("#result-count")
        self.cards = page.locator(".job-card")

    def open(self) -> "JobBoardPage":
        self.page.goto("/")
        expect(self.result_count).to_have_text("검색 결과 8건")
        return self

    def login(self, email: str, password: str) -> None:
        self.login_email.fill(email)
        self.login_password.fill(password)
        self.login_button.click()

    def search(self, keyword: str = "", category: str = "ALL") -> None:
        self.search_input.fill(keyword)
        self.category.select_option(category)
        self.search_button.click()

    def card_titles(self) -> list[str]:
        return self.cards.locator(".job-title").all_inner_texts()

    def card(self, title: str) -> Locator:
        return self.cards.filter(has_text=title)

    def open_apply(self, title: str) -> "ApplyDialog":
        self.card(title).get_by_role("button", name=f"{title} 지원하기").click()
        dialog = ApplyDialog(self.page)
        expect(dialog.root).to_be_visible()
        return dialog


class ApplyDialog:
    def __init__(self, page: Page):
        self.page = page
        self.root = page.locator("#apply-dialog")
        self.name = self.root.get_by_label("이름")
        self.email = self.root.get_by_label("이메일")
        self.phone = self.root.get_by_label("휴대폰 번호")
        self.consent = self.root.get_by_label("개인정보 수집 및 이용에 동의합니다")
        self.submit_button = self.root.get_by_role("button", name="지원서 제출")
        self.errors = self.root.locator("#apply-errors li")
        self.close_button = self.root.locator("#apply-close")
        self.toast = page.locator("#toast")

    def fill(self, name: str = "", email: str = "", phone: str = "", consent: bool = True) -> None:
        self.name.fill(name)
        self.email.fill(email)
        self.phone.fill(phone)
        self.consent.set_checked(consent)

    def submit(self) -> None:
        self.submit_button.click()
