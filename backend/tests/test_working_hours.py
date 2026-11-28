def make_working_hours(client, effective_date="2025-01-01", percentage=100):
    response = client.post(
        "/working_hours/",
        json={"effective_date": effective_date, "percentage": percentage},
    )
    assert response.status_code == 200
    return response.json()


class TestReadWorkingHours:
    def test_empty(self, client):
        response = client.get("/working_hours/")
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_all_ordered_by_effective_date(self, client):
        make_working_hours(client, effective_date="2025-06-01", percentage=80)
        make_working_hours(client, effective_date="2025-01-01", percentage=100)
        make_working_hours(client, effective_date="2025-03-15", percentage=50)

        response = client.get("/working_hours/")

        body = response.json()
        assert [w["effective_date"] for w in body] == [
            "2025-01-01",
            "2025-03-15",
            "2025-06-01",
        ]


class TestCreateWorkingHours:
    def test_create(self, client):
        response = client.post(
            "/working_hours/",
            json={"effective_date": "2025-03-15", "percentage": 80},
        )

        body = response.json()
        assert body["effective_date"] == "2025-03-15"
        assert body["percentage"] == 80
        assert body["id"] is not None

    def test_percentage_above_100_rejected(self, client):
        response = client.post(
            "/working_hours/",
            json={"effective_date": "2025-03-15", "percentage": 101},
        )
        assert response.status_code == 422

    def test_negative_percentage_rejected(self, client):
        response = client.post(
            "/working_hours/",
            json={"effective_date": "2025-03-15", "percentage": -1},
        )
        assert response.status_code == 422

    def test_boundary_percentages_accepted(self, client):
        assert (
            make_working_hours(client, effective_date="2025-01-01", percentage=0)[
                "percentage"
            ]
            == 0
        )
        assert (
            make_working_hours(client, effective_date="2025-01-02", percentage=100)[
                "percentage"
            ]
            == 100
        )


class TestDeleteWorkingHours:
    def test_delete(self, client):
        entry = make_working_hours(client)

        response = client.delete(f"/working_hours/{entry['id']}")

        assert response.status_code == 200
        assert response.json() == {"message": "Working hours deleted successfully"}
        assert client.get("/working_hours/").json() == []

    def test_delete_not_found(self, client):
        response = client.delete("/working_hours/999")

        assert response.status_code == 200
        assert response.json() == {"error": "Working hours not found"}
