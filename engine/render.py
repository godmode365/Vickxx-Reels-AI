import re,subprocess,json,random,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from footage import find_clip,keywords,image_prompt,download_ai_image,find_stock_image

def run(cmd):
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    if p.returncode: raise RuntimeError(f"Command failed: {' '.join(map(str,cmd))}\n{p.stderr[-5000:]}")
    return p
def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],text=True))
def duration(path):
    d=float(probe(path)["format"]["duration"])
    if d<=0: raise RuntimeError(f"Invalid duration {path}")
    return d
def font_pair(size):
    tamil=["/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf","/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf"]
    latin=["/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    def load(paths):
        for p in paths:
            if Path(p).exists():
                try:return ImageFont.truetype(p,size,layout_engine=ImageFont.Layout.RAQM)
                except Exception:return ImageFont.truetype(p,size)
        return ImageFont.load_default()
    return load(tamil),load(latin)

def is_tamil(c):
    return 0x0B80<=ord(c)<=0x0BFF

def mixed_width(draw,text,tf,lf):
    runs=[]
    for ch in text:
        tamil=is_tamil(ch) or (runs and runs[-1][0] and ch in "\u200c\u200d")
        if runs and runs[-1][0]==tamil:runs[-1][1]+=ch
        else:runs.append([tamil,ch])
    return sum(draw.textlength(s,font=tf if tamil else lf) for tamil,s in runs)

def draw_mixed(draw,xy,text,tf,lf,fill):
    x,y=xy
    runs=[]
    for ch in text:
        tamil=is_tamil(ch) or (runs and runs[-1][0] and ch in "\u200c\u200d")
        if runs and runs[-1][0]==tamil:runs[-1][1]+=ch
        else:runs.append([tamil,ch])
    for tamil,s in runs:
        font=tf if tamil else lf
        draw.text((x,y),s,font=font,fill=fill,stroke_width=2,stroke_fill=(0,0,0,150))
        x+=draw.textlength(s,font=font)

def make_overlay(title,path,w,h,subtitle=""):
    im=Image.new("RGBA",(w,h),(0,0,0,0))
    d=ImageDraw.Draw(im)
    words=re.sub(r"\s+"," ",title).strip().split() or ["Scene"]
    words=words[:14]
    size=max(26,int(w*.064))
    max_width=w*.82
    while size>22:
        tf,lf=font_pair(size)
        lines=[]
        current=""
        for word in words:
            trial=(current+" "+word).strip()
            if current and mixed_width(d,trial,tf,lf)>max_width:
                lines.append(current)
                current=word
            else:
                current=trial
        if current:lines.append(current)
        if all(mixed_width(d,line,tf,lf)<=max_width for line in lines):
            break
        size-=2
    lineh=int(size*1.3)
    total=lineh*len(lines)
    y=max(int(h*.18),int(h*.42-total/2))
    for line in lines:
        words_in_line=line.split()
        emphasis={"focus","phone","notification","discipline","control","30","minutes","sleep","rule","first","second","third","கவனம்","ஒழுக்கம்","நேரம்","தூக்கம்","போன்","அறிவிப்பு"}
        widths=[mixed_width(d,word,tf,lf) for word in words_in_line]
        total_width=sum(widths)+max(0,len(words_in_line)-1)*mixed_width(d," ",tf,lf)
        x=(w-total_width)/2
        for word,word_width in zip(words_in_line,widths):
            important=word.strip(".,!?;:").lower() in emphasis
            draw_mixed(d,(x,y),word,tf,lf,(255,205,80,255) if important else (255,255,255,255))
            x+=word_width+mixed_width(d," ",tf,lf)
        y+=lineh
    if subtitle:
        sf=max(20,size//3)
        st,sl=font_pair(sf)
        caption=re.sub(r"\s+"," ",subtitle).strip()
        if mixed_width(d,caption,st,sl)>w*.82:
            while len(caption)>12 and mixed_width(d,caption,st,sl)>w*.82:
                caption=caption[:-1]
        draw_mixed(d,(w*.09,h*.72),caption,st,sl,(255,255,255,235))
    im.save(path)

def director(scene):
    text=scene.get("text","").lower();title=scene.get("title","")
    if any(k in text for k in ["warning","danger","ஆபத்து","அபாயம்","கவனம்"]):return "warning"
    if any(k in text for k in ["success","goal","வெற்றி","சாதனை"]):return "success"
    if "?" in text or "?" in title:return "question"
    if any(k in text for k in ["காலை","morning","sunlight","சூரிய"]):return "morning"
    if any(k in text for k in ["phone","notification","instagram","whatsapp","போன்"]):return "phone"
    if any(k in text for k in ["step","method","முதலாவது","இரண்டாவது","மூன்றாவது","நான்காவது"]):return "rule"
    return "neutral"
def make_background(scene,index,shot_index,w,h,mode,used,ai_cache):
    image=Path(f"work/scene-{index:02d}-shot-{shot_index:02d}.jpg")
    prompt=image_prompt(scene,shot_index)
    clip=Path(f"work/clip-{index:02d}-shot-{shot_index:02d}.mp4")
    if mode in {"video","mix"}:
        if find_clip(scene.get("text",""),clip,used):
            print(f"SCENE {index} SHOT {shot_index+1}: VIDEO — semantic match accepted",flush=True)
            return ("video",clip)
        if mode=="video":
            raise RuntimeError(f"VIDEO MODE: no relevant unique clip for scene {index}")
    if mode not in {"mix","ai_image"}:
        raise RuntimeError(f"Unsupported background mode: {mode}")
    if not download_ai_image(prompt,image,w,h):
        raise RuntimeError(f"AI IMAGE FAILED for scene {index}; refusing static or unrelated fallback")
    reason="no semantically relevant unique video found" if mode=="mix" else "AI Image mode selected"
    print(f"SCENE {index} SHOT {shot_index+1}: AI IMAGE — {reason}",flush=True)
    return ("image",image)


def make_title_card(title,path,w,h,seconds=1.65):
    overlay=Path(str(path)+".png")
    make_overlay(title,overlay,w,h)
    run(["ffmpeg","-y","-f","lavfi","-i",f"color=c=black:s={w}x{h}:r=25",
         "-loop","1","-i",str(overlay),"-f","lavfi","-i","anullsrc=r=48000:cl=stereo",
         "-t",str(seconds),"-filter_complex",
         "[1:v]scale=w='iw*(0.78+0.22*min(t/0.38,1))':h='ih*(0.78+0.22*min(t/0.38,1))':eval=frame[pop];[0:v][pop]overlay=x='(W-w)/2':y='(H-h)/2',drawbox=x=0:y=0:w=iw:h=ih:color=white@0.025:t=fill:enable='lt(mod(t,0.9),0.45)',format=yuv420p[v]",
         "-map","[v]","-map","2:a:0","-shortest","-c:v","libx264","-preset","veryfast",
         "-c:a","aac","-b:a","96k","-ar","48000","-ac","2",str(path)])


def render(scenes,youtube,out,background_mode="mix"):
    w,h=(1920,1080) if youtube else (1080,1920)
    Path("work").mkdir(exist_ok=True)
    used=set()
    ai_cache={}
    parts=[]
    for i,scene in enumerate(scenes,1):
        audio=Path(f"work/voice-{i:02d}.mp3")
        if not audio.exists() or audio.stat().st_size<800:
            raise RuntimeError(f"TTS missing for scene {i}")
        seconds=duration(audio)
        shot_count=max(1,int((seconds+6.999)//7))
        shot_duration=seconds/shot_count
        shot_parts=[]
        effect=director(scene)
        for shot in range(shot_count):
            kind,source=make_background(scene,i,shot,w,h,background_mode,used,ai_cache)
            visual=Path(f"work/visual-{i:02d}-shot-{shot+1:02d}.mp4")
            frames=max(1,int(shot_duration*25))
            if kind=="image":
                run(["ffmpeg","-y","-loop","1","-i",str(source),"-t",str(shot_duration),"-vf",
                     f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},zoompan=z='min(zoom+0.00055,1.16)':d={frames}:s={w}x{h}:fps=25,eq=brightness=-0.10:saturation=0.88,format=yuv420p",
                     "-an","-c:v","libx264","-preset","veryfast",str(visual)])
            elif kind=="video":
                run(["ffmpeg","-y","-stream_loop","-1","-i",str(source),"-t",str(shot_duration),"-vf",
                     f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=25,zoompan=z='min(zoom+0.0002,1.08)':d=1:s={w}x{h}:fps=25,eq=brightness=-0.12:saturation=0.9,format=yuv420p",
                     "-an","-c:v","libx264","-preset","veryfast",str(visual)])
            else:
                run(["ffmpeg","-y","-f","lavfi","-i",f"color=c=0x263044:s={w}x{h}:r=25","-t",str(shot_duration),
                     "-vf","format=yuv420p","-an","-c:v","libx264","-preset","ultrafast",str(visual)])
            shot_parts.append(visual)
            print(f"VISUAL OK — scene {i}/{len(scenes)} shot {shot+1}/{shot_count} ({kind})",flush=True)
        shot_manifest=Path(f"work/scene-{i:02d}-shots.txt")
        shot_manifest.write_text("".join(f"file '{p.resolve()}'\n" for p in shot_parts),encoding="utf-8")
        scene_visual=Path(f"work/scene-visual-{i:02d}.mp4")
        run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(shot_manifest),"-an","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(scene_visual)])
        overlay=Path(f"work/overlay-{i:02d}.png")
        make_overlay(scene["title"],overlay,w,h)
        title_card=None
        scene_text=scene.get("text","").lower()
        method_start=bool(re.search(r"\\b(first|second|third|fourth|fifth)\\s+(rule|step|method|tip)\\b|\\b(step|method|rule)\\s*\\d+",scene_text)) or any(k in scene_text for k in ["முதல் விதி","இரண்டாவது விதி","மூன்றாவது விதி","முதலாவது","இரண்டாவது","மூன்றாவது"])
        important_point=any(k in scene_text for k in ["important","remember","key point","முக்கியம்","கவனம்"])
        if scene.get("kind") in {"intro","method","important","ending"} or method_start or important_point:
            title_card=Path(f"work/title-card-{i:02d}.mp4")
            make_title_card(scene["title"],title_card,w,h)
            print(f"TITLE CARD OK — {scene.get('kind','point')}: {scene['title']}",flush=True)
        accent={"warning":"0x7b2525","success":"0x6d5a20","question":"0x263d65","morning":"0x78552a","phone":"0x243d58","rule":"0x35415c","neutral":"0x263044"}[effect]
        finished=Path(f"work/final-scene-{i:02d}.mp4")
        run(["ffmpeg","-y","-i",str(scene_visual),"-i",str(overlay),"-i",str(audio),"-filter_complex",
             f"[0:v]drawbox=x=0:y=0:w=iw:h=ih:color={accent}@0.08:t=fill[base];[base][1:v]overlay=x='(W-w)/2':y='(H-h)/2+12-12*min(t/0.35,1)':enable='lt(t,3.2)',fade=t=in:st=0:d=0.35:alpha=0,format=yuv420p[v]",
             "-map","[v]","-map","2:a:0","-t",str(seconds),"-c:v","libx264","-preset","veryfast",
             "-c:a","aac","-b:a","160k","-ar","48000","-ac","2","-shortest",str(finished)])
        if title_card:
            joined=Path(f"work/scene-with-card-{i:02d}.mp4")
            join_list=Path(f"work/scene-with-card-{i:02d}.txt")
            join_list.write_text(f"file '{title_card.resolve()}'\nfile '{finished.resolve()}'\n",encoding="utf-8")
            run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(join_list),"-c","copy",str(joined)])
            parts.append(joined)
        else:
            parts.append(finished)
        print(f"DIRECTOR OK — scene {i}/{len(scenes)} style={effect} shots={shot_count}",flush=True)
    Path("work/background-manifest.json").write_text(json.dumps({"background_mode":background_mode,"scene_count":len(scenes),"title_cards":[s.get("title") for s in scenes if s.get("kind") in {"intro","method","important","ending"}]},ensure_ascii=False,indent=2),encoding="utf-8")
    manifest=Path("work/all-scenes.txt")
    manifest.write_text("".join(f"file '{p.resolve()}'\n" for p in parts),encoding="utf-8")
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(manifest),"-map","0:v:0","-map","0:a:0",
         "-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",out])
    probe_data=probe(out)
    aud=[s for s in probe_data["streams"] if s.get("codec_type")=="audio"]
    if not aud:raise RuntimeError("Final MP4 missing narration audio")
    p=subprocess.run(["ffmpeg","-hide_banner","-i",str(out),"-vn","-af","volumedetect","-f","null","-"],capture_output=True,text=True)
    m=re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?) dB",p.stderr)
    if not m or float(m.group(1))<=-55:raise RuntimeError("Final narration is missing or silent")
    print(f"AUDIO CHECK OK — {aud[0].get('codec_name')} mean {m.group(1)} dB",flush=True)
    print("AUTO DIRECTOR RENDER OK",flush=True)
