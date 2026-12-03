from apps.warehouses.capacity_service import assess_hub_bottleneck


def test_assess_hub_bottleneck():
    ok = assess_hub_bottleneck(62.5, 1.8)
    assert ok["bottleneck"] is False and ok["headroom_pct"] == 37.5
    b1 = assess_hub_bottleneck(88.0, 1.5)
    assert b1["bottleneck"] is True and b1["over_capacity"] is True
    b2 = assess_hub_bottleneck(55.0, 3.4)
    assert b2["bottleneck"] is True and b2["slow_processing"] is True
