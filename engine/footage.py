import os,re,time,requests
from pathlib import Path
TERMS={'காலை':'morning sunrise','வெளிச்சம்':'sunlight window','தூக்கம்':'sleeping bed','போன்':'phone alarm','அலாரம்':'alarm clock','படிப்பு':'studying desk','வெற்றி':'success achievement'}
def keywords(text):
 for ta,en in TERMS.items(): text=text.replace(ta,' '+en+' ')
 w=re.findall(r'[A-Za-z][A-Za-z-]{2,}',text); return ' '.join(dict.fromkeys(w))[:150] or 'cinematic nature landscape'
def fetch(url,path):
 for i in range(3):
  try:
   r=requests.get(url,timeout=35,stream=True); r.raise_for_status()
   with open(path,'wb') as f:
    for c in r.iter_content(262144):
     if c:f.write(c)
   if Path(path).stat().st_size>12000:return True
  except Exception as e: print(f'FOOTAGE download retry {i+1}/3: {e}',flush=True)
  time.sleep(i+1)
 return False
def find_clip(query,path):
 for i in range(3):
  try:
   key=os.getenv('PIXABAY_API_KEY','')
   if key:
    j=requests.get('https://pixabay.com/api/videos/',params={'key':key,'q':query,'per_page':8,'safesearch':'true'},timeout=20).json()
    for h in j.get('hits',[]):
     v=h.get('videos',{}); f=v.get('medium') or v.get('small') or v.get('large')
     if f and fetch(f['url'],path):return True
   key=os.getenv('PEXELS_API_KEY','')
   if key:
    j=requests.get('https://api.pexels.com/videos/search',params={'query':query,'per_page':8},headers={'Authorization':key},timeout=20).json()
    for v in j.get('videos',[]):
     fs=sorted(v.get('video_files',[]),key=lambda x:x.get('width',0),reverse=True)
     if fs and fetch(fs[0]['link'],path):return True
  except Exception as e: print(f'FOOTAGE search retry {i+1}/3: {e}',flush=True)
  time.sleep(i+1)
 print('FOOTAGE fallback: gradient background',flush=True);return False
