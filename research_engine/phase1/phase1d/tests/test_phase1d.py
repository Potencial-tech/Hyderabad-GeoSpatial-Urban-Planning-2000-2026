import csv, json, sys
from pathlib import Path
import geopandas as gpd
from shapely.geometry import box
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from reconcile_village_schedules import match
from qa_boundary_release import run as qa_run
from validate_signoff import validate

def write_schedule(path, rows):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['district','mandal','village','village_code_optional','schedule_status']);w.writeheader();w.writerows(rows)

def source(path):
    g=gpd.GeoDataFrame({'District':['D1','D1'],'Subdistt':['M1','M1'],'V_Name':['V1','V2'],'villcode':['001','002']},geometry=[box(78,17,78.1,17.1),box(78.1,17,78.2,17.1)],crs='EPSG:4326')
    g.to_file(path,driver='GeoJSON')

def test_code_match_and_reconcile(tmp_path):
    sch=tmp_path/'s.csv';poly=tmp_path/'p.geojson';write_schedule(sch,[{'district':'D1','mandal':'M1','village':'V1','village_code_optional':'001','schedule_status':'COMPLETE'}]);source(poly)
    r=match('hmda2008',sch,poly,tmp_path/'out')
    assert r['matched_rows']==1 and r['match_method']=='VILLAGE_CODE'

def test_incomplete_template_rejected(tmp_path):
    sch=tmp_path/'s.csv';poly=tmp_path/'p.geojson';write_schedule(sch,[{'district':'','mandal':'','village':'','village_code_optional':'','schedule_status':'TEMPLATE_ONLY'}]);source(poly)
    try: match('hmda2008',sch,poly,tmp_path/'out')
    except ValueError as e: assert 'TEMPLATE_ONLY' in str(e)
    else: assert False

def test_qa_report_never_certifies(tmp_path):
    p=tmp_path/'p.gpkg';g=gpd.GeoDataFrame({'id':[1]},geometry=[box(78,17,78.1,17.1)],crs='EPSG:4326');g.to_file(p,driver='GPKG')
    r=qa_run('hmda2008',p,tmp_path/'qa.json')
    assert r['validity']=='PASS' and r['legal_certification']=='NOT_GRANTED_BY_AUTOMATED_QA'

def test_human_signoff_requires_all_fields(tmp_path):
    p=tmp_path/'sign.csv'
    p.write_text('frame_id,reviewer_name,reviewer_role,review_date,legal_notification_checked,schedule_completeness_checked,village_code_crosswalk_checked,geometry_qa_report,exceptions,decision,signature_or_reference\nhmda2008,,,,,,,,,PENDING,\n')
    try: validate(p,'hmda2008')
    except ValueError as e: assert 'incomplete' in str(e)
    else: assert False
