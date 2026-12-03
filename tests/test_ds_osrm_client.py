from data_science.geospatial.osrm_client import build_osrm_driving_url, geojson_to_leaflet_coords


def test_osrm_url_and_coord_swap():
    url = build_osrm_driving_url("https://router.project-osrm.org/", 28.6, 77.2, 19.0, 72.8)
    assert "/route/v1/driving/77.2,28.6;72.8,19.0" in url
    pts = geojson_to_leaflet_coords([[77.2, 28.6], [72.8, 19.0]])
    assert pts == [[28.6, 77.2], [19.0, 72.8]]
