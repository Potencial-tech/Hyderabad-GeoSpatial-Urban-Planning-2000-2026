#!/usr/bin/env python3
"""Validate presence of human sign-off; never edits certification flags itself."""
import argparse,csv,json
from pathlib import Path
REQUIRED=['reviewer_name','reviewer_role','review_date','legal_notification_checked','schedule_completeness_checked','village_code_crosswalk_checked','geometry_qa_report','decision','signature_or_reference']
def validate(path,frame):
    with open(path,encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    row=next((r for r in rows if r.get('frame_id')==frame),None)
    if not row: raise ValueError(f'No sign-off row for {frame}')
    missing=[k for k in REQUIRED if not (row.get(k) or '').strip()]
    if missing: raise ValueError('Human sign-off incomplete: '+', '.join(missing))
    for k in ['legal_notification_checked','schedule_completeness_checked','village_code_crosswalk_checked']:
        if row[k].strip().lower() not in ('yes','true','checked','verified'): raise ValueError(f'{k} must explicitly record yes/true/checked/verified')
    if row['decision'].strip().upper()!='APPROVE': raise ValueError('Human reviewer decision must be APPROVE')
    return {'frame_id':frame,'human_review':'APPROVED','reviewer':row['reviewer_name'],'review_date':row['review_date'],'qa_report':row['geometry_qa_report'],'signature_reference':row['signature_or_reference'],'note':'This validates a recorded review; legal interpretation remains the reviewer’s responsibility.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--signoff',required=True);p.add_argument('--frame',choices=['hmda2008','hmr2025','ghmc_wards'],required=True);a=p.parse_args();print(json.dumps(validate(a.signoff,a.frame),indent=2))
if __name__=='__main__':main()
