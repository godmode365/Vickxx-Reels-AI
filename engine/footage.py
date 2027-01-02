import os,re,time,requests
from pathlib import Path
TERMS={'காலை':'morning sunrise','காலையில்':'morning sunrise','வெளிச்சம்':'sunlight window','சூரியன்':'sunrise sunlight','சூரியஒளி':'sunlight window','தூக்கம்':'sleeping bed','தூங்க':'sleeping bed','போன்':'smartphone phone','மொபைல்':'smartphone phone','அலாரம்':'alarm clock','அறிவிப்பு':'phone notification alert','செய்தி':'message phone','படிப்பு':'studying desk','கல்வி':'education student classroom','மாணவர்':'student studying','புத்தகம்':'book reading','வேலை':'work office','பணம்':'money finance','வெற்றி':'success achievement celebration','சாதனை':'success achievement','தோல்வி':'failure setback','பயம்':'fear anxiety','கவலை':'stress anxiety','நண்பர்':'friends conversation','குடும்பம்':'family home','உடல்':'health fitness','மனம்':'mind thinking','உணவு':'healthy food cooking','தண்ணீர்':'drinking water','உடற்பயிற்சி':'exercise workout','நேரம்':'clock time management','இலக்கு':'goal planning','பழக்கம்':'daily habit routine','ஒழுக்கம்':'discipline focus','கவனம்':'focus concentration','சமூக':'social media smartphone','இயற்கை':'nature landscape','மழை':'rain weather','இரவு':'night bedroom','சாலை':'city street traffic','பயணம்':'travel journey','வீடு':'home interior','மருத்துவர்':'doctor healthcare','மருத்துவம்':'medical healthcare'}
def keywords(text):
    for ta,en in TERMS.items(): text=text.replace(ta,' '+en+' ')
    words=re.findall(r'[A-Za-z][A-Za-z-]{2,}',text)
    return ' '.join(dict.fromkeys(words))[:150] or 'cinematic nature landscape'
def fetch(url,path):
    for attempt in range(1,4):
        try:
            r=requests.get(url,timeout=40,stream=True); r.raise_for_status()
            with open(path,'wb') as out:
                for chunk in r.iter_content(262144):
                    if chunk: out.write(chunk)
            if Path(path).stat().st_size>12000: return True
            raise RuntimeError('downloaded clip is too small')
        except Exception as exc:
            print(f'FOOTAGE download retry {attempt}/3: {exc}',flush=True)
            try: Path(path).unlink(missing_ok=True)
            except OSError: pass
            if attempt<3: time.sleep(attempt)
    return False
def find_clip(query,path,used_ids):
    # Provider IDs, not just filenames, are tracked across the complete video.
    for attempt in range(1,4):
        try:
            key=os.getenv('PIXABAY_API_KEY','')
            if key:
                data=requests.get('https://pixabay.com/api/videos/',params={'key':key,'q':query,'per_page':30,'safesearch':'true','order':'popular'},timeout=25).json()
                for hit in data.get('hits',[]):
                    video_id='pixabay:'+str(hit.get('id',''))
                    files=hit.get('videos',{})
                    candidate=files.get('medium') or files.get('small') or files.get('large')
                    if not candidate or video_id.endswith(':') or video_id in used_ids: continue
                    if fetch(candidate['url'],path):
                        used_ids.add(video_id)
                        print(f'FOOTAGE OK — Pixabay unique clip {video_id}',flush=True)
                        return True
            key=os.getenv('PEXELS_API_KEY','')
            if key:
                data=requests.get('https://api.pexels.com/videos/search',params={'query':query,'per_page':30},headers={'Authorization':key},timeout=25).json()
                for video in data.get('videos',[]):
                    video_id='pexels:'+str(video.get('id',''))
                    if video_id.endswith(':') or video_id in used_ids: continue
                    files=sorted(video.get('video_files',[]),key=lambda item:item.get('width',0),reverse=True)
                    for candidate in files:
                        if candidate.get('link') and fetch(candidate['link'],path):
                            used_ids.add(video_id)
                            print(f'FOOTAGE OK — Pexels unique clip {video_id}',flush=True)
                            return True
        except Exception as exc:
            print(f'FOOTAGE search retry {attempt}/3: {exc}',flush=True)
        if attempt<3: time.sleep(attempt)
    print('FOOTAGE fallback: unique generated gradient for this scene',flush=True)
    return False


def image_prompt(scene, shot_index=0):
    base=keywords(scene.get("text",""))
    shot_styles=["wide establishing composition","medium cinematic documentary composition","intimate close-up detail composition","over-the-shoulder cinematic composition"]
    shot=shot_styles[shot_index % len(shot_styles)]
    return ("Cinematic photorealistic documentary still, realistic natural lighting, premium YouTube filmmaking, "
            "cohesive muted teal and warm amber color grade, shallow depth of field, composition with clear negative space, "
            "no text, no letters, no logos, no watermark. "+shot+". Scene: "+base)

_last_ai_image_request = 0.0

def download_ai_image(prompt,path,w,h):
    # Use Pollinations' documented free Classic endpoint (SANA): no Flux model
    # selector, no API key, max 768px, and at least 45s between requests per IP.
    global _last_ai_image_request
    from urllib.parse import quote
    wait=max(0.0,46.0-(time.monotonic()-_last_ai_image_request))
    if wait:
        print(f"AI IMAGE rate-limit wait: {wait:.1f}s",flush=True)
        time.sleep(wait)
    url="https://image.pollinations.ai/prompt/"+quote(prompt,safe="")
    _last_ai_image_request=time.monotonic()
    try:
        width=min(768,int(w))
        height=min(768,int(h))
        r=requests.get(url,params={"width":width,"height":height},timeout=120)
        r.raise_for_status()
        if len(r.content)<12000: raise RuntimeError("AI image response too small")
        Path(path).write_bytes(r.content)
        from PIL import Image
        with Image.open(path) as im: im.verify()
        print(f"AI IMAGE OK — Pollinations Classic SANA ({len(r.content)} bytes)",flush=True)
        return True
    except Exception as exc:
        print(f"AI IMAGE FAILED — Pollinations Classic: {exc}",flush=True)
        Path(path).unlink(missing_ok=True)
        return False

def find_stock_image(query,path):
    key=os.getenv("PIXABAY_API_KEY","")
    if key:
        try:
            data=requests.get("https://pixabay.com/api/",params={"key":key,"q":query,"image_type":"photo","safesearch":"true","per_page":20},timeout=25).json()
            for hit in data.get("hits",[]):
                url=hit.get("largeImageURL") or hit.get("webformatURL")
                if url and fetch(url,path):
                    print("STOCK IMAGE OK — Pixabay",flush=True); return True
        except Exception as exc: print(f"Pixabay image fallback: {exc}",flush=True)
    key=os.getenv("PEXELS_API_KEY","")
    if key:
        try:
            data=requests.get("https://api.pexels.com/v1/search",params={"query":query,"per_page":20},headers={"Authorization":key},timeout=25).json()
            for hit in data.get("photos",[]):
                url=hit.get("src",{}).get("large2x") or hit.get("src",{}).get("large")
                if url and fetch(url,path):
                    print("STOCK IMAGE OK — Pexels",flush=True); return True
        except Exception as exc: print(f"Pexels image fallback: {exc}",flush=True)
    return False
