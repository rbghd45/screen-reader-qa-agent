"""JobBoard Lite: 테스트 대상 데모 서비스.

표준 라이브러리만으로 정적 화면과 JSON API를 함께 제공한다.
실제 서비스에서 자주 보던 유형의 결함 4건을 일부러 남겨 두었다 (docs/bug_reports 참고).

실행: python -m demo_app.server            (결함이 있는 버전, 포트 8000)
      python -m demo_app.server --fixed    (결함을 고친 버전)
"""
from __future__ import annotations

import json
import re
import threading
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

APP_DIR = Path(__file__).parent
STATIC_DIR = APP_DIR / "static"
JOBS = json.loads((APP_DIR / "data" / "jobs.json").read_text(encoding="utf-8"))

# 데모용 계정 (실제 개인정보 아님)
USERS = {"tester@example.com": {"password": "Passw0rd!", "name": "테스터"}}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^01[016789]-?\d{3,4}-?\d{4}$")


class Store:
    """메모리 저장소. 서버를 띄울 때마다 비어 있는 상태로 시작한다."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.applications: list[dict] = []

    def add_application(self, payload: dict) -> dict:
        with self.lock:
            app = {"id": f"A-{len(self.applications) + 1:04d}", **payload}
            self.applications.append(app)
            return app

    def has_applied(self, job_id: int, email: str) -> bool:
        return any(a["job_id"] == job_id and a["email"] == email for a in self.applications)


def search_jobs(query: str = "", category: str = "", fixed: bool = False) -> list[dict]:
    results = JOBS
    if category and category != "ALL":
        results = [j for j in results if j["category"] == category]
    if query:
        # BUG-001: 검색어 앞뒤 공백을 제거하지 않아 "  누리랩스 " 같은 입력이 0건으로 나온다.
        q = query.strip().lower() if fixed else query.lower()
        results = [j for j in results if q in f"{j['title']} {j['company']}".lower()]
    return results


def validate_application(payload: dict) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not isinstance(payload.get("job_id"), int) or not any(j["id"] == payload["job_id"] for j in JOBS):
        errors["job_id"] = "존재하지 않는 공고입니다."
    if not str(payload.get("name", "")).strip():
        errors["name"] = "이름을 입력해 주세요."
    if not EMAIL_RE.match(str(payload.get("email", ""))):
        errors["email"] = "이메일 형식이 올바르지 않습니다."
    if not PHONE_RE.match(str(payload.get("phone", ""))):
        errors["phone"] = "휴대폰 번호 형식이 올바르지 않습니다."
    if payload.get("consent") is not True:
        errors["consent"] = "개인정보 수집에 동의해 주세요."
    return errors


def make_handler(store: Store, fixed: bool = False):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

        def log_message(self, *args):  # 테스트 출력이 지저분해지지 않게 끈다
            pass

        def _json(self, status: int, body) -> None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _read_json(self):
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b""
            try:
                return json.loads(raw.decode("utf-8") or "{}")
            except json.JSONDecodeError:
                return None

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/config.js":
                # fixed=True면 BUG-001~004를 고친 버전으로 동작 (수정 전/후 비교용)
                body = f"window.APP_FIXED = {str(fixed).lower()};".encode()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/javascript")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return None
            if url.path == "/api/health":
                return self._json(HTTPStatus.OK, {"status": "ok"})
            if url.path == "/api/jobs":
                params = parse_qs(url.query)
                jobs = search_jobs(params.get("q", [""])[0], params.get("category", [""])[0], fixed)
                return self._json(HTTPStatus.OK, {"count": len(jobs), "items": jobs})
            match = re.fullmatch(r"/api/jobs/(\d+)", url.path)
            if match:
                job = next((j for j in JOBS if j["id"] == int(match.group(1))), None)
                if job is None:
                    return self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return self._json(HTTPStatus.OK, job)
            return super().do_GET()

        def do_POST(self):
            payload = self._read_json()
            if payload is None:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "invalid_json"})
            if self.path == "/api/login":
                user = USERS.get(str(payload.get("email", "")).strip())
                if not user or user["password"] != payload.get("password"):
                    return self._json(HTTPStatus.UNAUTHORIZED, {"error": "invalid_credentials"})
                return self._json(HTTPStatus.OK, {"name": user["name"], "token": "demo-token"})
            if self.path == "/api/applications":
                errors = validate_application(payload)
                if errors:
                    return self._json(HTTPStatus.BAD_REQUEST, {"error": "validation", "fields": errors})
                if store.has_applied(payload["job_id"], payload["email"]):
                    return self._json(HTTPStatus.CONFLICT, {"error": "duplicate"})
                app = store.add_application(
                    {k: payload[k] for k in ("job_id", "name", "email", "phone")}
                )
                return self._json(HTTPStatus.CREATED, app)
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

    return Handler


def create_server(port: int = 0, fixed: bool = False) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(Store(), fixed))


if __name__ == "__main__":
    import sys

    fixed = "--fixed" in sys.argv
    server = create_server(8000, fixed)
    print(f"JobBoard Lite ({'fixed' if fixed else 'with known bugs'}): http://127.0.0.1:8000")
    server.serve_forever()
