"""README에 쓰는 이미지와 GIF를 다시 만든다 (CI의 media 워크플로에서도 실행).

python -m tools.make_media
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from pages.job_board_page import JobBoardPage
from sr_agent.run import record_gif, serve

IMAGES = Path("docs/images")


def screenshots() -> None:
    server, url = serve(fixed=False)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1100, "height": 820}, base_url=url)
        board = JobBoardPage(page).open()
        page.screenshot(path=str(IMAGES / "app.png"))
        dialog = board.open_apply("AI 서비스 QA")
        dialog.fill("", "not-an-email", "010-12", consent=False)
        dialog.submit()
        dialog.errors.first.wait_for()
        page.screenshot(path=str(IMAGES / "apply_validation.png"))
        browser.close()
    server.shutdown()


def main() -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)
    screenshots()
    for task_id, fixed in (("SR-03", False), ("SR-02", False), ("SR-02", True)):
        gif = record_gif(task_id, fixed)
        shutil.copy(gif, IMAGES / gif.name)
    subprocess.run([sys.executable, "-m", "tools.voc_report.voc_report", "--out", "reports/voc"], check=True)


if __name__ == "__main__":
    main()
