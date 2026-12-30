from tripwire.metrics.zones import assign_zone, fit_zones

BOUNDS = (0.0, 0.0, 10000.0, 10000.0)


def cluster(cx, cy, n):
    return [(cx + (i % 3) * 100, cy + (i % 2) * 100) for i in range(n)]


def test_same_input_gives_same_zones():
    points = cluster(1000, 1000, 30) + cluster(8000, 8000, 20)
    assert fit_zones(points, BOUNDS) == fit_zones(list(reversed(points)), BOUNDS)


def test_separate_clusters_become_separate_zones_ranked_by_weight():
    points = cluster(1000, 1000, 30) + cluster(8000, 8000, 20)
    zones = fit_zones(points, BOUNDS)
    assert [z.weight for z in zones] == [30, 20]
    assert [z.zone for z in zones] == [1, 2]
    assert zones[0].label == "lower left 1"
    assert zones[1].label == "upper right 2"


def test_nearby_cells_merge_into_one_zone():
    points = [(1000, 1000)] * 5 + [(1400, 1000)] * 3 + [(1000, 1500)] * 2
    assert len(fit_zones(points, BOUNDS)) == 1


def test_every_point_maps_to_nearest_zone():
    zones = fit_zones(cluster(1000, 1000, 30) + cluster(8000, 8000, 20), BOUNDS)
    assert assign_zone(zones, 1100, 1100) == 1
    assert assign_zone(zones, 7900, 8100) == 2


def test_no_points_no_zones():
    assert fit_zones([], BOUNDS) == []
    assert assign_zone([], 1, 1) is None
