"""테스트 코드의 @pytest.mark.tc("TC-...") 표시를 모아 추적표(docs/test_cases.md)를 만든다.

매뉴얼 TC ID와 자동화 테스트가 1:1로 이어져 있는지, 빠진 케이스는 없는지 한눈에 보기 위한 도구.
python -m tools.tc_matrix
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import pytest

OUT = Path("docs/test_cases.md")
AREA = {
    "LOGIN": "로그인 (E2E)",
    "SEARCH": "검색 (E2E)",
    "APPLY": "지원서 (E2E)",
    "MOBILE": "모바일 (E2E)",
    "API": "API",
    "A11Y": "접근성",
    "VOC": "VOC 리포트 도구",
    "SR": "스크린리더 과제",
}


class Collector:
    def __init__(self):
        self.rows = defaultdict(list)

    def pytest_collection_modifyitems(self, items):
        for item in items:
            marker = item.get_closest_marker("tc")
            if not marker:
                continue
            xfail = item.get_closest_marker("xfail")
            status = f"알려진 결함 ({xfail.kwargs['reason'].split(':')[0]})" if xfail else "자동화"
            doc = (item.function.__doc__ or "").strip().splitlines()
            self.rows[marker.args[0]].append((item.nodeid.split("[")[0], status, doc[0] if doc else ""))


def main() -> None:
    collector = Collector()
    pytest.main(["--collect-only", "-q", "-p", "no:cacheprovider"], plugins=[collector])
    lines = [
        "# 테스트 케이스 추적표",
        "",
        "`python -m tools.tc_matrix`로 테스트 코드에서 자동 생성한 표입니다.",
        "",
        "| TC ID | 영역 | 자동화 테스트 | 상태 | 비고 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for tc_id in sorted(collector.rows):
        area = AREA.get(tc_id.split("-")[1], "")
        seen = set()
        for nodeid, status, note in collector.rows[tc_id]:
            if nodeid in seen:
                continue
            seen.add(nodeid)
            lines.append(f"| {tc_id} | {area} | `{nodeid}` | {status} | {note} |")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"saved: {OUT} ({len(collector.rows)} TC)")


if __name__ == "__main__":
    main()
