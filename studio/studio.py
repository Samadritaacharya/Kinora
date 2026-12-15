"""Kinora Atelier: local-only storyboard, model bridge and FFmpeg production engine."""
import argparse, base64, copy, hashlib, json, math, mimetypes, os, platform, re, secrets, shutil, subprocess, sys, threading, time, urllib.parse, urllib.request, uuid, wave, struct
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/'assets'; OUTPUT=ROOT/'output'; PROJECTS=ROOT/'projects'; CACHE=ROOT/'cache'; WORK=ROOT/'workflows'
for p in (ASSETS,OUTPUT,PROJECTS,CACHE,WORK): p.mkdir(exist_ok=True)
FPS=24; MAX_SCENES=40; MAX_BODY=45*1024*1024
TOKEN=secrets.token_urlsafe(24)
LAB=None
def production_lab():
    global LAB
    with LOCK:
        if LAB is None:
            from pro import Lab
            LAB=Lab(sys.modules[__name__])
        return LAB
JOBS={}; LOCK=threading.Lock(); RENDER_LOCK=threading.Lock()
MOTIONS={'push','pull','left','right','still'}; ENGINES={'motion','wan','ltx','custom'}
FORMATS={'vertical':(1080,1920),'wide':(1920,1080),'square':(1080,1080)}

def slug(v):
    if not isinstance(v,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',v): raise ValueError('Use a name with letters, numbers, underscores or hyphens.')
    return v

def asset(v):
    if not isinstance(v,str) or Path(v).name!=v or not re.fullmatch(r'[\w.-]+',v): raise ValueError('Invalid asset filename')
    p=ASSETS/v
    if not p.is_file(): raise ValueError(f'Asset not found: {v}')
    return p

def atomic_json(path,obj):
    t=path.with_suffix('.tmp'); t.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8'); t.replace(path)

def clean_text(v,maxlen): return str(v or '').replace('\x00','')[:maxlen]

def validate(p):
    if not isinstance(p,dict): raise ValueError('Project must be an object')
    out={'id':slug(p.get('id','film')),'title':clean_text(p.get('title','Untitled'),100),'format':p.get('format','vertical'),'quality':p.get('quality','draft'),'voice':p.get('voice','system'),'music':bool(p.get('music',True)),'captions':bool(p.get('captions',True)),'scenes':[]}
    if out['format'] not in FORMATS or out['quality'] not in ('draft','full') or out['voice'] not in ('system','kokoro','none'): raise ValueError('Invalid format, quality or voice')
    ss=p.get('scenes');
    if not isinstance(ss,list) or not 1<=len(ss)<=MAX_SCENES: raise ValueError('Add 1–40 scenes')
    for i,s in enumerate(ss):
        if not isinstance(s,dict): raise ValueError(f'Scene {i+1} must be an object')
        d=float(s.get('seconds',4)); z=float(s.get('zoom',1.18)); x=float(s.get('x',.5)); y=float(s.get('y',.5)); engine=s.get('engine','motion'); motion=s.get('motion','push'); seed=int(s.get('seed',42+i))
        if not 1<=d<=30 or not 1<=z<=3.5 or not 0<=x<=1 or not 0<=y<=1 or engine not in ENGINES or motion not in MOTIONS or not 0<=seed<=2**32-1: raise ValueError(f'Invalid scene {i+1} settings')
        a=s.get('asset',''); a=asset(a).name if a else ''
        if engine=='motion' and not a: raise ValueError(f'Scene {i+1}: choose an image or video')
        grade=s.get('grade','natural')
        if grade not in ('natural','warm','cool','film','monochrome'): raise ValueError('Invalid color grade')
        out['scenes'].append(dict(grade=grade,keep_source_audio=s.get('keep_source_audio',False) is True,name=clean_text(s.get('name',f'Scene {i+1}'),80),seconds=d,asset=a,engine=engine,motion=motion,zoom=z,x=x,y=y,prompt=clean_text(s.get('prompt'),2000),narration=clean_text(s.get('narration'),500),seed=seed))
    if sum(s['seconds'] for s in out['scenes'])>600: raise ValueError('Maximum project length is 10 minutes')
    return out

def run(args,cwd=None):
    r=subprocess.run([str(x) for x in args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1800)
    if r.returncode: raise RuntimeError(r.stderr.decode(errors='replace')[-1800:] or f'Command failed: {args[0]}')
    return r.stdout

def ff(*args,cwd=None): return run(['ffmpeg','-hide_banner','-loglevel','error','-y','-threads','2','-filter_threads','2',*args],cwd)
def probe(p): return json.loads(run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',p]))
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def request(url,data=None,timeout=30,raw=False,headers=None):
    # Only caller-defined localhost services, no cloud endpoints or redirects.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**k): raise RuntimeError('Redirect blocked')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    body=data if isinstance(data,bytes) else json.dumps(data).encode() if data is not None else None
    req=urllib.request.Request(url,body,headers or {'Content-Type':'application/json'})
    with opener.open(req,timeout=timeout) as r: b=r.read(256*1024*1024+1)
    if len(b)>256*1024*1024: raise RuntimeError('Response too large')
    return b if raw else json.loads(b)

def plan(topic,model,style,count):
    if not re.fullmatch(r'[\w.:-]{1,100}',model): raise ValueError('Invalid local Ollama model')
    if 'cloud' in model.lower(): raise ValueError('Cloud models are disabled')
    models=request('http://127.0.0.1:11434/api/tags').get('models',[])
    if not any(model in (m.get('name'),m.get('model')) and int(m.get('size',0))>10000000 and not m.get('remote_model') and not m.get('remote_host') for m in models): raise ValueError('Model is not installed locally. Use ollama pull first.')
    count=max(1,min(12,int(count)))
    schema={'type':'object','properties':{'title':{'type':'string'},'scenes':{'type':'array','minItems':count,'maxItems':count,'items':{'type':'object','properties':{'name':{'type':'string'},'prompt':{'type':'string'},'narration':{'type':'string'}},'required':['name','prompt','narration']}}},'required':['title','scenes']}
    result=request('http://127.0.0.1:11434/api/chat',{'model':model,'stream':False,'format':schema,'messages':[{'role':'system','content':'You are an original short film director. Write a cohesive storyboard with short narration (under 12 words per shot), visible actions and concrete camera directions. Do not invent documentary facts. Maintain character continuity. Return JSON.'},{'role':'user','content':f'Topic: {clean_text(topic,1000)}. Style: {clean_text(style,500)}. Exactly {count} scenes.'}],'options':{'temperature':.65}},timeout=300)
    obj=json.loads(result['message']['content']); scenes=obj['scenes']
    if not isinstance(scenes,list) or len(scenes)!=count: raise ValueError('Model returned wrong scene count')
    return {'title':clean_text(obj['title'],100),'scenes':[dict(name=clean_text(s['name'],80),prompt=clean_text(s['prompt'],2000),narration=clean_text(s['narration'],500),seconds=4,engine='motion',asset='demo.png' if (ASSETS/'demo.png').exists() else '',motion='push',zoom=1.18,x=.5,y=.5,seed=42+i) for i,s in enumerate(scenes)]}

def substitute(obj,values):
    if isinstance(obj,dict): return {k:substitute(v,values) for k,v in obj.items()}
    if isinstance(obj,list): return [substitute(v,values) for v in obj]
    if isinstance(obj,str):
        for k,v in values.items():
            token='{{'+k+'}}'
            if obj==token: return v
            obj=obj.replace(token,str(v))
    return obj

def comfy(s,job,notify):
    workflow=WORK/(s['engine']+'.json')
    if not workflow.is_file(): raise RuntimeError(f'Add workflows/{s["engine"]}.json (ComfyUI API format). See README.')
    graph=json.loads(workflow.read_text(encoding='utf-8'))
    if not isinstance(graph,dict) or not graph or any(not isinstance(n,dict) or 'class_type' not in n or 'inputs' not in n for n in graph.values()): raise ValueError('Export the ComfyUI API-format graph, not the editor workflow')
    info=request('http://127.0.0.1:8188/object_info')
    for n in graph.values():
        node=n['class_type']; meta=info.get(node)
        if not meta: raise ValueError(f'ComfyUI node missing: {node}')
        if meta.get('api_node') or 'api' in node.lower() or 'partner' in str(meta.get('category','')).lower(): raise ValueError(f'Cloud/API node rejected: {node}')
    image_name=''
    if '{{IMAGE}}' in json.dumps(graph):
        if not s['asset']: raise ValueError('This workflow requires a reference image.')
        p=asset(s['asset']); boundary=uuid.uuid4().hex; name=f'atelier-{sha(p)[:12]}{p.suffix.lower()}'
        content=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+p.read_bytes()+f'\r\n--{boundary}--\r\n'.encode()
        uploaded=request('http://127.0.0.1:8188/upload/image',content,headers={'Content-Type':f'multipart/form-data; boundary={boundary}'})
        image_name=uploaded['name']; image_name=(uploaded.get('subfolder','')+'/'+image_name).lstrip('/')
    graph=substitute(graph,{'PROMPT':s['prompt'],'IMAGE':image_name,'SEED':s['seed'],'SECONDS':s['seconds'],'FRAMES':max(9,round(min(s['seconds'],5)*16/8)*8+1),'FRAMES24':max(9,round(min(s['seconds'],5)*24/8)*8+1)})
    r=request('http://127.0.0.1:8188/prompt',{'prompt':graph,'client_id':job}); pid=r['prompt_id']
    for _ in range(1200):
        time.sleep(3); h=request('http://127.0.0.1:8188/history/'+urllib.parse.quote(pid)).get(pid)
        if not h: continue
        if h.get('status',{}).get('status_str')=='error': raise RuntimeError('ComfyUI execution failed: '+str(h['status'].get('messages'))[-1000:])
        for node in h.get('outputs',{}).values():
            for entries in node.values():
                if not isinstance(entries,list): continue
                for item in entries:
                    if not isinstance(item,dict) or not str(item.get('filename','')).lower().endswith(('.mp4','.webm','.mov','.gif')): continue
                    q=urllib.parse.urlencode({k:item.get(k,'') for k in ('filename','subfolder','type')}); data=request('http://127.0.0.1:8188/view?'+q,raw=True,timeout=180)
                    dest=CACHE/(uuid.uuid4().hex+Path(item['filename']).suffix); dest.write_bytes(data); return dest
        if h.get('status',{}).get('completed'): raise RuntimeError('Workflow returned no video. Add SaveVideo or Video Combine output.')
    raise RuntimeError('ComfyUI timed out; inspect its queue.')

def speak(text,p,engine='system'):
    system=platform.system()
    if not text.strip(): return None
    if engine=='kokoro':
        home=os.environ.get('KINORA_HOME','')
        if not home or not (Path(home)/'engine/tts.js').is_file(): raise RuntimeError('Set KINORA_HOME to your installed original Kinora directory.')
        input_file=p.with_suffix('.txt'); input_file.write_text(text,encoding='utf-8'); run(['node',ROOT/'kinora-voice.mjs',home,input_file,p,os.environ.get('KINORA_VOICE','af_heart')]); return p
    if shutil.which('espeak-ng') or shutil.which('espeak'):
        run([shutil.which('espeak-ng') or shutil.which('espeak'),'-v','en-us','-s','155','-w',p,text]); return p
    if system=='Darwin' and shutil.which('say'):
        a=p.with_suffix('.aiff'); run(['say','-r','155','-o',a,text]); ff('-i',a,p); return p
    if system=='Windows' and shutil.which('powershell'):
        script="$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile($env:ATELIER_WAV); $s.Speak($env:ATELIER_TEXT); $s.Dispose()"
        env=dict(os.environ,ATELIER_WAV=str(p),ATELIER_TEXT=text); subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command','Add-Type -AssemblyName System.Speech; '+script],env=env,check=True,timeout=90); return p
    raise RuntimeError('No system voice found. Install espeak-ng or choose no narration.')

def stamp(sec):
    ms=round(sec*1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def srt_text(scenes,durations):
    import textwrap
    lines=[]; t=0
    for s,d in zip(scenes,durations):
        txt=' '.join(s['narration'].split()); groups=textwrap.wrap(txt,width=37,break_long_words=True); chunks=['\n'.join(groups[i:i+2]) for i in range(0,len(groups),2)]
        for i,c in enumerate(chunks): lines.append(f'{len(lines)+1}\n{stamp(t+d*i/len(chunks))} --> {stamp(t+d*(i+1)/len(chunks))}\n{c}\n')
        t+=d
    return '\n'.join(lines)

def music_file(path,duration):
    rate=24000; chords=[(261.63,329.63,392),(220,261.63,329.63),(174.61,220,261.63),(196,246.94,293.66)]
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,rate,0,'NONE','not compressed')); buf=bytearray()
        for i in range(int(duration*rate)):
            t=i/rate; beat=t%1.8; chord=chords[int(t/1.8)%4]; f=chord[int(beat/.6)%3]*2; a=beat%.6
            v=.07*sum(math.sin(2*math.pi*g*t) for g in chord)/3*(.7+.3*math.sin(2*math.pi*beat/1.8))+.09*math.sin(2*math.pi*f*a)*math.exp(-7*a)*min(1,a*100)
            v*=min(1,t/.5,(duration-t)/.8); buf.extend(struct.pack('<h',int(v*32767)))
            if len(buf)>=48000: w.writeframesraw(buf); buf.clear()
        w.writeframesraw(buf)

def render(p,notify=lambda x:None,job='cli'):
    p=validate(p); w,h=FORMATS[p['format']]; w,h=(w//2,h//2) if p['quality']=='draft' else (w,h)
    out=OUTPUT/p['id']; out.mkdir(exist_ok=True); tmp=out/'work'; tmp.mkdir(exist_ok=True); durations=[]; clips=[]
    atomic_json(out/'project.json',p)
    for i,s in enumerate(p['scenes']):
        notify(f'Scene {i+1}/{len(p["scenes"])} · {s["name"]}'); audio=tmp/f'{i:02}.wav'; voice=speak(s['narration'],audio,p['voice']) if p['voice']!='none' else None
        seconds=s['seconds']; voice_d=float(probe(voice)['format']['duration']) if voice else 0; frames=math.ceil(max(seconds,voice_d+.25)*FPS); d=frames/FPS; durations.append(d)
        source=asset(s['asset']) if s['asset'] else None
        key=hashlib.sha256(json.dumps([3,s,w,h,frames,p['voice'],os.environ.get('KINORA_VOICE','af_heart') if p['voice']=='kokoro' else '',sha(source) if source else '',sha(WORK/(s['engine']+'.json')) if (WORK/(s['engine']+'.json')).is_file() else ''],sort_keys=True).encode()).hexdigest()
        clip=CACHE/(key+'.mp4'); clips.append(clip)
        if clip.exists(): continue
        if s['engine']!='motion': source=comfy(s,job,notify)
        ext=source.suffix.lower(); is_image=ext in ('.png','.jpg','.jpeg','.webp','.bmp')
        if is_image:
            z=s['zoom']; m=s['motion']; expr={'push':f'{z}+0.16*on/{frames}','pull':f'{z}+0.16*(1-on/{frames})','left':str(z),'right':str(z),'still':str(z)}[m]
            x=str(s['x']); y=str(s['y']); x=f'max(0,min(1,{x}+0.20*on/{frames}))' if m=='right' else f'max(0,min(1,{x}-0.20*on/{frames}))' if m=='left' else x
            vf=f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},zoompan=z='{expr}':x='(iw-iw/zoom)*({x})':y='(ih-ih/zoom)*({y})':d={frames}:s={w}x{h}:fps={FPS}"
            args=['-i',source]
        else:
            vf=f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration={d}' ; args=['-i',source]
        grade_filters={'natural':'','warm':',colorbalance=rs=.045:bs=-.04,eq=saturation=1.07','cool':',colorbalance=rs=-.035:bs=.045','film':',eq=contrast=1.06:saturation=.90:brightness=.018','monochrome':',hue=s=0'}
        vf+=grade_filters[s['grade']]
        fade=min(.18,d/4); vf+=f',fade=t=in:st=0:d={fade},fade=t=out:st={d-fade}:d={fade},format=yuv420p'
        args+=['-i',voice] if voice else ['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
        part=clip.with_suffix('.part.mp4')
        has_source_audio=not is_image and s['keep_source_audio'] and any(x['codec_type']=='audio' for x in probe(source)['streams'])
        if has_source_audio:
            volume='0.45' if voice else '1.0'
            mix=f'[0:a:0]aresample=48000,aformat=channel_layouts=stereo,volume={volume},apad[src];[1:a:0]aresample=48000,aformat=channel_layouts=stereo,apad[voice];[src][voice]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]'
            audio_flags=['-filter_complex',mix,'-map','[aout]']
        else: audio_flags=['-map','1:a:0','-af','aresample=48000,apad']
        try: ff(*args,'-map','0:v:0','-vf',vf,*audio_flags,'-ac','2','-t',str(d),'-c:v','libx264','-preset','veryfast','-crf','20','-threads','2','-c:a','aac','-b:a','160k',part); part.replace(clip)
        finally: part.unlink(missing_ok=True)
    notify('Assembling film, captions and publishing kit'); concat=tmp/'concat.txt'; concat.write_text(''.join(f"file '{os.path.relpath(c,tmp).replace(os.sep,'/')}'\n" for c in clips),encoding='utf-8'); joined=tmp/'joined.mp4'; ff('-f','concat','-safe','0','-i',concat,'-c','copy',joined)
    captions=out/'captions.srt'; captions.write_text(srt_text(p['scenes'],durations),encoding='utf-8'); total=sum(durations)
    args=['-i',joined]; filters=[]; final=out/'film.mp4'; part=out/'film.part.mp4'
    if p['music']:
        music=tmp/'music.wav'; music_file(music,total); args+=['-i',music]; filters+=['-filter_complex','[0:a]volume=1[a];[1:a]volume=0.45[m];[a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]','-map','0:v','-map','[aout]']
    else: filters+=['-map','0:v','-map','0:a']
    if p['captions'] and captions.stat().st_size:
        filters+=['-vf',"subtitles=captions.srt:force_style='FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H002A1826,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=32'",'-c:v','libx264','-preset','veryfast','-crf','20']
    else: filters+=['-c:v','copy']
    ff(*args,*filters,'-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(total),part,cwd=out); part.replace(final)
    ff('-ss',str(min(.8,total/2)),'-i',final,'-frames:v','1',out/'thumbnail.jpg')
    t=0; chapters=[]
    for s,d in zip(p['scenes'],durations): chapters.append(f'{int(t)//60:02}:{int(t)%60:02} {s["name"]}'); t+=d
    (out/'publish.txt').write_text(p['title']+'\n\n'+ '\n'.join(s['narration'] for s in p['scenes'])+'\n\nScene markers (review platform chapter requirements):\n'+'\n'.join(chapters)+'\n\nReview model/asset rights and AI disclosure before posting.\n',encoding='utf-8')
    info=probe(final); vs=next(s for s in info['streams'] if s['codec_type']=='video'); aud=any(s['codec_type']=='audio' for s in info['streams']); actual=float(info['format']['duration']); report={'duration':actual,'width':vs['width'],'height':vs['height'],'codec':vs['codec_name'],'audio':aud,'expected_duration':total,'passed':abs(actual-total)<.3 and (vs['width'],vs['height'])==(w,h) and aud,'note':'Technical metadata only; review face, motion, audio, subtitles and rights manually.'}; atomic_json(out/'qc.json',report)
    if not report['passed']: raise RuntimeError('Technical QC failed; see qc.json')
    return report

def start_job(p):
    p=validate(p); jid=uuid.uuid4().hex
    with LOCK:
        if any(j['status'] in ('queued','running') for j in JOBS.values()): raise ValueError('A render is already running.')
        JOBS[jid]={'status':'queued','message':'Queued','project':p['id']}
    def update(**kw):
        with LOCK: JOBS[jid].update(kw)
    def worker():
        with RENDER_LOCK:
            try:
                update(status='running'); result=render(p,lambda m:update(message=m),jid); update(status='done',message='Export complete',report=result)
            except Exception as e: update(status='error',message=str(e)[-2000:])
    threading.Thread(target=worker,daemon=True).start(); return jid

def health():
    d={k:bool(shutil.which(k)) for k in ('ffmpeg','ffprobe','node','espeak-ng','espeak')}; d['platform']=platform.system()
    for key,url in [('ollama','http://127.0.0.1:11434/api/tags'),('comfy','http://127.0.0.1:8188/system_stats')]:
        try: d[key]=bool(request(url,timeout=1))
        except Exception: d[key]=False
    d['gpu']=[]
    if shutil.which('nvidia-smi'):
        try: d['gpu']=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],timeout=3,text=True).strip().splitlines()
        except (OSError,subprocess.SubprocessError): pass
    d['workflows']=[x.stem for x in WORK.glob('*.json')]; d['kinora_home']=bool(os.environ.get('KINORA_HOME')); return d

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def reply(self,obj,status=200):
        b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
    def allowed_host(self):
        return self.headers.get('Host','').split(':')[0] in ('127.0.0.1','localhost')
    def do_GET(self):
        if not self.allowed_host(): return self.reply({'error':'Loopback only'},403)
        try:
            path=urllib.parse.unquote(urllib.parse.urlsplit(self.path).path); parts=path.strip('/').split('/')
            if path in ('/','/pro'):
                b=(ROOT/('web/pro.html' if path=='/pro' else 'web/index.html')).read_text(encoding='utf-8').replace('__ATELIER_TOKEN__',TOKEN).encode(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b); return
            if path.startswith('/api/pro/'): return self.reply(production_lab().get(path))
            if path=='/api/health': return self.reply(health())
            if path=='/api/assets': return self.reply(sorted(x.name for x in ASSETS.iterdir() if x.is_file()))
            if path=='/api/projects': return self.reply(sorted(x.stem for x in PROJECTS.glob('*.json')))
            if path=='/api/example': return self.reply(json.loads((ROOT/'examples/princess.json').read_text(encoding='utf-8')))
            if len(parts)==3 and parts[:2]==['api','project']: return self.reply(json.loads((PROJECTS/(slug(parts[2])+'.json')).read_text(encoding='utf-8')))
            if len(parts)==3 and parts[:2]==['api','job']:
                with LOCK: return self.reply(JOBS.get(parts[2],{'status':'error','message':'Job not found; server may have restarted.'}))
            if len(parts)==2 and parts[0]=='assets': f=asset(parts[1])
            elif len(parts)==3 and parts[0]=='output' and parts[2] in ('film.mp4','thumbnail.jpg','captions.srt','publish.txt','qc.json','project.json'): f=OUTPUT/slug(parts[1])/parts[2]
            else: return self.reply({'error':'Not found'},404)
            if not f.is_file(): return self.reply({'error':'File not found'},404)
            size=f.stat().st_size; lo=0; hi=size-1; status=200; m=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
            if m:
                lo=int(m[1]); hi=min(size-1,int(m[2])) if m[2] else size-1
                if lo>hi: self.send_response(416); self.send_header('Content-Range',f'bytes */{size}'); self.end_headers(); return
                status=206
            self.send_response(status); self.send_header('Content-Type',mimetypes.guess_type(f.name)[0] or 'application/octet-stream'); self.send_header('Content-Length',str(hi-lo+1)); self.send_header('Accept-Ranges','bytes'); self.send_header('X-Content-Type-Options','nosniff')
            if status==206: self.send_header('Content-Range',f'bytes {lo}-{hi}/{size}')
            self.end_headers()
            with f.open('rb') as r:
                r.seek(lo); remaining=hi-lo+1
                while remaining:
                    b=r.read(min(remaining,65536)); self.wfile.write(b); remaining-=len(b)
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception as e: self.reply({'error':str(e)},400)
    def do_POST(self):
        if not self.allowed_host(): return self.reply({'error':'Loopback only'},403)
        try:
            if self.headers.get('X-Atelier-Token')!=TOKEN: return self.reply({'error':'Invalid session token; reload the app.'},403)
            length=int(self.headers.get('Content-Length',0));
            if not 0<length<=MAX_BODY: return self.reply({'error':'Request too large'},413)
            data=json.loads(self.rfile.read(length)); path=self.path
            if path.startswith('/api/pro/'): return self.reply(production_lab().post(path,data))
            if path=='/api/save':
                p=validate(data); atomic_json(PROJECTS/(p['id']+'.json'),p); return self.reply({'ok':True})
            if path=='/api/render': return self.reply({'job':start_job(data)})
            if path=='/api/plan': return self.reply(plan(data['topic'],data.get('model','qwen2.5:3b'),data.get('style','dreamy cinematic'),data.get('count',6)))
            if path=='/api/upload':
                ext=Path(str(data['name'])).suffix.lower()
                if ext not in ('.png','.jpeg','.jpg','.webp','.mp4','.mov','.webm','.gif'): raise ValueError('Unsupported image or video type')
                b=base64.b64decode(data['data'],validate=True)
                if len(b)>30*1024*1024: raise ValueError('Maximum upload: 30 MB. Copy larger files into assets manually.')
                name=hashlib.sha256(b).hexdigest()[:20]+ext; f=ASSETS/name; f.write_bytes(b)
                try:
                    info=probe(f)
                    if not any(x['codec_type']=='video' for x in info['streams']): raise ValueError('Asset has no visual stream')
                except Exception: f.unlink(missing_ok=True); raise
                return self.reply({'name':name})
            return self.reply({'error':'Not found'},404)
        except Exception as e: self.reply({'error':str(e)[-2000:]},400)

def ensure_demo():
    if not (ASSETS/'demo.png').exists() and shutil.which('ffmpeg'):
        ff('-f','lavfi','-i','color=c=0x342745:s=720x1280','-vf','drawbox=x=85:y=100:w=550:h=1080:color=0xc6a0ad:t=4,drawbox=x=160:y=240:w=400:h=800:color=0x655275:t=fill,drawbox=x=240:y=410:w=240:h=460:color=0xdab28c:t=fill','-frames:v','1',ASSETS/'demo.png')

def main():
    ensure_demo()
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True); serve=sub.add_parser('serve'); serve.add_argument('--port',type=int,default=8765); r=sub.add_parser('render'); r.add_argument('project',type=Path); sub.add_parser('doctor'); args=parser.parse_args()
    if args.command=='doctor': print(json.dumps(health(),indent=2)); return
    if args.command=='render': print(json.dumps(render(json.loads(args.project.read_text(encoding='utf-8')),print),indent=2)); return
    production_lab()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler); print(f'Kinora Atelier: http://127.0.0.1:{args.port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__': main()
