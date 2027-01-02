import asyncio,re,time
from pathlib import Path
import edge_tts

WORDS={
"notification":"நோட்டிஃபிகேஷன்","notifications":"நோட்டிஃபிகேஷன்ஸ்",
"instagram":"இன்ஸ்டாகிராம்","youtube":"யூடியூப்","whatsapp":"வாட்ஸ்அப்",
"app":"ஆப்","apps":"ஆப்ஸ்","control":"கண்ட்ரோல்","design":"டிசைன்",
"charge":"சார்ஜ்","call":"கால்","off":"ஆஃப்","time pass":"டைம் பாஸ்",
"phone":"போன்","alarm":"அலாரம்","method":"மெத்தட்","methods":"மெத்தட்ஸ்",
"next day":"நெக்ஸ்ட் டே","simple":"சிம்பிள்","easy":"ஈஸி","try":"ட்ரை",
"goal":"கோல்","plan":"பிளான்","brain":"பிரைன்","morning":"மார்னிங்",
"sunlight":"சன்லைட்","signal":"சிக்னல்","snooze":"ஸ்னூஸ்","focus":"ஃபோகஸ்",
"step":"ஸ்டெப்","steps":"ஸ்டெப்ஸ்","video":"வீடியோ","time":"டைம்",
"daily":"டெய்லி","success":"சக்சஸ்","study":"ஸ்டடி","phone addiction":"போன் அடிக்ஷன்",
"important":"இம்பார்ட்டன்ட்","attention":"அட்டென்ஷன்","message":"மெசேஜ்",
"messages":"மெசேஜஸ்","internet":"இன்டர்நெட்","screen":"ஸ்கிரீன்",
"scroll":"ஸ்க்ரோல்","scrolling":"ஸ்க்ரோலிங்","habit":"ஹேபிட்",
"habits":"ஹேபிட்ஸ்","motivation":"மோட்டிவேஷன்","discipline":"டிஸிப்ளின்",
"success":"சக்சஸ்","failure":"ஃபெயிலியர்","start":"ஸ்டார்ட்","stop":"ஸ்டாப்",
"morning routine":"மார்னிங் ரூட்டீன்","notification sound":"நோட்டிஃபிகேஷன் சவுண்ட்",
"instagram reels":"இன்ஸ்டாகிராம் ரீல்ஸ்","youtube shorts":"யூடியூப் ஷார்ட்ஸ்"
}
CONS={"ch":"ச்","sh":"ஷ்","th":"த்","dh":"த்","ph":"ஃப்","kh":"க்","ng":"ங்","ny":"ஞ்","k":"க்","g":"க்","s":"ஸ்","j":"ஜ்","t":"ட்","d":"ட்","n":"ன்","m":"ம்","p":"ப்","b":"ப்","r":"ர்","l":"ல்","v":"வ்","w":"வ்","y":"ய்","h":"ஹ்","f":"ஃப்","z":"ஸ்","c":"க்","q":"க்","x":"க்ஸ்"}
VOWELS={"aa":"ஆ","ee":"ஈ","oo":"ஊ","ai":"ஐ","au":"ஔ","a":"அ","i":"இ","u":"உ","e":"எ","o":"ஒ"}
def transliterate_word(word):
    low=word.lower()
    if low in WORDS:return WORDS[low]
    out=[];i=0;keys=sorted([*CONS,*VOWELS],key=len,reverse=True)
    while i<len(low):
        key=next((k for k in keys if low.startswith(k,i)),None)
        if key:out.append(CONS.get(key,VOWELS.get(key,"")));i+=len(key)
        else:i+=1
    return "".join(out) or word
def tamil_phonetic(text):
    for word in sorted(WORDS,key=len,reverse=True):
        text=re.sub(r"(?i)\\b"+re.escape(word)+r"\\b",WORDS[word],text)
    return re.sub(r"\\b[A-Za-z][A-Za-z'-]*\\b",lambda m:transliterate_word(m.group(0)),text)
async def save(text,voice,path):await edge_tts.Communicate(text,voice).save(str(path))
def synthesize(text,language,out_path):
    voice="ta-IN-ValluvarNeural" if language=="ta" else "en-US-JennyNeural"
    spoken=tamil_phonetic(text) if language=="ta" else text
    last=None
    for attempt in range(1,4):
        try:
            asyncio.run(save(spoken,voice,out_path))
            if Path(out_path).stat().st_size<800:raise RuntimeError("TTS produced an empty audio file")
            return voice
        except Exception as exc:
            last=exc;print(f"TTS retry {attempt}/3: {exc}",flush=True)
            if attempt<3:time.sleep(attempt*2)
    raise RuntimeError(f"TTS failed after 3 attempts: {last}")
