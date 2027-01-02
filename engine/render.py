import re,subprocess,textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from footage import find_clip,keywords

def run(cmd):
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    if p.returncode:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(map(str,cmd))}\\n{p.stderr[-5000:]}")
    return p

def duration(path):
    value=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(path)],text=True).strip()
    d=float(value)
    if d<=0: raise RuntimeError(f"Invalid duration for {path}")
    return d

def font_pair(size):
    tamil_candidates=[
        "/usr/share/fonts/truetype/noto/NotoSansTamil-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTamilUI-Bold.ttf",
    ]
    latin_candidates=[
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    def load(candidates):
        for p in candidates:
            if Path(p).exists(): return ImageFont.truetype(p,size)
        return ImageFont.load_default()
    return load(tamil_candidates),load(latin_candidates)

def is_tamil(ch):
    n=ord(ch)
    return 0x0B80<=n<=0x0BFF

def draw_mixed(draw,xy,text,tamil_font,latin_font,fill):
    x,y=xy
    # Keep Tamil combining marks with their base by grouping contiguous script runs.
    runs=[]
    for ch in text:
        tamil=is_tamil(ch) or (runs and runs[-1][0] and ch in "\u200c\u200d")
        if runs and runs[-1][0]==tamil: runs[-1][1]+=ch
        else: runs.append([tamil,ch])
    for tamil,run in runs:
        font=tamil_font if tamil else latin_font
        draw.text((x,y),run,font=font,fill=fill,stroke_width=0)
        x+=draw.textlength(run,font=font)
    return x

def make_card(title,path,w,h):
    im=Image.new("RGB",(w,h),(8,9,18)); draw=ImageDraw.Draw(im)
    size=max(34,w//22); tamil_font,latin_font=font_pair(size)
    words=re.sub(r"\\s+"," ",title).strip().split()[:8]
    # Wrap at 4 words per line (maximum 8 words total).
    lines=[" ".join(words[i:i+4]) for i in range(0,len(words),4)] or ["Scene"]
    line_h=size+24; y=(h-len(lines)*line_h)//2
    for line in lines:
        # Measure mixed-script runs with the same font fallback used for drawing.
        width=0
        for match in re.finditer(r"[\\u0B80-\\u0BFF\\u200c\\u200d]+|[^\\u0B80-\\u0BFF]+",line):
            font=tamil_font if any(is_tamil(c) for c in match.group()) else latin_font
            width+=draw.textlength(match.group(),font=font)
        draw_mixed(draw,((w-width)/2,y),line,tamil_font,latin_font,"white")
        y+=line_h
    im.save(path)

def make_title_video(title,path,w,h):
    image=Path(path).with_suffix(".png"); make_card(title,image,w,h)
    # Give title cards a silent AAC track so every concat input has identical streams.
    run(["ffmpeg","-y","-loop","1","-i",str(image),"-f","lavfi","-i","anullsrc=channel_layout=stereo:sample_rate=48000","-t","2","-r","25","-vf",f"scale={w}:{h},format=yuv420p","-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","ultrafast","-c:a","aac","-b:a","128k","-shortest",str(path)])

def audio_check(path):
    probe=json_probe(path)
    audios=[s for s in probe.get("streams",[]) if s.get("codec_type")=="audio"]
    if not audios: raise RuntimeError("AUDIO VALIDATION FAILED: final MP4 has no audio stream")
    p=subprocess.run(["ffmpeg","-hide_banner","-i",str(path),"-vn","-af","volumedetect","-f","null","-"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    match=re.search(r"mean_volume:\\s*(-?\\d+(?:\\.\\d+)?) dB",p.stderr)
    if not match: raise RuntimeError("AUDIO VALIDATION FAILED: volumedetect could not measure audio")
    mean=float(match.group(1))
    print(f"AUDIO CHECK OK — stream={audios[0].get('codec_name')} mean_volume={mean:.1f} dB",flush=True)
    if mean<=-55: raise RuntimeError(f"AUDIO VALIDATION FAILED: narration is silent (mean volume {mean:.1f} dB)")

def json_probe(path):
    import json
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],text=True))

def render(scenes,youtube,out):
    w,h=(1920,1080) if youtube else (1080,1920)
    Path("work").mkdir(exist_ok=True)
    parts=[]
    used_footage_ids=set()
    for i,scene in enumerate(scenes,1):
        audio=Path(f"work/voice-{i:02d}.mp3")
        if not audio.exists() or audio.stat().st_size<800: raise RuntimeError(f"TTS audio missing/empty for scene {i}")
        seconds=duration(audio)
        clip=Path(f"work/clip-{i:02d}.mp4")
        has=find_clip(keywords(scene["text"]),clip,used_footage_ids)
        title=Path(f"work/title-{i:02d}.mp4")
        make_title_video(scene["title"],title,w,h)
        bg=Path(f"work/bg-{i:02d}.mp4")
        if has:
            run(["ffmpeg","-y","-stream_loop","-1","-i",str(clip),"-t",str(seconds),"-an","-vf",f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=25","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(bg)])
        else:
            run(["ffmpeg","-y","-f","lavfi","-i",f"color=c=0x20243a:s={w}x{h}:r=25","-t",str(seconds),"-an","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(bg)])
        voiced=Path(f"work/voiced-{i:02d}.mp4")
        run(["ffmpeg","-y","-i",str(bg),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-t",str(seconds),"-c:v","copy","-c:a","aac","-b:a","160k","-ar","48000","-ac","2","-shortest",str(voiced)])
        segment=Path(f"work/segment-{i:02d}.mp4")
        manifest=Path(f"work/scene-list-{i:02d}.txt")
        manifest.write_text(f"file '{title.resolve()}'\\nfile '{voiced.resolve()}'\\n",encoding="utf-8")
        run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(manifest),"-c","copy",str(segment)])
        parts.append(segment)
        print(f"RENDER OK — scene {i}/{len(scenes)}; narration {seconds:.2f}s",flush=True)
    manifest=Path("work/all-scenes.txt")
    manifest.write_text("".join(f"file '{p.resolve()}'\\n" for p in parts),encoding="utf-8")
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(manifest),"-map","0:v:0","-map","0:a:0","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-ac","2","-movflags","+faststart",out])
    audio_check(out)
    print("RENDER OK — video and narration muxed",flush=True)
