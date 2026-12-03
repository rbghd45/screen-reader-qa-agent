"""지원서/로그인 API 테스트 (TC-API-APP-xxx)"""
import pytest


def valid_payload(email):
    return {"job_id": 1, "name": "황규홍", "email": email, "phone": "010-1234-5678", "consent": True}


@pytest.mark.tc("TC-API-APP-001")
def test_create_application(api, unique_email):
    res = api.post("/api/applications", json=valid_payload(unique_email))
    assert res.status_code == 201
    body = res.json()
    assert body["id"].startswith("A-")
    assert body["email"] == unique_email
    assert "consent" not in body, "응답에 불필요한 필드를 돌려주지 않아야 한다"


@pytest.mark.tc("TC-API-APP-002")
@pytest.mark.parametrize(
    "field, value",
    [
        ("job_id", 999),
        ("job_id", "1"),
        ("name", "   "),
        ("email", "a@b"),
        ("phone", "010-12-34"),
        ("consent", False),
    ],
)
def test_invalid_field_returns_400_with_field_error(api, unique_email, field, value):
    payload = valid_payload(unique_email) | {field: value}
    res = api.post("/api/applications", json=payload)
    assert res.status_code == 400
    assert set(res.json()["fields"]) == {field}


@pytest.mark.tc("TC-API-APP-003")
def test_duplicate_application_returns_409(api, unique_email):
    assert api.post("/api/applications", json=valid_payload(unique_email)).status_code == 201
    res = api.post("/api/applications", json=valid_payload(unique_email))
    assert res.status_code == 409
    assert res.json() == {"error": "duplicate"}


@pytest.mark.tc("TC-API-APP-004")
def test_broken_json_returns_400(api):
    res = api.post("/api/applications", data="{not json")
    assert res.status_code == 400
    assert res.json() == {"error": "invalid_json"}


@pytest.mark.tc("TC-API-LOGIN-001")
@pytest.mark.parametrize(
    "password, status", [("Passw0rd!", 200), ("passw0rd!", 401), ("", 401)], ids=["ok", "case-sensitive", "empty"]
)
def test_login_api(api, demo_user, password, status):
    res = api.post("/api/login", json={"email": demo_user["email"], "password": password})
    assert res.status_code == status
    if status == 200:
        assert res.json()["name"] == demo_user["name"]
