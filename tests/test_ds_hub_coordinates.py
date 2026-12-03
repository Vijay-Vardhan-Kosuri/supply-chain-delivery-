from data_science.datasets.hub_coordinates import get_hub_metadata


def test_get_hub_metadata():
    hub = get_hub_metadata("del-hub-01")
    assert hub is not None and hub["region"] == "North"
    assert get_hub_metadata("UNKNOWN") is None
