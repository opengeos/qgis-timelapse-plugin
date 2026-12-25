import datetime
from types import SimpleNamespace

from timelapse.core import timelapse_core


def test_date_sequence_week_uses_seven_day_ranges_with_clipped_end():
    ranges = timelapse_core.date_sequence(
        start_year=2026,
        end_year=2026,
        start_date="01-01",
        end_date="01-20",
        frequency="week",
        step=1,
    )

    assert ranges == [
        (
            datetime.date(2026, 1, 1),
            datetime.date(2026, 1, 7),
            "2026-01-01",
        ),
        (
            datetime.date(2026, 1, 8),
            datetime.date(2026, 1, 14),
            "2026-01-08",
        ),
        (
            datetime.date(2026, 1, 15),
            datetime.date(2026, 1, 20),
            "2026-01-15",
        ),
    ]


def test_date_sequence_week_respects_step():
    ranges = timelapse_core.date_sequence(
        start_year=2026,
        end_year=2026,
        start_date="01-01",
        end_date="01-31",
        frequency="week",
        step=2,
    )

    assert [label for _start, _end, label in ranges] == [
        "2026-01-01",
        "2026-01-15",
        "2026-01-29",
    ]


def test_date_sequence_dekadal_uses_calendar_dekads():
    ranges = timelapse_core.date_sequence(
        start_year=2026,
        end_year=2026,
        start_date="01-01",
        end_date="01-31",
        frequency="dekadal",
        step=1,
    )

    assert ranges == [
        (
            datetime.date(2026, 1, 1),
            datetime.date(2026, 1, 10),
            "2026-01-01",
        ),
        (
            datetime.date(2026, 1, 11),
            datetime.date(2026, 1, 20),
            "2026-01-11",
        ),
        (
            datetime.date(2026, 1, 21),
            datetime.date(2026, 1, 31),
            "2026-01-21",
        ),
    ]


def test_date_sequence_dekadal_respects_step():
    ranges = timelapse_core.date_sequence(
        start_year=2026,
        end_year=2026,
        start_date="01-01",
        end_date="01-31",
        frequency="dekadal",
        step=2,
    )

    assert [label for _start, _end, label in ranges] == [
        "2026-01-01",
        "2026-01-21",
    ]


def test_date_sequence_dekadal_uses_actual_month_end():
    ranges = timelapse_core.date_sequence(
        start_year=2026,
        end_year=2026,
        start_date="02-01",
        end_date="02-28",
        frequency="dekadal",
        step=1,
    )

    assert ranges[-1] == (
        datetime.date(2026, 2, 21),
        datetime.date(2026, 2, 28),
        "2026-02-21",
    )


def test_overlay_heights_are_dropped(monkeypatch):
    """Earth Engine rejects coordinates that carry a height."""
    fake_ee = SimpleNamespace(
        FeatureCollection=lambda geojson: geojson,
        Feature=lambda geojson: geojson,
        Geometry=lambda geojson: geojson,
    )
    monkeypatch.setattr(timelapse_core, "ee", fake_ee, raising=False)
    polygon = [[[0.0, 0.0, 5.0], [1.0, 0.0, 5.0], [1.0, 1.0, 5.0], [0.0, 0.0, 5.0]]]
    flat_polygon = [[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 0.0]]]
    geometries = [
        {"type": "Point", "coordinates": [1.0, 2.0, 3.0]},
        {"type": "Polygon", "coordinates": polygon},
        {"type": "MultiPolygon", "coordinates": [polygon]},
        {
            "type": "GeometryCollection",
            "geometries": [{"type": "Point", "coordinates": [1.0, 2.0, 3.0]}],
        },
        {"type": "LineString", "coordinates": [[0.0, 1.0, 5.0], [2.0, 3.0, 5.0]]},
        {"type": "Point", "coordinates": [1.0, 2.0]},
    ]

    collection = timelapse_core.geojson_to_ee_featurecollection(
        {
            "type": "FeatureCollection",
            "features": [{"type": "Feature", "geometry": g} for g in geometries],
        }
    )

    result = [feature["geometry"] for feature in collection["features"]]
    assert result[0]["coordinates"] == [1.0, 2.0]
    assert result[1]["coordinates"] == flat_polygon
    assert result[2]["coordinates"] == [flat_polygon]
    assert result[3]["geometries"][0]["coordinates"] == [1.0, 2.0]
    assert result[4]["coordinates"] == [[0.0, 1.0], [2.0, 3.0]]
    assert result[5]["coordinates"] == [1.0, 2.0]

    feature = {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [1.0, 2.0, 3.0]},
    }
    collection = timelapse_core.geojson_to_ee_featurecollection(feature)
    assert collection[0]["geometry"]["coordinates"] == [1.0, 2.0]

    point = {"type": "Point", "coordinates": [1.0, 2.0, 3.0]}
    collection = timelapse_core.geojson_to_ee_featurecollection(point)
    assert collection[0]["coordinates"] == [1.0, 2.0]
