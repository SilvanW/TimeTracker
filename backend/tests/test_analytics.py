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


class TestCalendarWeekOverview:
    def test_empty(self, client):
        response = client.get("/analytics/calendar_week/")
        assert response.status_code == 200
        assert response.json() == []

    def test_groups_by_week_number_merging_years(self, client):
        p1 = make_project(client, name="Alpha", project_nr=1)
        p2 = make_project(client, name="Beta", project_nr=2)
        make_time(
            client, p1["id"], "2025-06-02T09:00:00", "2025-06-02T17:00:00"
        )  # w23 (2025): 8
        make_time(
            client, p1["id"], "2025-06-03T08:00:00", "2025-06-03T12:00:00"
        )  # w23 (2025): 4
        make_time(
            client, p2["id"], "2024-06-04T09:00:00", "2024-06-04T17:00:00"
        )  # w23 (2024): 8
        make_time(
            client, p2["id"], "2024-06-02T09:00:00", "2024-06-02T17:00:00"
        )  # w22 (2024): 8
        make_time(
            client, p1["id"], "2025-06-09T09:00:00", "2025-06-09T17:00:00"
        )  # w24 (2025): 8

        response = client.get("/analytics/calendar_week/")

        assert response.status_code == 200
        # The same week number in different years is merged into one entry
        # (week 23: 8 + 4 + 8 = 20); sorted ascending by week.
        assert response.json() == [
            {"duration": 8.0, "week": 22},
            {"duration": 20.0, "week": 23},
            {"duration": 8.0, "week": 24},
        ]
