"""데모용 가상 VOC 데이터를 만든다 (실제 고객 데이터 아님).

python -m tools.voc_report.generate_sample
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).parent / "sample_voc.csv"

TEMPLATES = {
    "checkout": [
        "Payment failed at checkout with my card",
        "Order button not working on cart page",
        "결제 단계에서 오류가 나요",
        "Checkout page keeps loading after I click pay",
    ],
    "page_error": [
        "Product page shows a blank screen",
        "Got 500 error on the support page",
        "Images are broken on the compare page",
        "상품 상세 페이지가 깨짐",
    ],
    "account": [
        "Cannot log in after password reset",
        "Account page asks me to sign in again and again",
        "로그인이 계속 풀려요",
    ],
    "delivery": [
        "Where is my delivery? Tracking not updated",
        "Shipping date changed without notice",
        "배송 조회가 안 돼요",
    ],
    "promotion": [
        "Coupon code is not applied to the price",
        "Discount shown on banner differs from cart",
        "쿠폰 할인이 적용 안돼",
    ],
    "other": [
        "Love the new design",
        "Please add more colors",
        "How do I contact the store?",
    ],
}
COUNTRIES = ["US", "UK", "CA", "MX", "IN", "AU", "KR"]
CHANNELS = ["web", "app"]


def main(weeks: int = 6, seed: int = 42) -> Path:
    rng = random.Random(seed)
    start = date(2026, 10, 19)  # 월요일
    rows = []
    for w in range(weeks):
        # 마지막 주에 결제 이슈가 몰리는 상황을 재현 (신제품 출시 이벤트 주간 가정)
        weights = {"checkout": 6, "page_error": 4, "account": 3, "delivery": 4, "promotion": 3, "other": 3}
        if w == weeks - 1:
            weights["checkout"] = 18
            weights["promotion"] = 7
        for _ in range(rng.randint(40, 55)):
            cat = rng.choices(list(weights), weights=list(weights.values()))[0]
            rows.append(
                {
                    "date": (start + timedelta(days=7 * w + rng.randint(0, 6))).isoformat(),
                    "country": rng.choice(COUNTRIES),
                    "channel": rng.choice(CHANNELS),
                    "text": rng.choice(TEMPLATES[cat]),
                }
            )
    rows.sort(key=lambda r: r["date"])
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "country", "channel", "text"])
        writer.writeheader()
        writer.writerows(rows)
    return OUT


if __name__ == "__main__":
    print(f"saved: {main()}")
