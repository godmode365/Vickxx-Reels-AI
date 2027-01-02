import re
METHOD = re.compile(r"^(?:(?:method|step|tip)\s*(?:no\.?\s*)?\d+|\d+[.)])\s*[:.)-]?\s*(.+)?$", re.I)
TAG_INTRO = re.compile(r"^\s*\[INTRO\]\s*(.*)$", re.I)
TAG_METHOD = re.compile(r"^\s*\[METHOD\s*\d*\s*:?\s*([^]]*)\]\s*(.*)$", re.I)
def first_sentence(text):
    bits=re.split(r"(?<=[.!?。])\s+",text.strip(),maxsplit=1); return bits[0].strip() if bits else text.strip()
def short_title(text,words=7):
    clean=re.sub(r"\s+"," ",text).strip(); return " ".join(clean.split()[:words]).rstrip(".,!?;:") or "Scene"
def split_script(raw,topic="Your Topic"):
    raw=(raw or "").replace("\r\n","\n").replace("\r","\n").strip()
    if not raw: raise ValueError("Script is empty.")
    tagged=bool(re.search(r"^\s*\[(?:INTRO|METHOD\s*\d*)",raw,re.I|re.M))
    paragraphs=[p.strip() for p in re.split(r"\n\s*\n+",raw) if p.strip()]
    scenes=[]
    if tagged:
        for para in paragraphs:
            intro=TAG_INTRO.match(para); method=TAG_METHOD.match(para)
            if intro:
                body=intro.group(1).strip() or para; scenes.append({"kind":"intro","title":short_title(body),"text":body})
            elif method:
                body=(method.group(2) or method.group(1) or para).strip(); scenes.append({"kind":"method","title":(method.group(1) or first_sentence(body)).strip() or short_title(body),"text":body})
            else: scenes.append({"kind":"normal","title":short_title(para),"text":para})
    else:
        for i,para in enumerate(paragraphs):
            if i==0: scenes.append({"kind":"intro","title":short_title(topic+" — "+para,8),"text":para}); continue
            lines=[x.strip() for x in para.splitlines() if x.strip()]
            if re.match(r"^(?:method|step|tip)\s+\d+\b",para,re.I) or re.match(r"^\d+[.)]\s+",para):
                title=first_sentence(lines[0]); scenes.append({"kind":"method","title":title,"text":para})
            else: scenes.append({"kind":"normal","title":short_title(para),"text":para})
    if len(scenes)>1: scenes[-1]["kind"]="ending"
    return scenes
