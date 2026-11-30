#!/usr/bin/env python3
"""Build the review package from current source, team metadata, and captured UI frames."""
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
import pypdfium2 as pdfium
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'submission'
WORK = ROOT / 'video-work/round2'
TEAM = json.loads((SOURCE / 'team.json').read_text())
OUT = SOURCE / f"{TEAM['team_id']}_{TEAM['team_name']}"
OUT.mkdir(parents=True, exist_ok=True)
WORK.mkdir(parents=True, exist_ok=True)
subprocess.run(['node','--input-type=module','-e',"import { FLOOR_1, getFloor1Navigator } from './src/floor/floor1.js'; import fs from 'node:fs'; const nav=getFloor1Navigator(); const data={floor:FLOOR_1,pois:nav.pois,defaultStart:nav.defaultStart,routes:nav.pois.filter(p=>p.number==='503'||p.id==='poi-lift').map(p=>({name:p.name,route:nav.route(nav.defaultStart,p)}))}; fs.writeFileSync('video-work/round2/floor.json',JSON.stringify(data));"],cwd=ROOT,check=True)
FOREST = colors.HexColor('#17382B')
SAGE = colors.HexColor('#DCE7DF')
INK = colors.HexColor('#23342D')
MUTED = colors.HexColor('#586A61')
IVORY = colors.HexColor('#F7F6EF')
W, H = A4
M = 44
PW = W - 2*M
STYLE = ParagraphStyle('body', fontName='Helvetica', fontSize=10.1, leading=14.7, textColor=INK)
SMALL = ParagraphStyle('small', parent=STYLE, fontSize=8.3, leading=11.6)
CAPTION = ParagraphStyle('caption', parent=SMALL, textColor=MUTED)
CELL = ParagraphStyle('cell', parent=SMALL, fontSize=8.5, leading=11.5)
abstract_text = []


class Document:
    def __init__(self, output):
        self.c = canvas.Canvas(str(output), pagesize=A4)
        self.c.setTitle('Namma Space - StackOverHack - Round 2 Technical Abstract')
        self.c.setAuthor('StackOverHack')
        self.y = H-M
        self.page = 1

    def p(self, text, style=STYLE, gap=9):
        q = Paragraph(text, style)
        _, h = q.wrap(PW, H)
        if self.y - h < 57:
            raise ValueError(f'Page {self.page} content exceeds footer: {text[:70]}')
        q.drawOn(self.c, M, self.y-h)
        self.y -= h+gap
        abstract_text.append(text.replace('<br/>', '\n'))

    def title(self, label, title):
        self.p(label.upper(), ParagraphStyle('label', parent=SMALL, textColor=FOREST, fontName='Helvetica-Bold', spaceAfter=0), 8)
        self.p(title, ParagraphStyle('title', parent=STYLE, fontName='Helvetica-Bold', fontSize=25, leading=28, textColor=FOREST), 14)

    def h(self, text):
        self.y -= 4
        self.p(text, ParagraphStyle('head', parent=STYLE, fontSize=12.8, leading=16, fontName='Helvetica-Bold', textColor=FOREST), 7)

    def table(self, rows, widths):
        data = [[Paragraph(escape(str(v)), CELL) for v in row] for row in rows]
        t = Table(data, colWidths=widths)
        t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),SAGE), ('VALIGN',(0,0),(-1,-1),'TOP'),
            ('LEFTPADDING',(0,0),(-1,-1),8), ('RIGHTPADDING',(0,0),(-1,-1),8),
            ('TOPPADDING',(0,0),(-1,-1),7), ('BOTTOMPADDING',(0,0),(-1,-1),7),
            ('LINEBELOW',(0,0),(-1,-1),0.4,colors.HexColor('#CCD8CF'))]))
        _, h = t.wrap(PW,H)
        if self.y-h < 57: raise ValueError(f'Table overflow on page {self.page}')
        t.drawOn(self.c,M,self.y-h)
        self.y -= h+12
        abstract_text.extend(' | '.join(map(str,r)) for r in rows)

    def image(self, file, maxheight=260):
        with PILImage.open(file) as im: iw,ih = im.size
        h = min(maxheight,PW*ih/iw)
        width = h*iw/ih
        self.c.drawImage(str(file), M+(PW-width)/2, self.y-h, width=width,height=h,mask='auto')
        self.y -= h+9

    def finish(self, next_page=True):
        self.c.setStrokeColor(colors.HexColor('#CCD8CF'))
        self.c.line(M,43,W-M,43)
        self.c.setFont('Helvetica',7.5)
        self.c.setFillColor(MUTED)
        self.c.drawString(M,29,f"StackOverHack | {TEAM['team_id']} | Round 2 | 1 December 2026")
        self.c.drawRightString(W-M,29,f'{self.page} / 5')
        self.c.showPage()
        self.page+=1
        self.y=H-M
        if not next_page: self.c.save()


def floor_figure(c,x,y,w,h):
    data = json.loads((WORK/'floor.json').read_text())
    f=data['floor']; b=f['bounds']
    minx,miny,maxx,maxy=b['minX'],b['minY'],b['maxX'],b['maxY']
    scale=min((w-40)/(maxx-minx),(h-35)/(maxy-miny))
    ox=x+(w-(maxx-minx)*scale)/2
    oy=y+(h-(maxy-miny)*scale)/2
    def point(p):return ox+(p[0]-minx)*scale,oy+(maxy-p[1])*scale
    def poly(points,fill,stroke):
        p=c.beginPath();p.moveTo(*point(points[0]))
        for q in points[1:]:p.lineTo(*point(q))
        p.close();c.setFillColor(fill);c.setStrokeColor(stroke);c.drawPath(p,fill=1,stroke=1)
    c.setFillColor(IVORY);c.roundRect(x,y,w,h,8,fill=1,stroke=0)
    for outline in f['outlines']:poly(outline,colors.HexColor('#E4EBE6'),colors.HexColor('#BED0C2'))
    for r in f['rooms']:
        q=r['rect'];poly([[q['minX'],q['minY']],[q['maxX'],q['minY']],[q['maxX'],q['maxY']],[q['minX'],q['maxY']]],SAGE,FOREST)
        px,py=point([(q['minX']+q['maxX'])/2,(q['minY']+q['maxY'])/2])
        c.setFillColor(FOREST);c.setFont('Helvetica-Bold',9);c.drawCentredString(px,py,r['number'])
        if r['number']=='502':c.setFont('Helvetica',6.5);c.drawCentredString(px,py-10,'copy of 501')
    c.setStrokeColor(FOREST);c.setLineWidth(1.25)
    for wall in f['walls']:c.line(*point(wall['a']),*point(wall['b']))
    for r in data['routes']:
        if r['name']!='Room 503' or not r['route']:continue
        c.setStrokeColor(colors.HexColor('#D58B38'));c.setLineWidth(2.5)
        pts=r['route']['points']
        for a,b in zip(pts,pts[1:]):c.line(*point(a),*point(b))
    px,py=point(data['defaultStart']);c.setFillColor(colors.HexColor('#D58B38'));c.circle(px,py,3,fill=1,stroke=0)
    c.setFillColor(MUTED);c.setFont('Helvetica',8);c.drawString(x+12,y+12,'Floor-plan metadata; highlighted route to Room 503. North is up.')


doc=Document(OUT/'abstract.pdf')
# The first page begins with the identity block required by the user's checklist.
doc.p(f"<b>Team ID:</b> {escape(TEAM['team_id'])}",gap=3)
doc.p(f"<b>Team Name:</b> {escape(TEAM['team_name'])}",gap=8)
members=TEAM['members']
roster=[['Member name','College','Current year','Programme']]
roster += [[m.get('name',''),m.get('college',''),m.get('current_year',''),m.get('programme','')] for m in members]
if not members:roster.append(['MEMBER DETAILS PENDING','Required from team','Required','Required'])
doc.table(roster,[PW*.25,PW*.35,PW*.15,PW*.25])
doc.title('Namma Space | Round 2 technical abstract','A floor you can search<br/>and walk through')
doc.p('Namma Space connects captured indoor 3D scenes to searchable places and walking routes. The browser combines Gaussian splat reconstructions with a configured floor plan. A visitor can explore a room, find a destination, inspect a route, and open the matching 3D scan.')
doc.h('Problem and approach')
doc.p('A visual scan alone does not define a safe walking route. Splats describe appearance, while walls, door gaps, and obstacle proxies describe where a user can move. We keep these representations separate and align both to the same floor coordinates.')
doc.h('Current scope')
doc.p('Floor 1 contains separate reconstructions for Rooms 501, 503, 504, and 505 and the corridor. Room 502 uses a labelled approximate copy of Room 501. It is not an independently captured room. The map includes room entrances, the lift lobby, stairs, and corridor destinations.')
doc.table([['Reconstruction','Interaction','Navigation'],['Phone video and LiDAR captures','Browser 3D view; keyboard movement; mouse look','POI search; floor map; walking distance; turn instructions']],[PW/3]*3)
if not members:doc.p('<b>Review draft:</b> the complete member roster must be added before submission. The official sample has not yet been supplied, so exact filenames and the six link keys remain unconfirmed.',SMALL)
if (WORK/'room-504.png').exists():
    doc.image(WORK/'room-504.png',170)
    doc.p('Room 504 in the current local production build. This is a rendered viewer frame, not a raw capture.',CAPTION)
doc.finish()

doc.title('01 | Capture and reconstruction','From source capture to browser asset')
doc.p('The Floor 1 pipeline uses phone video and Polycam LiDAR captures. LiDAR exports provide keyframe photos, ARKit camera poses, depth/confidence maps, and an initial point cloud. The Room 504 video pipeline uses COLMAP camera reconstruction and registration to its LiDAR room frame.')
doc.table([['Stage','Implementation and evidence'],['Capture','Original source media, keyframes, depth maps, confidence maps, and camera metadata. Raw videos are pending for this package.'],['Camera and scale','Use ARKit poses for LiDAR keyframes. Use COLMAP poses for video. Align scan axes and scale to the room frame.'],['Gaussian training','Train gsplat with image losses. Use dense confidence-filtered LiDAR depth supervision for selected models. Add camera-pose refinement where the recorded comparison supports it.'],['Export and rendering','Crop and export models to .ksplat. Spark 2 builds a level-of-detail representation in the browser. GaussianSplats3D remains a fallback.']],[PW*.23,PW*.77])
doc.h('Model choices in this local snapshot')
doc.table([['Space','Chosen reconstruction'],['501 / approximate 502','Depth-supervised Room 501; pose-refined trial was rejected.'],['503','Dense depth plus per-camera pose refinement.'],['504','Video/COLMAP model registered to the LiDAR frame.'],['505 / corridor','Dense depth plus pose refinement in the current local assets.']],[PW*.29,PW*.71])
doc.h('What runs in the application')
doc.p('Next.js and React provide the application shell. Three.js manages the scene and camera. Spark renders splats. Reconstruction is an offline process; the website does not rebuild a room from uploaded raw video. The local checkout contains viewer source and model assets, but not all data and scripts needed for complete retraining.')
doc.p('Source: src/config/floor1Scenes.js; src/viewer/sceneLoader.js; docs/ghosting-analysis-2026-11-30.md. Scene text contains some older generic pipeline labels; the experiment record identifies the actual run choices.',CAPTION)
doc.finish()

doc.title('02 | Spatial interaction','One coordinate system for search and routes')
doc.p('Scan placement stores each room origin and rotation on the floor plan. A coordinate transform maps scan POIs and camera positions to plan coordinates. Rooms, doorways, zones, and obstacle proxies form the walking model.')
floor_figure(doc.c,M,doc.y-280,PW,280);doc.y-=294
doc.table([['Function','Current implementation'],['Find a place','Name, number, alias, prefix, substring, and typo matching. Nearest queries use walking distance and exclude unreachable targets.'],['Compute a route','0.1 m floor occupancy grid; Dijkstra distance field; line-of-sight smoothing; turn instructions and estimated walking time. Scene-local routes use A*.'],['Explore in 3D','Keyboard walking, mouse look / drag fallback, 1.6 m eye height, 0.36 m player radius, wall/proxy collision with sliding.'],['Edit POIs','POIs are configured in source. A general create-and-save tag editor is not implemented.']],[PW*.24,PW*.76])
doc.p('Collision quality depends on the configured plan and proxies. Individual Floor 1 room scenes have empty furniture-collider lists. The grid and its tests do not prove that every real chair, desk, step, or temporary obstruction is represented.',SMALL)
doc.finish()

doc.title('03 | Evidence and limits','Check geometry as well as appearance')
doc.p('The repository records controlled depth and pose experiments from 30 November 2026. Dense depth reduces splats in space that LiDAR measures as empty. Pose refinement reduces doubled edges in some scenes. The team selected models by paired renders and depth consistency, not image score alone.')
evidence=ROOT/'docs/evidence/ghosting-2026-11-30/pose-503-train.jpg'
if evidence.exists():
    with PILImage.open(evidence) as im: im.crop((0,0,im.width,im.height//2)).save(WORK/'evidence-503.jpg',quality=92)
    doc.image(WORK/'evidence-503.jpg',255)
    doc.p('Room 503, same training cameras: source images (left), depth-only model (middle), depth plus pose refinement (right). This is a crop of the saved experiment sheet, not an original phone video.',CAPTION)
doc.table([['Room 503 experiment','Depth only','Depth + pose'],['Median depth discrepancy','7.3 cm','6.6 cm'],['Validation LPIPS (lower is better)','0.486','0.440'],['Median learned pose correction','Not applied','2.2 cm / 0.33 degrees']],[PW*.5,PW*.25,PW*.25])
doc.p('These are repository-reported experimental results, not measurements repeated during package preparation. Validation cameras retain their original poses. Adjacent-frame evaluation does not establish performance at arbitrary new views. Scores from different rooms or datasets cannot rank training methods fairly.',SMALL)
doc.h('Remaining limitations')
doc.p('People, exposure changes, weak source coverage, softness, and ghosting remain. Room 502 is a copy. LiDAR-based scale is not a surveyed accuracy guarantee. Dense furniture collision and mobile performance need more validation. The viewer is for exploration and configured navigation; it is not a certified building survey or evacuation system.',SMALL)
doc.finish()

doc.title('04 | Reproduction and credits','Run the viewer and inspect the evidence')
doc.h('Setup and verification')
doc.p('Requirements: Node.js 18.18 or later, npm 9 or later, and a WebGL-capable browser. Install with <b>npm ci</b>. Run <b>npm test</b>, then <b>npm run build</b> and <b>npm run start</b>. The supplied models do not need API keys. package.json and package-lock.json define the viewer dependencies.')
doc.p('On 1 December 2026, the current checkout passed 33 automated tests with 3 legacy placement tests skipped. The production build passed. Checks cover configured routes, wall clearance, doorways, aliases, scan transforms, and asset fixture parsing. They do not certify complete physical obstacle coverage.')
doc.h('Included test data and provenance')
doc.p('tests/fixtures/sample-room-scan.glb and sample-capture.splat are small synthetic parser and navigation fixtures. They are not raw capture evidence. public/scenes contains the viewer reconstructions. The raw recordings, team roster, final narrated video, official link keys, and final branch link must be completed before upload.')
doc.h('Open-source credits')
doc.table([['Tool','Role / installed viewer license'],['Next.js 15.5.28; React 18.3.1','Application shell and UI / MIT'],['Three.js 0.180.0','WebGL scene, camera, and glTF loading / MIT'],['Spark 2.4.0; GaussianSplats3D 0.4.7','Gaussian splat rendering and conversion / MIT'],['Lucide React 0.468.0','Interface icons / ISC'],['gsplat; COLMAP / PyCOLMAP; FFmpeg','Offline training, camera reconstruction, and media processing. Use the license of each exact upstream checkout.']],[PW*.52,PW*.48])
doc.p('Polycam and Apple ARKit supply capture data and camera metadata; they are external capture products. Historical experiments also credit Nerfstudio and VGGT. Full source links and license notes are in THIRD_PARTY_NOTICES.md.',SMALL)
doc.h('Access')
doc.p(f'Hosted app: <link href="{TEAM["hosted_app"]}" color="#17382B">{TEAM["hosted_app"]}</link><br/>Repository: <link href="{TEAM["public_repository"]}" color="#17382B">{TEAM["public_repository"]}</link>',SMALL)
doc.p('The hosted page responds publicly. Its exact model version has not been matched to this local snapshot. The final repository link must point to the submitted Round 2 branch. These access notes do not replace the mandatory six-line links.txt.',SMALL)
doc.finish(False)
assert len(PdfReader(OUT/'abstract.pdf').pages)==5
(SOURCE/'abstract-source.md').write_text('# Namma Space technical abstract\n\n'+'\n\n'.join(abstract_text)+'\n')

# Generate presentation cards for the silent video. UI recordings are separate real app footage.
def slide(number,label,title,lines,foot='StackOverHack  |  TM-CF2EE972EFB'):
    f=WORK/f'slide-{number}.pdf'
    c=canvas.Canvas(str(f),pagesize=(1280,720))
    c.setFillColor(IVORY);c.rect(0,0,1280,720,fill=1,stroke=0)
    c.setFillColor(FOREST);c.rect(0,0,24,720,fill=1,stroke=0)
    c.setFont('Helvetica-Bold',15);c.drawString(80,646,label.upper())
    title_style=ParagraphStyle('st',fontName='Helvetica-Bold',fontSize=52,leading=57,textColor=FOREST)
    p=Paragraph(title,title_style);_,th=p.wrap(1100,200);p.drawOn(c,80,600-th)
    y=550-th
    for line in lines:
        p=Paragraph(line,ParagraphStyle('sl',fontName='Helvetica',fontSize=25,leading=34,textColor=INK))
        _,lh=p.wrap(1090,500);p.drawOn(c,80,y-lh);y-=lh+23
    c.setFillColor(MUTED);c.setFont('Helvetica',15);c.drawString(80,48,foot)
    c.save()
    pdf=pdfium.PdfDocument(str(f));pdf[0].render(scale=1).to_pil().save(WORK/f'slide-{number}.png');pdf.close()

slide('01','Namma Space | Round 2','A floor you can search<br/>and walk through',[
    'Real indoor reconstructions. Searchable places. Walking routes.',
    '<b>Team:</b> StackOverHack &nbsp;&nbsp; <b>ID:</b> TM-CF2EE972EFB',
    'Silent master - add a team member\'s own voice before submission.'
])
slide('02','Source data','Capture the space',[
    'Phone video + Polycam LiDAR captures',
    'Keyframe images, ARKit poses, depth and confidence maps',
    'Separate reconstructions: 501, 503, 504, 505 and corridor',
    '<b>Room 502:</b> labelled copy of 501; not independently captured'
])
slide('03','Technical approach','Train, align, export',[
    '<b>Keyframes:</b> ARKit poses + LiDAR point initialization',
    '<b>Room 504 video:</b> COLMAP poses + LiDAR alignment',
    '<b>Training:</b> gsplat; dense depth and selected pose refinement',
    '<b>Browser:</b> compressed splats rendered with Spark 2'
])
slide('04','Navigation architecture','Appearance + walkability',[
    'Place scans and POIs in the floor-plan coordinate system',
    '0.1 m occupancy grid; configured walls, doors and obstacles',
    'Dijkstra floor distances; smoothed paths and turn instructions',
    'Scene-local A*; collision proxies for first-person movement'
])
slide('05','Verification and next steps','What works. What remains.',[
    '<b>Checked:</b> 33 tests pass; 3 legacy tests skipped; build passes',
    '<b>Limits:</b> ghosting, people, coverage gaps; no mobile benchmark',
    '<b>Scope:</b> configured POIs; no general create-and-save tag editor',
    '<b>Credits:</b> Next.js, React, Three.js, Spark, GaussianSplats3D, gsplat, COLMAP and FFmpeg'
])

# links.txt remains empty until the actual six official keys and their URLs are known.
keys=TEAM['official_link_keys']
links=TEAM['links']
linkfile=OUT/'links.txt'
if keys:
    if len(keys)!=6 or len(set(keys))!=6:raise ValueError('Supply exactly six distinct official keys')
    if all(links.get(k) for k in keys):linkfile.write_text(''.join(f'{k}={links[k]}\n' for k in keys))
    elif not linkfile.exists():linkfile.touch()
elif not linkfile.exists():linkfile.touch()

# Copy a runnable app, without git internals, credentials, installed packages, or build output.
app=OUT/'web_app'
app.mkdir(exist_ok=True)
for name in ['src','public','tests','scripts','docs']:
    shutil.copytree(ROOT/name,app/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store'))
for name in ['README.md','LICENSE','THIRD_PARTY_NOTICES.md','package.json','package-lock.json','next.config.mjs','.gitignore','.gitattributes']:
    shutil.copy2(ROOT/name,app/name)
manifest=[]
for file in sorted(app.rglob('*')):
    if file.is_file():manifest.append({'path':file.relative_to(app).as_posix(),'bytes':file.stat().st_size,'sha256':hashlib.file_digest(file.open('rb'),'sha256').hexdigest()})
(SOURCE/'web-app-manifest.json').write_text(json.dumps({'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'note':'Working-tree snapshot; includes local model updates. Not a published branch.','files':manifest},indent=2)+'\n')
print(json.dumps({'abstract_pages':5,'team_folder':str(OUT),'web_app_files':len(manifest),'web_app_bytes':sum(f['bytes'] for f in manifest),'members_supplied':len(members),'links_ready':bool(keys and all(links.get(k) for k in keys))},indent=2))
