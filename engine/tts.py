import asyncio,re,time
from pathlib import Path
import edge_tts
WORDS={"method":"மெத்தட்","methods":"மெத்தட்ஸ்","next day":"நெக்ஸ்ட் டே","simple":"சிம்பிள்","phone":"போன்","alarm":"அலாரம்","easy":"ஈஸி","try":"ட்ரை","goal":"கோல்","plan":"பிளான்","brain":"பிரைன்","morning":"மார்னிங்","sunlight":"சன்லைட்","signal":"சிக்னல்","snooze":"ஸ்னூஸ்","focus":"ஃபோகஸ்","step":"ஸ்டெப்","steps":"ஸ்டெப்ஸ்","video":"வீடியோ","time":"டைம்","daily":"டெய்லி","success":"சக்சஸ்","study":"ஸ்டடி"}
def tamil_phonetic(text):
    for word in sorted(WORDS,key=len,reverse=True): text=re.sub(r"(?i)\b"+re.escape(word)+r"\b",WORDS[word],text)
    return text
async def save(text,voice,path): await edge_tts.Communicate(text,voice).save(str(path))
def synthesize(text,language,out_path):
    voice="ta-IN-ValluvarNeural" if language=="ta" else "en-US-JennyNeural"
    spoken=tamil_phonetic(text) if language=="ta" else text
    last=None
    for attempt in range(1,4):
        try:
            asyncio.run(save(spoken,voice,out_path))
            if Path(out_path).stat().st_size<800: raise RuntimeError("TTS produced an empty audio file")
            return voice
        except Exception as exc:
            last=exc; print(f"TTS attempt {attempt}/3 failed: {exc}",flush=True)
            if attempt<3: time.sleep(attempt*2)
    raise RuntimeError(f"TTS failed after 3 attempts: {last}")
