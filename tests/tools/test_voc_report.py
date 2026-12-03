"""VOC 리포트 도구 단위 테스트 (TC-VOC-xxx)"""
import pandas as pd
import pytest

from tools.voc_report.voc_report import Rules, build, classify, is_defect_suspect, render

rules = Rules.load()


@pytest.mark.tc("TC-VOC-001")
@pytest.mark.parametrize(
    "text, expected",
    [
        ("Payment failed at checkout", "checkout"),
        ("결제 단계에서 오류가 나요", "checkout"),  # 결제가 오류보다 우선
        ("Got 500 error on the support page", "page_error"),
        ("Cannot log in after password reset", "account"),
        ("배송 조회가 안 돼요", "delivery"),
        ("Coupon code is not applied", "promotion"),
        ("Love the new design", "other"),
    ],
)
def test_classify(text, expected):
    assert classify(text, rules) == expected


@pytest.mark.tc("TC-VOC-002")
@pytest.mark.parametrize(
    "text, expected",
    [("Order button not working", True), ("상품 상세 페이지가 깨짐", True), ("Please add more colors", False)],
)
def test_defect_suspect(text, expected):
    assert is_defect_suspect(text, rules) is expected


@pytest.mark.tc("TC-VOC-003")
def test_report_shows_week_over_week_change(tmp_path):
    df = pd.DataFrame(
        {
            "date": ["2026-11-02", "2026-11-03", "2026-11-09", "2026-11-10", "2026-11-11"],
            "country": ["US", "UK", "US", "US", "KR"],
            "channel": ["web"] * 5,
            "text": ["Payment failed", "Love it", "Payment failed", "Payment failed", "Payment failed"],
        }
    )
    report = render(build(df, rules), rules, tmp_path).read_text(encoding="utf-8")
    assert "| 주문/결제 | 3 | 1 | +2 (+200%) |" in report
    assert "가장 크게 늘어난 카테고리: 주문/결제 (+2건)" in report
    assert (tmp_path / "voc_trend.png").stat().st_size > 0
