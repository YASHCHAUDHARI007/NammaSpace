#!/usr/bin/env python3
"""Report missing mandatory evidence. A draft must fail instead of appearing ready."""
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parent.parent
TEAM=json.loads((ROOT/'submission/team.json').read_text())
OUT=ROOT/'submission'/f"{TEAM['team_id']}_{TEAM['team_name']}"
checks=[]
def check(name,passed,detail):checks.append({'requirement':name,'passed':bool(passed),'detail':detail})

check('folder_name',OUT.name==f"{TEAM['team_id']}_{TEAM['team_name']}",OUT.name)
check('official_sample',TEAM['official_sample_received'],'Official sample layout and names must be checked.')
members=TEAM['members']
complete=bool(members) and all(all(str(m.get(k,'')).strip() for k in ['name','college','current_year','programme']) for m in members)
check('member_roster',complete,f'{len(members)} members supplied; all four fields are required.')
pdf=OUT/'abstract.pdf'
if pdf.exists():
    reader=PdfReader(pdf);first=reader.pages[0].extract_text()
    check('abstract_page_limit',1<=len(reader.pages)<=5,f'{len(reader.pages)} pages.')
    check('abstract_identity_first',first.startswith(f"Team ID: {TEAM['team_id']}") and TEAM['team_name'] in first,'Page 1 must begin with the team ID, team name, and complete roster.')
    check('abstract_roster',complete and all(str(m['name']) in first and str(m['college']) in first and str(m['current_year']) in first and str(m['programme']) in first for m in members),'All member fields must appear on page 1.')
else:check('abstract_exists',False,'abstract.pdf is missing.')

keys=TEAM['official_link_keys'];linkfile=OUT/'links.txt'
lines=linkfile.read_text().splitlines() if linkfile.exists() else []
valid=(len(keys)==6 and len(set(keys))==6 and len(lines)==6)
if valid:
    for expected,line in zip(keys,lines):
        key,sep,url=line.partition('=')
        valid=valid and key==expected and sep=='=' and bool(re.fullmatch(r'https://\S+',url)) and not any(bad in url.lower() for bad in ['localhost','127.0.0.1','ngrok','colab.research.google'])
check('exact_six_link_keys',valid,f'{len(lines)} populated lines; official key count {len(keys)}.')

raw=OUT/'raw_capture'
videos=[p for p in raw.rglob('*') if p.is_file() and p.suffix.lower() in ['.mp4','.mov','.m4v']]
check('raw_videos',bool(videos),f'{len(videos)} original video files found. Human provenance review is still required.')
log=raw/'capture_log.csv'
rows=list(csv.DictReader(log.open(newline=''))) if log.exists() else []
check('capture_log_data',bool(rows),f'{len(rows)} capture data rows.')
check('capture_log_official_schema',TEAM['raw_capture_schema_confirmed'],'Compare the CSV columns with the official raw_capture README.')
if videos and rows:
    by_name={row.get('filename'):row for row in rows}
    matches=True
    for p in videos:
        row=by_name.get(p.name,{})
        with p.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
        matches=matches and row.get('sha256')==digest
    check('raw_file_checksums',matches,'Each original video must have a matching SHA-256 log entry.')

video=OUT/'narrated_video.mp4'
if video.exists():
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)],text=True))
    duration=float(probe['format']['duration'])
    audio=any(s['codec_type']=='audio' for s in probe['streams'])
    check('video_duration',180<=duration<=300,f'{duration:.2f} seconds.')
    check('video_audio_track',audio,'An audio track must exist in the final narrated video.')
else:check('video_exists',False,'narrated_video.mp4 has not yet been assembled.')
check('team_human_voiceover',TEAM['human_voiceover_added'],'The team must record and review its own audible voice; a silent master is incomplete.')

app=OUT/'web_app'
check('web_app_source',all((app/p).exists() for p in ['README.md','package.json','package-lock.json','LICENSE','THIRD_PARTY_NOTICES.md','src','public/scenes','tests/fixtures/sample-room-scan.glb','tests/fixtures/sample-capture.splat']),'Runnable source, dependencies, sample data, and credits.')
manifest_path=ROOT/'submission/web-app-manifest.json'
if manifest_path.exists():
    manifest=json.loads(manifest_path.read_text())
    matched=True
    for row in manifest['files']:
        p=app/row['path']
        if not p.is_file():matched=False;continue
        with p.open('rb') as stream:matched=matched and hashlib.file_digest(stream,'sha256').hexdigest()==row['sha256']
    check('web_app_snapshot_integrity',matched,f'{len(manifest["files"])} files compared with the local manifest.')
check('round2_branch',bool(TEAM['round2_branch']) and TEAM.get('round2_branch_public_verified',False),'An explicit public branch URL and exact final snapshot must be verified.')
check('drive_public_access',TEAM.get('drive_public_access_verified',False),'Drive folder/file upload and Anyone-with-link Viewer permissions must be verified.')
report={'ready_for_submission':all(r['passed'] for r in checks),'checks':checks}
(ROOT/'submission/validation-report.json').write_text(json.dumps(report,indent=2)+'\n')
for r in checks:print(f"{'PASS' if r['passed'] else 'PENDING'}: {r['requirement']} - {r['detail']}")
print('READY' if report['ready_for_submission'] else 'REVIEW DRAFT: mandatory inputs remain.')
sys.exit(0 if report['ready_for_submission'] else 1)
