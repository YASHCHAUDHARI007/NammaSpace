#!/usr/bin/env python3
"""Combine technical cards with recorded application footage. Deliberately no generated voice."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT/'video-work/round2'
OUT = ROOT/'submission/TM-CF2EE972EFB_StackOverHack/narrated_video.mp4'
recording = json.loads((WORK/'recording.json').read_text())
source_probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','json',recording['source']],text=True))
source_duration=float(source_probe['format']['duration'])
last=recording['segments'][-1]
# Playwright's video clock starts on its first captured frame, after context/page startup.
startup_offset=max(0,last['start']+last['duration']-source_duration)
jobs=[]
for name,duration in [('01',20),('02',25),('03',25),('04',20)]:
    jobs.append({'image':str(WORK/f'slide-{name}.png'),'duration':duration,'name':f'card-{name}'})
labels={
    'floor-walk':'3D walkthrough | Current local production build',
    'room-504':'Room 504 | Video-based reconstruction',
    'search-and-route':'POI search | Walking routes and turn instructions',
    'room-503':'Room 503 | Open the scan from the floor map'
}
targets={'floor-walk':30,'room-504':25,'search-and-route':35,'room-503':30}
for s in recording['segments']:jobs.append({**s,'start':max(0,s['start']-startup_offset),'duration':targets[s['name']],'source_duration':s['duration'],'source':recording['source'],'label':labels[s['name']]})
jobs.append({'image':str(WORK/'slide-05.png'),'duration':30,'name':'card-05'})
clips=[]
for i,job in enumerate(jobs):
    output=WORK/f'cut-{i:02d}.mp4'
    duration=job['duration']
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y']
    if 'image' in job:
        cmd+=['-loop','1','-framerate','25','-i',job['image']]
        filters='scale=1280:720,setsar=1,fps=25,format=yuv420p'
    else:
        cmd+=['-ss',str(job['start']),'-t',str(job['source_duration']),'-i',job['source']]
        rate=duration/job['source_duration']
        filters=f"setpts=(PTS-STARTPTS)*{rate:.9f},scale=1280:720,setsar=1,fps=25,format=yuv420p"
    filters+=f',tpad=stop_mode=clone:stop_duration=1,fade=t=in:st=0:d=0.3,fade=t=out:st={duration-0.3}:d=0.3'
    cmd+=['-vf',filters,'-t',str(duration),'-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-video_track_timescale','12800',str(output)]
    print(f'Encoding {i+1}/{len(jobs)}: {job["name"]}',flush=True)
    subprocess.run(cmd,check=True)
    clips.append(output)
concat=WORK/'concat.txt'
concat.write_text(''.join("file '"+str(p).replace("'","'\\''")+"'\n" for p in clips))
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy','-an','-movflags','+faststart','-metadata','title=Namma Space - StackOverHack - Round 2','-metadata','comment=Silent master for team human voice-over. Viewer footage is from the local production build. This is not a raw phone capture.',str(OUT)],check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(OUT)],text=True))
assert 239.9 <= float(probe['format']['duration']) <= 240.2
assert not any(s['codec_type']=='audio' for s in probe['streams'])
(ROOT/'submission/video-metadata.json').write_text(json.dumps({'file':str(OUT.relative_to(ROOT)),'duration_seconds':float(probe['format']['duration']),'human_voiceover_added':False,'has_audio_stream':False,'width':1280,'height':720,'chapters':[{'title':j['name'],'duration_seconds':j['duration']} for j in jobs],'recording_page_errors':recording['pageErrors']},indent=2)+'\n')
print(f'Created {OUT} ({probe["format"]["duration"]} seconds; silent)',flush=True)
