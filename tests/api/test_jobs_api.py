"""공고 API 계약 테스트 (TC-API-JOB-xxx)"""
import pytest
from jsonschema import validate

JOB_SCHEMA = {
    "type": "object",
    "required": ["id", "title", "company", "category", "location", "career"],
    "properties": {
        "id": {"type": "integer", "minimum": 1},
        "title": {"type": "string", "minLength": 1},
        "company": {"type": "string", "minLength": 1},
        "category": {"enum": ["QA", "CS", "PM"]},
        "location": {"type": "string"},
        "career": {"type": "string"},
    },
    "additionalProperties": False,
}

LIST_SCHEMA = {
    "type": "object",
    "required": ["count", "items"],
    "properties": {"count": {"type": "integer"}, "items": {"type": "array", "items": JOB_SCHEMA}},
}


@pytest.mark.tc("TC-API-JOB-001")
def test_list_jobs_matches_schema(api):
    res = api.get("/api/jobs")
    assert res.status_code == 200
    assert res.headers["Content-Type"].startswith("application/json")
    body = res.json()
    validate(body, LIST_SCHEMA)
    assert body["count"] == len(body["items"]) == 8


@pytest.mark.tc("TC-API-JOB-002")
@pytest.mark.parametrize("category, expected", [("QA", 4), ("CS", 3), ("PM", 1), ("ALL", 8)])
def test_filter_by_category(api, category, expected):
    body = api.get("/api/jobs", params={"category": category}).json()
    assert body["count"] == expected
    if category != "ALL":
        assert {j["category"] for j in body["items"]} == {category}


@pytest.mark.tc("TC-API-JOB-003")
def test_get_single_job(api):
    res = api.get("/api/jobs/3")
    assert res.status_code == 200
    validate(res.json(), JOB_SCHEMA)
    assert res.json()["id"] == 3


@pytest.mark.tc("TC-API-JOB-004")
@pytest.mark.parametrize("job_id", ["999", "0"])
def test_missing_job_returns_404(api, job_id):
    res = api.get(f"/api/jobs/{job_id}")
    assert res.status_code == 404
    assert res.json() == {"error": "not_found"}


@pytest.mark.tc("TC-API-JOB-005")
@pytest.mark.xfail(strict=True, reason="BUG-001: 검색어 앞뒤 공백 미처리")
def test_search_query_is_trimmed(api):
    body = api.get("/api/jobs", params={"q": "  누리랩스  "}).json()
    assert body["count"] == 2
