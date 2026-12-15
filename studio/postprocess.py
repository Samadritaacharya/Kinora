"""Optional offline mastering, conventional scaling/interpolation (not neural super-resolution)."""
import argparse, json, math, subprocess
from pathlib import Path
import studio

def master(source, dest, scale='1080', fps=24, interpolate=False, grade='natural'):
    source=Path(source).resolve(); dest=Path(dest).resolve()
    if source==dest or dest.exists(): raise ValueError('Choose a new output filename; existing media is not overwritten')
    if not source.is_file() or dest.suffix.lower()!='.mp4': raise ValueError('Use an existing input video and MP4 output')
    if scale not in ('source','1080','2160') or fps not in (24,30,60) or grade not in ('natural','warm','cool','film','monochrome'): raise ValueError('Unsupported mastering settings')
    info=studio.probe(source); v=next(x for x in info['streams'] if x['codec_type']=='video'); w,h=v['width'],v['height']; filters=[]
    if scale!='source':
        target=int(scale); ratio=target/min(w,h); w,h=round(w*ratio/2)*2,round(h*ratio/2)*2; filters.append(f'scale={w}:{h}:flags=lanczos')
    if w*h>4096*4096: raise ValueError('Output too large; use source or 1080')
    # Motion-compensated interpolation can introduce artifacts and is CPU intensive.
    filters.append(f'minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1' if interpolate else f'fps={fps}')
    g={'natural':'','warm':'colorbalance=rs=.045:bs=-.04,eq=saturation=1.07','cool':'colorbalance=rs=-.035:bs=.045','film':'eq=contrast=1.06:saturation=.90:brightness=.018','monochrome':'hue=s=0'}[grade]
    if g: filters.append(g)
    filters.extend(['setsar=1','format=yuv420p']);dest.parent.mkdir(parents=True,exist_ok=True); part=dest.with_name(dest.stem+'.part.mp4')
    try:
        studio.ff('-i',source,'-map','0:v:0','-map','0:a:0?','-vf',','.join(filters),'-c:v','libx264','-preset','fast','-crf','18','-c:a','aac','-b:a','192k','-movflags','+faststart',part)
        q=studio.probe(part); out=next(x for x in q['streams'] if x['codec_type']=='video')
        if (out['width'],out['height'])!=(w,h): raise RuntimeError('Mastering dimension check failed')
        part.replace(dest); return {'file':str(dest),'width':w,'height':h,'fps':out['avg_frame_rate'],'duration':float(q['format']['duration']),'interpolation':'motion-compensated CPU' if interpolate else 'frame resampling','scale':'conventional Lanczos; not neural enhancement'}
    finally: part.unlink(missing_ok=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('dest');p.add_argument('--scale',choices=['source','1080','2160'],default='1080');p.add_argument('--fps',type=int,choices=[24,30,60],default=24);p.add_argument('--interpolate',action='store_true');p.add_argument('--grade',choices=['natural','warm','cool','film','monochrome'],default='natural');a=p.parse_args();print(json.dumps(master(a.source,a.dest,a.scale,a.fps,a.interpolate,a.grade),indent=2))
