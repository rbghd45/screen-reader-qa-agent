"""공통 픽스처: 테스트 세션마다 데모 서버를 빈 상태로 띄우고 주소를 넘긴다."""
from __future__ import annotations

import threading

import pytest
import requests

from demo_app.server import create_server

DEMO_USER = {"email": "tester@example.com", "password": "Passw0rd!", "name": "테스터"}


@pytest.fixture(scope="session")
def app_url():
    server = create_server(port=0)  # 빈 포트 자동 할당
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_address[1]}"
    requests.get(f"{url}/api/health", timeout=5).raise_for_status()
    yield url
    server.shutdown()


@pytest.fixture(scope="session")
def base_url(app_url):
    """pytest-playwright가 page.goto("/")에 쓰는 기준 주소."""
    return app_url


@pytest.fixture
def api(app_url):
    session = requests.Session()
    session.headers["Content-Type"] = "application/json"

    class Client:
        def get(self, path, **kw):
            return session.get(app_url + path, timeout=5, **kw)

        def post(self, path, **kw):
            return session.post(app_url + path, timeout=5, **kw)

    return Client()


@pytest.fixture
def demo_user():
    return dict(DEMO_USER)


_counter = {"n": 0}


@pytest.fixture
def unique_email():
    """중복 지원 검사에 걸리지 않도록 테스트마다 다른 이메일을 만든다."""
    _counter["n"] += 1
    return f"applicant{_counter['n']}@example.com"
