import os,re,time,requests
from pathlib import Path
TERMS={'காலை':'morning sunrise wake','காலையில்':'morning sunrise wake','எழுந்த':'wake morning bed','தூக்கம்':'sleep bed','தூங்க':'sleep bed','போன்':'smartphone phone mobile','phone':'smartphone mobile','மொபைல்':'smartphone mobile','அறிவிப்பு':'phone notification alert','notification':'phone notification alert','நேரம்':'clock time','பழக்கம்':'daily habit routine','ஒழுக்கம்':'discipline focus','கவனம்':'focus concentration','இரவு':'night bedroom','வீடு':'home interior','சமூக':'social media smartphone'}
STOP={'the','and','for','with','from','this','that','your','you','are','into','how','what','when','first','second','third','rule','scene','wide','medium','close','shot','cinematic'}
def keywords(text):
 s=text.lower()
 for ta,en in TERMS.items():s=s.replace(ta,' '+en+' ')
 return ' '.join(dict.fromkeys(w for w in re.findall(r'[a-z][a-z-]{2,}',s) if w not in STOP))[:180] or 'daily life documentary'
def _tokens(text):return set(re.findall(r'[a-z][a-z-]{2,}',(text or '').lower()))-STOP
def relevance(scene_text,metadata):
 wanted=_tokens(keywords(scene_text));actual=_tokens(metadata);overlap=sorted(wanted&actual)
 score=len(overlap)/max(1,min(5,len(wanted)))
 phrases=[p for p in ('smartphone','phone','notification','morning','sleep','focus','discipline','wake') if p in wanted and p in actual]
 if phrases:score=max(score,.62+.08*min(2,len(phrases)))
 return min(1.,score),overlap
def fetch(url,path):
 for attempt in range(1,4):
  try:
   r=requests.get(url,timeout=40,stream=True);r.raise_for_status()
   with open(path,'wb') as out:
    for chunk in r.iter_content(262144):
     if chunk:out.write(chunk)
   if Path(path).stat().st_size>12000:return True
   raise RuntimeError('clip too small')
  except Exception as exc:
   print(f'FOOTAGE download retry {attempt}/3: {exc}',flush=True);Path(path).unlink(missing_ok=True)
   if attempt<3:time.sleep(attempt)
 return False
def find_clip(scene_text,path,used_ids):
 query=keywords(scene_text);candidates=[]
 try:
  key=os.getenv('PIXABAY_API_KEY','')
  if key:
   data=requests.get('https://pixabay.com/api/videos/',params={'key':key,'q':query,'per_page':40,'safesearch':'true','order':'popular'},timeout=25).json()
   for hit in data.get('hits',[]):
    vid='pixabay:'+str(hit.get('id',''));score,overlap=relevance(scene_text,str(hit.get('tags','')))
    files=hit.get('videos',{});candidate=files.get('medium') or files.get('small') or files.get('large')
    if candidate and vid!='pixabay:' and vid not in used_ids:candidates.append((score,vid,candidate.get('url'),overlap,'Pixabay'))
  key=os.getenv('PEXELS_API_KEY','')
  if key:
   data=requests.get('https://api.pexels.com/videos/search',params={'query':query,'per_page':40},headers={'Authorization':key},timeout=25).json()
   for hit in data.get('videos',[]):
    vid='pexels:'+str(hit.get('id',''));meta=str(hit.get('url',''))+' '+str(hit.get('user',{}).get('name',''))
    score,overlap=relevance(scene_text,meta);files=sorted(hit.get('video_files',[]),key=lambda x:x.get('width',0),reverse=True)
    url=next((x.get('link') for x in files if x.get('link')),None)
    if url and vid!='pexels:' and vid not in used_ids:candidates.append((score,vid,url,overlap,'Pexels'))
 except Exception as exc:print(f'FOOTAGE search error: {exc}',flush=True)
 for score,vid,url,overlap,provider in sorted(candidates,key=lambda x:x[0],reverse=True):
  if score<.34 or len(overlap)<2:
   print(f'FOOTAGE REJECT — {provider} {vid} relevance={score:.2f} overlap={overlap}',flush=True);continue
  if fetch(url,path):
   used_ids.add(vid);print(f'FOOTAGE ACCEPT — {provider} {vid} relevance={score:.2f} matched={overlap}',flush=True);return True
 print(f'FOOTAGE REJECTED ALL — no relevant unique clip: {query}',flush=True);return False
def image_prompt(scene,shot_index=0):
 base=keywords(scene.get('text',''));styles=['wide establishing','medium documentary','intimate close-up','over-the-shoulder']
 return 'Photorealistic cinematic documentary, natural lighting, premium YouTube visual, muted teal and warm amber grade, no text or logos. '+styles[shot_index%4]+'. Scene: '+base
_last_ai_image_request=0.0
def download_ai_image(prompt,path,w,h):
 global _last_ai_image_request
 from urllib.parse import quote
 wait=max(0.,46.-(time.monotonic()-_last_ai_image_request))
 if wait:print(f'AI IMAGE rate-limit wait: {wait:.1f}s',flush=True);time.sleep(wait)
 _last_ai_image_request=time.monotonic()
 try:
  r=requests.get('https://image.pollinations.ai/prompt/'+quote(prompt,safe=''),params={'width':min(768,int(w)),'height':min(768,int(h))},timeout=150);r.raise_for_status()
  if len(r.content)<12000:raise RuntimeError('AI image too small')
  Path(path).write_bytes(r.content)
  from PIL import Image
  with Image.open(path) as im:im.verify()
  print(f'AI IMAGE OK — {len(r.content)} bytes',flush=True);return True
 except Exception as exc:
  print(f'AI IMAGE FAILED — {exc}',flush=True);Path(path).unlink(missing_ok=True);return False
def find_stock_image(query,path):return False
