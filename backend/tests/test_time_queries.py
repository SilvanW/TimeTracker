import pytest


def make_project(client, name="Acme", project_nr=1):
    response = client.post("/projects/", json={"name": name, "project_nr": project_nr})
    assert response.status_code == 200
    return response.json()


def make_time(client, project_id, start, end, description=None):
    payload = {"project_id": project_id, "start": start, "end": end}
    if description is not None:
        payload["description"] = description
    response = client.post("/time/", json=payload)
    assert response.status_code == 200
    return response.json()


class TestTimeByYear:
    def test_empty(self, client):
        response = client.get("/time/year")
        assert response.status_code == 200
        assert response.json() == []

    def test_groups_by_calendar_year_descending(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # 2024: 8h
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # 2025: 8h
        make_time(
            client, project["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # 2025: 4h

        response = client.get("/time/year")

        assert response.status_code == 200
        assert response.json() == [
            {"year": 2025, "total_time": 12.0},
            {"year": 2024, "total_time": 8.0},
        ]

    def test_year_filter(self, client):
        project = make_project(client)
        make_time(client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00")
        make_time(client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get("/time/year", params={"year": 2025})

        assert response.json() == [{"year": 2025, "total_time": 8.0}]

    def test_year_filter_no_match(self, client):
        project = make_project(client)
        make_time(client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get("/time/year", params={"year": 1999})

        assert response.json() == []


class TestTimeByCalendarWeek:
    def test_empty(self, client):
        response = client.get("/time/calendar_week")
        assert response.status_code == 200
        assert response.json() == []

    def test_groups_by_year_and_week_descending(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # (2025, 23): 8h
        make_time(
            client, project["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # (2025, 23): 4h
        make_time(
            client, project["id"], "2025-06-09T09:00:00", "2025-06-09T17:00:00"
        )  # (2025, 24): 8h
        make_time(
            client, project["id"], "2025-12-29T09:00:00", "2025-12-29T17:00:00"
        )  # (2025, 1): 8h
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # (2024, 22): 8h

        response = client.get("/time/calendar_week")

        assert response.status_code == 200
        assert response.json() == [
            {"year": 2025, "calendar_week": 24, "total_time": 8.0},
            {"year": 2025, "calendar_week": 23, "total_time": 12.0},
            {"year": 2025, "calendar_week": 1, "total_time": 8.0},
            {"year": 2024, "calendar_week": 22, "total_time": 8.0},
        ]

    def test_new_year_days_grouped_by_calendar_year(self, client):
        project = make_project(client)
        # 2025-12-29 is ISO week 1 of 2026, but its calendar year is 2025, so
        # it must be grouped as (2025, 1) — the EXTRACT(YEAR) semantics.
        make_time(client, project["id"], "2025-12-29T09:00:00", "2025-12-29T17:00:00")

        response = client.get("/time/calendar_week", params={"year": 2025})

        assert response.json() == [
            {"year": 2025, "calendar_week": 1, "total_time": 8.0},
        ]

    def test_year_filter(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # (2025, 23)
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # (2024, 22)

        response = client.get("/time/calendar_week", params={"year": 2024})

        assert response.json() == [
            {"year": 2024, "calendar_week": 22, "total_time": 8.0},
        ]


class TestTimeByDayOfYear:
    def test_empty(self, client):
        response = client.get("/time/day_of_year")
        assert response.status_code == 200
        assert response.json() == []

    def test_groups_by_year_and_day_descending(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # (2025, 153): 8h
        make_time(
            client, project["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # (2025, 154): 4h
        make_time(
            client, project["id"], "2025-06-03T13:00:00", "2025-06-03T15:00:00"
        )  # (2025, 154): 2h
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # (2024, 154): 8h

        response = client.get("/time/day_of_year")

        assert response.status_code == 200
        assert response.json() == [
            {"year": 2025, "day_of_year": 154, "total_time": 6.0},
            {"year": 2025, "day_of_year": 153, "total_time": 8.0},
            {"year": 2024, "day_of_year": 154, "total_time": 8.0},
        ]

    def test_year_filter(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # (2025, 153)
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # (2024, 154)

        response = client.get("/time/day_of_year", params={"year": 2025})

        assert response.json() == [
            {"year": 2025, "day_of_year": 153, "total_time": 8.0},
        ]


class TestTimeByDay:
    def test_empty(self, client):
        response = client.get("/time/day")
        assert response.status_code == 200
        assert response.json() == []

    def test_all_entries(self, client):
        project = make_project(client)
        a = make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00", "a"
        )
        make_time(
            client, project["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00", "b"
        )

        response = client.get("/time/day")

        body = response.json()
        assert len(body) == 2
        assert [e["description"] for e in body] == ["a", "b"]
        # Each entry carries its computed duration and full identity.
        assert body[0]["id"] == a["id"]
        assert body[0]["project_id"] == project["id"]
        assert body[0]["total_time"] == 8.0
        assert body[1]["total_time"] == 4.0

    def test_year_and_day(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00", "a"
        )  # yday 153
        make_time(
            client, project["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00", "b"
        )  # yday 154
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00", "c"
        )  # 2024 yday 154

        response = client.get("/time/day", params={"year": 2025, "day_of_year": 154})

        body = response.json()
        assert len(body) == 1
        assert body[0]["description"] == "b"
        assert body[0]["total_time"] == 4.0

    def test_year_only_returns_all_entries_that_year(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00", "a"
        )
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00", "c"
        )

        response = client.get("/time/day", params={"year": 2025})

        body = response.json()
        assert len(body) == 1
        assert body[0]["description"] == "a"

    def test_day_only_filters_across_years(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00", "b"
        )  # 2025 yday 154
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00", "c"
        )  # 2024 yday 154

        response = client.get("/time/day", params={"day_of_year": 154})

        body = response.json()
        assert len(body) == 2
        assert {e["description"] for e in body} == {"b", "c"}

    def test_day_out_of_range_returns_empty(self, client):
        project = make_project(client)
        make_time(client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        # 2025 is not a leap year, so day 366 does not exist.
        response = client.get("/time/day", params={"year": 2025, "day_of_year": 366})

        assert response.json() == []

    def test_day_zero_returns_empty(self, client):
        project = make_project(client)
        make_time(client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get("/time/day", params={"year": 2025, "day_of_year": 0})

        assert response.json() == []

    def test_entries_ordered_by_start_time(self, client):
        project = make_project(client)
        # Inserted in non-chronological order on the same day.
        make_time(
            client,
            project["id"],
            "2025-06-02T13:00:00",
            "2025-06-02T17:00:00",
            "afternoon",
        )
        make_time(
            client,
            project["id"],
            "2025-06-02T09:00:00",
            "2025-06-02T12:00:00",
            "morning",
        )

        response = client.get("/time/day", params={"year": 2025, "day_of_year": 153})

        body = response.json()
        assert [e["description"] for e in body] == ["morning", "afternoon"]


class TestTimeByProject:
    def _make_two_projects(self, client):
        p1 = make_project(client, name="Alpha", project_nr=1)
        p2 = make_project(client, name="Beta", project_nr=2)
        return p1, p2

    def test_empty(self, client):
        response = client.get("/time/project")
        assert response.status_code == 200
        assert response.json() == []

    def test_all_groups_by_project_ascending(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(
            client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # P1: 8
        make_time(
            client, p1["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # P1: 4
        make_time(
            client, p1["id"], "2025-01-02T09:00:00", "2025-01-02T17:00:00"
        )  # P1: 8
        make_time(
            client, p2["id"], "2025-06-05T09:00:00", "2025-06-05T11:00:00"
        )  # P2: 2
        make_time(
            client, p2["id"], "2025-06-09T09:00:00", "2025-06-09T17:00:00"
        )  # P2: 8
        make_time(
            client, p2["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # P2: 8
        make_time(
            client, p2["id"], "2025-12-30T09:00:00", "2025-12-30T17:00:00"
        )  # P2: 8

        response = client.get("/time/project")

        assert response.status_code == 200
        assert response.json() == [
            {
                "project_id": p1["id"],
                "project_name": "Alpha",
                "project_nr": 1,
                "total_time": 20.0,
            },
            {
                "project_id": p2["id"],
                "project_name": "Beta",
                "project_nr": 2,
                "total_time": 26.0,
            },
        ]

    def test_year_filter(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(
            client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # P1 2025: 8
        make_time(
            client, p1["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # P1 2025: 4
        make_time(
            client, p2["id"], "2025-06-05T09:00:00", "2025-06-05T11:00:00"
        )  # P2 2025: 2
        make_time(
            client, p2["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # P2 2024: 8

        response = client.get("/time/project", params={"year": 2025})
        assert response.json() == [
            {
                "project_id": p1["id"],
                "project_name": "Alpha",
                "project_nr": 1,
                "total_time": 12.0,
            },
            {
                "project_id": p2["id"],
                "project_name": "Beta",
                "project_nr": 2,
                "total_time": 2.0,
            },
        ]

        # 2024 only has P2, so P1 is absent from the result.
        response = client.get("/time/project", params={"year": 2024})
        assert response.json() == [
            {
                "project_id": p2["id"],
                "project_name": "Beta",
                "project_nr": 2,
                "total_time": 8.0,
            },
        ]

    def test_calendar_week_and_year(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(
            client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # P1 w23: 8
        make_time(
            client, p1["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # P1 w23: 4
        make_time(
            client, p2["id"], "2025-06-05T09:00:00", "2025-06-05T11:00:00"
        )  # P2 w23: 2
        make_time(
            client, p2["id"], "2025-06-09T09:00:00", "2025-06-09T17:00:00"
        )  # P2 w24: 8

        response = client.get(
            "/time/project", params={"calendar_week": 23, "year": 2025}
        )

        assert response.json() == [
            {
                "project_id": p1["id"],
                "project_name": "Alpha",
                "project_nr": 1,
                "total_time": 12.0,
            },
            {
                "project_id": p2["id"],
                "project_name": "Beta",
                "project_nr": 2,
                "total_time": 2.0,
            },
        ]

    def test_calendar_week_and_year_boundary_week_one(self, client):
        p1, p2 = self._make_two_projects(client)
        # 2025 week 1 spans the year boundary: [2025-01-01, 2025-01-06) and
        # [2025-12-29, 2026-01-01). One entry in each half.
        make_time(
            client, p1["id"], "2025-01-02T09:00:00", "2025-01-02T17:00:00"
        )  # P1: 8
        make_time(
            client, p2["id"], "2025-12-30T09:00:00", "2025-12-30T17:00:00"
        )  # P2: 8

        response = client.get(
            "/time/project", params={"calendar_week": 1, "year": 2025}
        )

        assert response.json() == [
            {
                "project_id": p1["id"],
                "project_name": "Alpha",
                "project_nr": 1,
                "total_time": 8.0,
            },
            {
                "project_id": p2["id"],
                "project_name": "Beta",
                "project_nr": 2,
                "total_time": 8.0,
            },
        ]

    def test_calendar_week_only_filters_across_years(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(
            client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # P1 2025 w23: 8
        make_time(
            client, p2["id"], "2024-06-04T09:00:00", "2024-06-04T17:00:00"
        )  # P2 2024 w23: 8
        make_time(
            client, p2["id"], "2025-06-09T09:00:00", "2025-06-09T17:00:00"
        )  # P2 2025 w24: 8

        response = client.get("/time/project", params={"calendar_week": 23})

        assert response.json() == [
            {
                "project_id": p1["id"],
                "project_name": "Alpha",
                "project_nr": 1,
                "total_time": 8.0,
            },
            {
                "project_id": p2["id"],
                "project_name": "Beta",
                "project_nr": 2,
                "total_time": 8.0,
            },
        ]

    def test_nonexistent_week_returns_empty(self, client):
        p1, _ = self._make_two_projects(client)
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        # 2025 has only 52 ISO weeks, so week 53 matches nothing.
        response = client.get(
            "/time/project", params={"calendar_week": 53, "year": 2025}
        )

        assert response.json() == []


class TestProjectIdsParam:
    """Optional repeatable `project_ids` filter on the GET endpoints."""

    def _make_two_projects(self, client):
        p1 = make_project(client, name="Alpha", project_nr=1)
        p2 = make_project(client, name="Beta", project_nr=2)
        return p1, p2

    def test_calendar_week(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")
        make_time(client, p2["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get("/time/calendar_week", params={"project_ids": p2["id"]})

        assert response.json() == [
            {"year": 2025, "calendar_week": 23, "total_time": 8.0},
        ]

    def test_multiple_ids(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")
        make_time(client, p2["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get(
            "/time/calendar_week", params={"project_ids": [p1["id"], p2["id"]]}
        )

        assert response.json() == [
            {"year": 2025, "calendar_week": 23, "total_time": 16.0},
        ]

    def test_year(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(client, p1["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00")
        make_time(client, p2["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get("/time/year", params={"project_ids": p1["id"]})

        assert response.json() == [{"year": 2024, "total_time": 8.0}]

    def test_day_of_year(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")
        make_time(client, p2["id"], "2025-06-02T08:00:00", "2025-06-02T12:00:00")

        response = client.get(
            "/time/day_of_year", params={"year": 2025, "project_ids": p1["id"]}
        )

        assert response.json() == [
            {"year": 2025, "day_of_year": 153, "total_time": 8.0},
        ]

    def test_day(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")
        make_time(client, p2["id"], "2025-06-02T08:00:00", "2025-06-02T12:00:00")

        response = client.get(
            "/time/day",
            params={"year": 2025, "day_of_year": 153, "project_ids": p2["id"]},
        )

        body = response.json()
        assert len(body) == 1
        assert body[0]["project_id"] == p2["id"]
        assert body[0]["total_time"] == 4.0

    def test_project(self, client):
        p1, p2 = self._make_two_projects(client)
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")
        make_time(client, p2["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get(
            "/time/project",
            params={"calendar_week": 23, "year": 2025, "project_ids": p1["id"]},
        )

        assert response.json() == [
            {
                "project_id": p1["id"],
                "project_name": "Alpha",
                "project_nr": 1,
                "total_time": 8.0,
            },
        ]

    def test_combines_with_year(self, client):
        p1, _ = self._make_two_projects(client)
        make_time(client, p1["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00")
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get(
            "/time/calendar_week", params={"year": 2024, "project_ids": p1["id"]}
        )

        assert response.json() == [
            {"year": 2024, "calendar_week": 22, "total_time": 8.0},
        ]

    def test_unknown_project_id_returns_empty(self, client):
        p1, _ = self._make_two_projects(client)
        make_time(client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00")

        response = client.get("/time/calendar_week", params={"project_ids": 999})

        assert response.json() == []


class TestProjectIdsParamValidation:
    """Non-integer `project_ids` values are rejected by FastAPI (422)."""

    @pytest.mark.parametrize(
        "path",
        [
            "/time/",
            "/time/year",
            "/time/calendar_week",
            "/time/day_of_year",
            "/time/day",
            "/time/project",
        ],
    )
    def test_non_integer_is_rejected(self, client, path):
        response = client.get(path, params={"project_ids": "not-a-number"})

        assert response.status_code == 422
        assert "detail" in response.json()


class TestYearParamValidation:
    """`year` below 1 used to reach `year_range` and 500 (no year 0 in
    Python); it is now rejected by FastAPI validation with a 422."""

    @pytest.mark.parametrize(
        "path",
        [
            "/time/",
            "/time/year",
            "/time/calendar_week",
            "/time/day_of_year",
            "/time/day",
            "/time/project",
        ],
    )
    @pytest.mark.parametrize("year", [0, -1])
    def test_year_below_one_is_rejected(self, client, path, year):
        response = client.get(path, params={"year": year})

        assert response.status_code == 422
        # FastAPI validation errors use a `detail` list, not `{"error": ...}`.
        assert "detail" in response.json()

    def test_year_one_is_accepted(self, client):
        response = client.get("/time/year", params={"year": 1})

        assert response.status_code == 200
        assert response.json() == []
