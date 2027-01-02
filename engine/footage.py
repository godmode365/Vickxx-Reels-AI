import os,re,time,requests
from pathlib import Path
TERMS={'காலை':'morning sunrise','வெளிச்சம்':'sunlight window','தூக்கம்':'sleeping bed','போன்':'phone alarm','அலாரம்':'alarm clock','படிப்பு':'studying desk','வெற்றி':'success achievement'}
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
                    if not candidate or not video_id.endswith(':') or video_id in used_ids: continue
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
