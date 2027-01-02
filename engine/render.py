import subprocess,textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from footage import find_clip,keywords
def run(c): subprocess.run(c,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def dur(p): return max(1,float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(p)],text=True).strip()))
def make_card(t,p,w,h):
 im=Image.new('RGB',(w,h),(8,9,18));d=ImageDraw.Draw(im)
 try:f=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf',max(34,w//22))
 except:f=ImageFont.load_default()
 lines=textwrap.wrap(t,26 if w>1000 else 18)[:4];y=h//2-len(lines)*f.size//2
 for line in lines:
  b=d.textbbox((0,0),line,font=f);d.text(((w-(b[2]-b[0]))//2,y),line,font=f,fill='white');y+=f.size+18
 im.save(p)
def render(scenes,youtube,out):
 w,h=(1920,1080) if youtube else (1080,1920);Path('work').mkdir(exist_ok=True); parts=[]
 for i,s in enumerate(scenes,1):
  au=Path(f'work/voice-{i:02d}.mp3'); seconds=dur(au);clip=Path(f'work/clip-{i:02d}.mp4');has=find_clip(keywords(s['text']),clip)
  title=Path(f'work/card-{i:02d}.png');make_card(s['title'],title,w,h);tv=Path(f'work/title-{i:02d}.mp4')
  run(['ffmpeg','-y','-loop','1','-i',str(title),'-t','2','-r','25','-vf',f'scale={w}:{h},format=yuv420p','-an','-c:v','libx264','-preset','ultrafast',str(tv)])
  bg=Path(f'work/bg-{i:02d}.mp4')
  if has: run(['ffmpeg','-y','-stream_loop','-1','-i',str(clip),'-t',str(seconds),'-an','-vf',f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=25','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p',str(bg)])
  else: run(['ffmpeg','-y','-f','lavfi','-i',f'color=c=0x20243a:s={w}x{h}:r=25','-t',str(seconds),'-an','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p',str(bg)])
  voiced=Path(f'work/voiced-{i:02d}.mp4');run(['ffmpeg','-y','-i',str(bg),'-i',str(au),'-map','0:v','-map','1:a','-t',str(seconds),'-c:v','copy','-c:a','aac','-shortest',str(voiced)])
  seg=Path(f'work/segment-{i:02d}.mp4');lst=Path(f'work/list-{i:02d}.txt');lst.write_text(f"file '{tv.resolve()}'\\nfile '{voiced.resolve()}'\\n")
  run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(lst),'-c','copy',str(seg)]);parts.append(seg);print(f'RENDER scene {i}/{len(scenes)} OK',flush=True)
 lst=Path('work/concat.txt');lst.write_text(''.join(f"file '{p.resolve()}'\\n" for p in parts));run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(lst),'-c','copy','-movflags','+faststart',out]);print('RENDER OK',flush=True)
