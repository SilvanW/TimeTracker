"""Tests for the LLM-powered weekly summary endpoint.

The LLM is never actually called: endpoint tests stub ``summary.call_llm``,
and the ``call_llm`` unit tests fake ``httpx.Client`` instead of hitting a
network.
"""

from datetime import datetime

import httpx
import pytest
from fastapi import HTTPException

from app.routers import summary as summary_module

# A Monday inside a plain middle-of-year ISO week (no year-boundary edge
# cases). The endpoint matches the backend's (calendar year, ISO week)
# grouping, so both values are derived from the same date.
ENTRY_DATE = datetime(2025, 6, 2)
YEAR = ENTRY_DATE.year
WEEK = ENTRY_DATE.isocalendar().week

NEXT_WEEK_DATE = datetime(2025, 6, 9)


def make_project(client, name="Acme", project_nr=1):
    response = client.post("/projects/", json={"name": name, "project_nr": project_nr})
    assert response.status_code == 200
    return response.json()


def make_time(client, project_id, start, end, description=None):
    response = client.post(
        "/time/",
        json={
            "project_id": project_id,
            "start": start,
            "end": end,
            "description": description,
        },
    )
    assert response.status_code == 200
    return response.json()


def stub_call_llm(monkeypatch, captured):
    def fake_call_llm(prompt):
        captured.append(prompt)
        return "Worked on the login bug, code review"

    monkeypatch.setattr(summary_module, "call_llm", fake_call_llm)


class TestSummarizeWeek:
    def test_no_descriptions(self, client):
        project = make_project(client)
        make_time(client, project["id"], "2025-06-02T09:00:00", "2025-06-02T12:00:00")
        # A whitespace-only description counts as no description.
        make_time(
            client,
            project["id"],
            "2025-06-02T13:00:00",
            "2025-06-02T17:00:00",
            description="   ",
        )

        response = client.post(
            "/summary/week", json={"year": YEAR, "calendar_week": WEEK}
        )

        assert response.status_code == 404
        assert "No time descriptions" in response.json()["detail"]

    def test_returns_llm_summary_with_filled_prompt(self, client, monkeypatch):
        project = make_project(client, name="TimeTracker", project_nr=7)
        make_time(
            client,
            project["id"],
            "2025-06-02T09:00:00",
            "2025-06-02T17:00:00",
            description="Fixed the login bug",
        )
        make_time(
            client,
            project["id"],
            "2025-06-03T08:00:00",
            "2025-06-03T12:00:00",
            description="Code review",
        )

        captured = []
        stub_call_llm(monkeypatch, captured)

        response = client.post(
            "/summary/week", json={"year": YEAR, "calendar_week": WEEK}
        )

        assert response.status_code == 200
        body = response.json()
        assert body["year"] == YEAR
        assert body["calendar_week"] == WEEK
        assert body["summary"] == "Worked on the login bug, code review"

        # The prompt is the template with the {comments} placeholder
        # replaced by chronologically ordered, one-line-per-entry comments.
        assert len(captured) == 1
        prompt = captured[0]
        assert "{comments}" not in prompt
        assert (
            "[TimeTracker] 2025-06-02 09:00-17:00 (8.0 h) :: Fixed the login bug"
            in prompt
        )
        assert "[TimeTracker] 2025-06-03 08:00-12:00 (4.0 h) :: Code review" in prompt
        assert prompt.index("Fixed the login bug") < prompt.index("Code review")

    def test_ignores_entries_without_descriptions(self, client, monkeypatch):
        project = make_project(client)
        make_time(client, project["id"], "2025-06-02T09:00:00", "2025-06-02T12:00:00")
        make_time(
            client,
            project["id"],
            "2025-06-02T13:00:00",
            "2025-06-02T17:00:00",
            description="With a description",
        )

        captured = []
        stub_call_llm(monkeypatch, captured)

        response = client.post(
            "/summary/week", json={"year": YEAR, "calendar_week": WEEK}
        )

        assert response.status_code == 200
        assert "With a description" in captured[0]
        # The entry without a description contributed no comment line at
        # all (the project name only appears in that one line).
        assert captured[0].count("[Acme]") == 1

    def test_only_includes_entries_of_requested_week(self, client, monkeypatch):
        project = make_project(client)
        make_time(
            client,
            project["id"],
            "2025-06-02T09:00:00",
            "2025-06-02T12:00:00",
            description="In week",
        )
        make_time(
            client,
            project["id"],
            "2025-06-09T09:00:00",
            "2025-06-09T12:00:00",
            description="Next week",
        )

        captured = []
        stub_call_llm(monkeypatch, captured)

        response = client.post(
            "/summary/week", json={"year": YEAR, "calendar_week": WEEK}
        )

        assert response.status_code == 200
        assert "In week" in captured[0]
        assert "Next week" not in captured[0]

    def test_project_ids_filter(self, client, monkeypatch):
        p1 = make_project(client, name="Alpha")
        p2 = make_project(client, name="Beta", project_nr=2)
        make_time(
            client,
            p1["id"],
            "2025-06-02T09:00:00",
            "2025-06-02T12:00:00",
            description="Alpha work",
        )
        make_time(
            client,
            p2["id"],
            "2025-06-02T13:00:00",
            "2025-06-02T17:00:00",
            description="Beta work",
        )

        captured = []
        stub_call_llm(monkeypatch, captured)

        response = client.post(
            "/summary/week",
            json={"year": YEAR, "calendar_week": WEEK, "project_ids": [p1["id"]]},
        )

        assert response.status_code == 200
        assert "Alpha work" in captured[0]
        assert "Beta work" not in captured[0]

    def test_week_not_in_calendar_year(self, client):
        # 2025 has no day in ISO week 53.
        response = client.post(
            "/summary/week", json={"year": 2025, "calendar_week": 53}
        )

        assert response.status_code == 404
        assert "does not contain week" in response.json()["detail"]

    def test_validates_year(self, client):
        response = client.post("/summary/week", json={"year": 0, "calendar_week": 1})
        assert response.status_code == 422

    def test_llm_not_configured(self, client, monkeypatch):
        monkeypatch.delenv("LLM_MODEL", raising=False)
        project = make_project(client)
        make_time(
            client,
            project["id"],
            "2025-06-02T09:00:00",
            "2025-06-02T12:00:00",
            description="Some work",
        )

        response = client.post(
            "/summary/week", json={"year": YEAR, "calendar_week": WEEK}
        )

        assert response.status_code == 503
        assert "LLM_MODEL" in response.json()["detail"]


class TestNormalizeSummary:
    def test_collapses_line_breaks_and_whitespace(self):
        assert (
            summary_module.normalize_summary("alpha\n\nbeta   gamma")
            == "alpha beta gamma"
        )

    def test_drops_trailing_period(self):
        assert summary_module.normalize_summary("alpha, beta.") == "alpha, beta"

    def test_keeps_clean_input_unchanged(self):
        assert summary_module.normalize_summary("alpha, beta") == "alpha, beta"

    def test_keeps_inner_periods(self):
        assert (
            summary_module.normalize_summary("e.g. setup, review")
            == "e.g. setup, review"
        )


class TestCallLlm:
    @staticmethod
    def _fake_client_class(post_behavior):
        class FakeClient:
            requests = []

            def __init__(self, timeout=None):
                self.timeout = timeout

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def post(self, url, json=None, headers=None):
                FakeClient.requests.append(
                    {"url": url, "json": json, "headers": headers}
                )
                return post_behavior()

        return FakeClient

    def test_sends_openai_chat_request(self, monkeypatch):
        monkeypatch.setenv("LLM_API_URL", "http://localhost:1234/v1")
        monkeypatch.setenv("LLM_MODEL", "test-model")
        monkeypatch.delenv("LLM_API_KEY", raising=False)

        def response():
            return type(
                "Response",
                (),
                {
                    "status_code": 200,
                    "text": "",
                    "json": lambda self: {
                        "choices": [{"message": {"content": "  done  "}}]
                    },
                },
            )()

        fake = self._fake_client_class(response)
        monkeypatch.setattr(httpx, "Client", fake)

        assert summary_module.call_llm("hello") == "done"

        request = fake.requests[0]
        assert request["url"] == "http://localhost:1234/v1/chat/completions"
        assert request["json"]["model"] == "test-model"
        assert request["json"]["messages"] == [{"role": "user", "content": "hello"}]
        assert "Authorization" not in request["headers"]

    def test_sends_api_key_when_set(self, monkeypatch):
        monkeypatch.setenv("LLM_API_URL", "http://localhost:1234/v1")
        monkeypatch.setenv("LLM_MODEL", "test-model")
        monkeypatch.setenv("LLM_API_KEY", "secret-key")

        def response():
            return type(
                "Response",
                (),
                {"status_code": 200, "json": lambda self: {}},
            )()

        fake = self._fake_client_class(response)
        monkeypatch.setattr(httpx, "Client", fake)

        with pytest.raises(HTTPException):
            summary_module.call_llm("hello")

        assert fake.requests[0]["headers"]["Authorization"] == "Bearer secret-key"

    def test_model_not_configured(self, monkeypatch):
        monkeypatch.delenv("LLM_MODEL", raising=False)

        with pytest.raises(HTTPException) as excinfo:
            summary_module.call_llm("hello")

        assert excinfo.value.status_code == 503
        assert "LLM_MODEL" in excinfo.value.detail

    def test_unreachable_endpoint(self, monkeypatch):
        monkeypatch.setenv("LLM_API_URL", "http://localhost:1234/v1")
        monkeypatch.setenv("LLM_MODEL", "test-model")

        class FakeClient:
            def __init__(self, timeout=None):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def post(self, *args, **kwargs):
                raise httpx.ConnectError("connection refused")

        monkeypatch.setattr(httpx, "Client", FakeClient)

        with pytest.raises(HTTPException) as excinfo:
            summary_module.call_llm("hello")

        assert excinfo.value.status_code == 502
        assert "http://localhost:1234/v1" in excinfo.value.detail

    def test_error_status_from_endpoint(self, monkeypatch):
        monkeypatch.setenv("LLM_API_URL", "http://localhost:1234/v1")
        monkeypatch.setenv("LLM_MODEL", "test-model")

        def response():
            return type(
                "Response",
                (),
                {"status_code": 500, "text": "internal error", "json": lambda self: {}},
            )()

        fake = self._fake_client_class(response)
        monkeypatch.setattr(httpx, "Client", fake)

        with pytest.raises(HTTPException) as excinfo:
            summary_module.call_llm("hello")

        assert excinfo.value.status_code == 502
        assert "500" in excinfo.value.detail

    def test_malformed_payload(self, monkeypatch):
        monkeypatch.setenv("LLM_API_URL", "http://localhost:1234/v1")
        monkeypatch.setenv("LLM_MODEL", "test-model")

        def response():
            return type(
                "Response",
                (),
                {"status_code": 200, "text": "{}", "json": lambda self: {"nope": True}},
            )()

        fake = self._fake_client_class(response)
        monkeypatch.setattr(httpx, "Client", fake)

        with pytest.raises(HTTPException) as excinfo:
            summary_module.call_llm("hello")

        assert excinfo.value.status_code == 502
        assert "Unexpected response format" in excinfo.value.detail
