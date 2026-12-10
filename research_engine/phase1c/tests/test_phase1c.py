import sys, tempfile
from pathlib import Path
import geopandas as gpd
from shapely.geometry import Point, Polygon
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'phase1c'/'src'))
from validate_manifest import validate
from harmonize_layers import stable_uid

def test_manifest_has_unique_ids_and_required_columns():
    r=validate(ROOT/'phase1c'/'config'/'layer_manifest.csv')
    assert r['ok'] and r['rows'] >= 5

def test_stable_uid_is_deterministic_and_layer_scoped():
    a=stable_uid('L1','SRC','42'); assert a==stable_uid('L1','SRC','42'); assert a!=stable_uid('L2','SRC','42')

def test_geojson_roundtrip_and_metric_area():
    poly=Polygon([(78.4,17.3),(78.5,17.3),(78.5,17.4),(78.4,17.4)])
    g=gpd.GeoDataFrame({'id':[1]},geometry=[poly],crs='EPSG:4326')
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'x.geojson'; g.to_file(p,driver='GeoJSON'); r=gpd.read_file(p)
        assert r.crs.to_epsg()==4326 and r.geometry.is_valid.all()
        assert r.to_crs(32644).geometry.area.iloc[0] > 0
