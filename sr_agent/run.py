"""스크린리더 과제 테스트 실행 + 수정 전/후 비교 리포트 + 데모 영상

python -m sr_agent.run                 # 수정 전/후 비교 리포트 -> reports/screen_reader/
python -m sr_agent.run --gif SR-02     # 해당 과제를 수정 전 버전으로 녹화해 GIF 생성
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import threading
from pathlib import Path

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

from demo_app.server import create_server
from sr_agent.runner import Result, TaskRunner, load_tasks

TASKS = Path(__file__).parent / "tasks.yaml"
OUT = Path("reports/screen_reader")

OVERLAY_JS = """
(() => {
  if (document.getElementById('__sr_overlay')) return;
  const wrap = document.createElement('div');
  wrap.id = '__sr_overlay';
  wrap.setAttribute('aria-hidden', 'true');
  wrap.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:99999';
  wrap.innerHTML = `<div id="__sr_box" style="position:absolute;border:4px solid #16a34a;border-radius:6px;transition:all .12s"></div>
    <div id="__sr_cap" style="position:absolute;left:12px;right:12px;bottom:12px;background:rgba(17,24,39,.92);color:#fff;
      font:600 20px/1.4 sans-serif;padding:12px 16px;border-radius:10px"></div>
    <div id="__sr_cnt" style="position:absolute;right:12px;top:12px;background:#16a34a;color:#fff;font:700 18px sans-serif;
      padding:6px 12px;border-radius:8px"></div>`;
  document.body.appendChild(wrap);
})();
"""


def serve(fixed: bool):
    server = create_server(0, fixed)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def run_all(fixed: bool) -> tuple[list[Result], int]:
    server, url = serve(fixed)
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for task in load_tasks(TASKS):
            page = browser.new_page()
            results.append(TaskRunner(page, url).run(task))
            page.close()
        page = browser.new_page()
        page.goto(url)
        page.wait_for_selector(".job-card")
        axe = Axe().run(page).response["violations"]
        axe_blocking = sum(1 for v in axe if v["impact"] in ("critical", "serious"))
        browser.close()
    server.shutdown()
    return results, axe_blocking


def write_report(before: list[Result], after: list[Result], axe_before: int, axe_after: int) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    mark = lambda r: "통과" if r.passed else "실패"  # noqa: E731
    lines = [
        "# 스크린리더 과제 테스트 리포트",
        "",
        "화면을 보지 않고 스크린리더 낭독만 들으며 과제를 수행한 결과입니다.",
        "",
        f"- 메인 화면 axe-core 자동 점검(critical/serious): 수정 전 **{axe_before}건**, 수정 후 **{axe_after}건**",
        f"- 스크린리더 과제 성공: 수정 전 **{sum(r.passed for r in before)}/{len(before)}**, "
        f"수정 후 **{sum(r.passed for r in after)}/{len(after)}**",
        "",
        "| 과제 | 수정 전 | 스와이프 | 수정 후 | 스와이프 | 수정 전 실패 원인 |",
        "| --- | --- | ---: | --- | ---: | --- |",
    ]
    for b, a in zip(before, after):
        lines.append(
            f"| {b.task_id} {b.title} | {mark(b)} | {b.swipes}/{b.budget} | {mark(a)} | {a.swipes}/{a.budget} "
            f"| {b.failed_step or '-'} |"
        )
    issues = {(i.kind, i.detail) for r in before for i in r.issues}
    lines += ["", "## 수정 전 버전에서 발견한 이슈", ""]
    lines += [f"- **{k}**: {d}" for k, d in sorted(issues)]
    lines += ["", "## 낭독 로그 (수정 전)", ""]
    for r in before:
        lines += [f"<details><summary>{r.task_id} {r.title}: {mark(r)}, 스와이프 {r.swipes}회</summary>", "",
                  "| # | 동작 | 들린 말 |", "| ---: | --- | --- |"]
        lines += [f"| {n} | {a} | {s} |" for n, (a, s) in enumerate(r.log, 1)]
        lines += ["", "</details>", ""]
    report = OUT / "report.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    data = {
        "axe_blocking": {"before": axe_before, "after": axe_after},
        "tasks": [
            {"id": b.task_id, "title": b.title, "before": {"passed": b.passed, "swipes": b.swipes},
             "after": {"passed": a.passed, "swipes": a.swipes}, "budget": b.budget}
            for b, a in zip(before, after)
        ],
    }
    (OUT / "summary.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def record_gif(task_id: str, fixed: bool = False) -> Path:
    task = next(t for t in load_tasks(TASKS) if t["id"] == task_id)
    server, url = serve(fixed)
    video_dir = OUT / "_video"
    shutil.rmtree(video_dir, ignore_errors=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 960, "height": 720}, record_video_dir=str(video_dir),
                                  record_video_size={"width": 960, "height": 720})
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        state = {"swipes": 0}

        def observer(action, speech, node_id):
            page.evaluate(OVERLAY_JS)
            if action == "쓸기":
                state["swipes"] += 1
            box = None
            if node_id:
                try:
                    # 실제 스크린리더처럼 읽는 위치로 화면을 따라 스크롤
                    obj = cdp.send("DOM.resolveNode", {"backendNodeId": node_id})["object"]["objectId"]
                    cdp.send("Runtime.callFunctionOn", {"objectId": obj, "functionDeclaration":
                             "function(){ const e = this.nodeType === 3 ? this.parentElement : this;"
                             " e.scrollIntoView({block: 'center'}); }"})
                    page.wait_for_timeout(60)
                    q = cdp.send("DOM.getBoxModel", {"backendNodeId": node_id})["model"]["border"]
                    box = {"x": q[0], "y": q[1], "w": q[2] - q[0], "h": q[5] - q[1]}
                except Exception:
                    box = None
            page.evaluate(
                """([text, cnt, box]) => {
                  document.getElementById('__sr_cap').textContent = text;
                  document.getElementById('__sr_cnt').textContent = '스와이프 ' + cnt;
                  const b = document.getElementById('__sr_box');
                  if (box) Object.assign(b.style, {left: box.x-4+'px', top: box.y-4+'px', width: box.w+8+'px',
                                                    height: box.h+8+'px', display: 'block'});
                  else b.style.display = 'none';
                }""",
                [f"🔊 {speech}" if action != "실패" else f"❌ {speech}", state["swipes"], box],
            )
            page.wait_for_timeout(450 if action != "쓸기" else 160)

        TaskRunner(page, url, observer).run(task)
        page.wait_for_timeout(1500)
        ctx.close()
        browser.close()
    server.shutdown()
    webm = next(video_dir.glob("*.webm"))
    gif = OUT / f"{task_id}_{'after' if fixed else 'before'}.gif"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-vf",
         "fps=8,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer",
         str(gif)],
        check=True,
    )
    shutil.rmtree(video_dir, ignore_errors=True)
    return gif


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gif", help="녹화할 과제 ID (예: SR-02)")
    parser.add_argument("--fixed", action="store_true", help="수정 후 버전으로 녹화")
    args = parser.parse_args()
    if args.gif:
        print(f"saved: {record_gif(args.gif, args.fixed)}")
        return
    before, axe_before = run_all(fixed=False)
    after, axe_after = run_all(fixed=True)
    print(f"saved: {write_report(before, after, axe_before, axe_after)}")


if __name__ == "__main__":
    main()
