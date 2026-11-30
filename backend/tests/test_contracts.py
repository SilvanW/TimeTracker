def make_project(client, name="Acme", project_nr=1):
    response = client.post("/projects/", json={"name": name, "project_nr": project_nr})
    assert response.status_code == 200
    return response.json()


def make_time(client, project_id, start, end):
    response = client.post(
        "/time/",
        json={"project_id": project_id, "start": start, "end": end},
    )
    assert response.status_code == 200
    return response.json()


class TestWeeklyHours:
    def test_empty(self, client):
        response = client.get("/contracts/weekly_hours")
        assert response.status_code == 200
        assert response.json() == []

    def test_one_row_per_week_with_entries_descending(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # 2025 w23
        make_time(
            client, project["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # 2025 w23 (dup)
        make_time(
            client, project["id"], "2025-06-09T09:00:00", "2025-06-09T17:00:00"
        )  # 2025 w24
        make_time(
            client, project["id"], "2025-03-10T09:00:00", "2025-03-10T17:00:00"
        )  # 2025 w11
        make_time(
            client, project["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # 2024 w22

        response = client.get("/contracts/weekly_hours")

        assert response.status_code == 200
        # Week 23 has two entries but appears only once; sorted by (year, week)
        # descending; week 11 gets four days, the rest five.
        assert response.json() == [
            {"year": 2025, "calendar_week": 24, "daily_hours": 8.6, "days": 5.0},
            {"year": 2025, "calendar_week": 23, "daily_hours": 8.6, "days": 5.0},
            {"year": 2025, "calendar_week": 11, "daily_hours": 8.6, "days": 4.0},
            {"year": 2024, "calendar_week": 22, "daily_hours": 8.6, "days": 5.0},
        ]

    def test_week_eleven_has_four_days(self, client):
        project = make_project(client)
        make_time(
            client, project["id"], "2025-03-10T09:00:00", "2025-03-10T17:00:00"
        )  # 2025 w11

        response = client.get("/contracts/weekly_hours")

        assert response.json() == [
            {"year": 2025, "calendar_week": 11, "daily_hours": 8.6, "days": 4.0},
        ]

    def test_new_year_days_grouped_by_calendar_year(self, client):
        project = make_project(client)
        # 2025-12-29 is ISO week 1 of 2026, but the endpoint keys weeks by
        # (calendar year, ISO week), so it shows up as (2025, 1).
        make_time(client, project["id"], "2025-12-29T09:00:00", "2025-12-29T17:00:00")

        response = client.get("/contracts/weekly_hours")

        assert response.json() == [
            {"year": 2025, "calendar_week": 1, "daily_hours": 8.6, "days": 5.0},
        ]
