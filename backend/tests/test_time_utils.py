from datetime import datetime, timedelta

from app.routers.time_utils import (
    hours_between,
    iso_week,
    iso_week_year_ranges,
    year_range,
)


class TestYearRange:
    def test_returns_half_open_calendar_year(self):
        assert year_range(2025) == (datetime(2025, 1, 1), datetime(2026, 1, 1))

    def test_leap_year(self):
        assert year_range(2024) == (datetime(2024, 1, 1), datetime(2025, 1, 1))


class TestIsoWeek:
    def test_mid_year(self):
        assert iso_week(datetime(2025, 6, 2)) == 23

    def test_first_day_of_year(self):
        # 2025-01-01 is a Wednesday in ISO week 1.
        assert iso_week(datetime(2025, 1, 1)) == 1

    def test_new_year_days_of_next_iso_year(self):
        # 2025-12-29 .. 2025-12-31 are ISO week 1 (of ISO year 2026).
        assert iso_week(datetime(2025, 12, 29)) == 1
        assert iso_week(datetime(2025, 12, 31)) == 1


class TestIsoWeekYearRanges:
    def test_single_middle_week(self):
        # 2025 week 23 runs Mon 2025-06-02 .. Sun 2025-06-08.
        assert iso_week_year_ranges(2025, 23) == [
            (datetime(2025, 6, 2), datetime(2025, 6, 9)),
        ]

    def test_week_one_spans_year_boundary(self):
        # Calendar year 2025 contains ISO week 1 at both its start and end.
        assert iso_week_year_ranges(2025, 1) == [
            (datetime(2025, 1, 1), datetime(2025, 1, 6)),
            (datetime(2025, 12, 29), datetime(2026, 1, 1)),
        ]

    def test_week_one_only_at_start(self):
        # 2021-01-01 falls in ISO week 53 of 2020, so calendar year 2021
        # contains week 1 only at the beginning.
        assert iso_week_year_ranges(2021, 1) == [
            (datetime(2021, 1, 4), datetime(2021, 1, 11)),
        ]

    def test_week_53_at_year_end(self):
        # 2020 has 53 ISO weeks; week 53 falls at the end of the calendar year.
        assert iso_week_year_ranges(2020, 53) == [
            (datetime(2020, 12, 28), datetime(2021, 1, 1)),
        ]

    def test_nonexistent_week_returns_empty(self):
        # 2025 has only 52 ISO weeks.
        assert iso_week_year_ranges(2025, 53) == []

    def test_ranges_contain_only_days_with_that_week_number(self):
        for start, end in iso_week_year_ranges(2025, 1):
            day = start.date()
            while day < end.date():
                assert day.isocalendar().week == 1
                day += timedelta(days=1)


class TestHoursBetween:
    def test_full_hours(self):
        assert (
            hours_between(datetime(2025, 6, 2, 9, 0), datetime(2025, 6, 2, 17, 0))
            == 8.0
        )

    def test_fractional_hours(self):
        assert (
            hours_between(datetime(2025, 6, 2, 9, 0), datetime(2025, 6, 2, 13, 30))
            == 4.5
        )

    def test_across_midnight(self):
        assert (
            hours_between(datetime(2025, 6, 2, 22, 0), datetime(2025, 6, 3, 2, 0))
            == 4.0
        )

    def test_equal_timestamps(self):
        assert (
            hours_between(datetime(2025, 6, 2, 9, 0), datetime(2025, 6, 2, 9, 0)) == 0.0
        )
