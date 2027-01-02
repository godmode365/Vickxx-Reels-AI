import argparse
from pathlib import Path
from split_script import split_script
from tts import synthesize
from render import render

def main():
 p=argparse.ArgumentParser(); p.add_argument('--topic',required=True); p.add_argument('--script',required=True); p.add_argument('--language',choices=['ta','en'],default='ta'); p.add_argument('--youtube-mode',choices=['true','false'],default='true'); p.add_argument('--background-mode',choices=['ai_image','image','video'],default='ai_image'); p.add_argument('--output',default='vickxx-reel.mp4'); a=p.parse_args()
 scenes=split_script(a.script,a.topic); print(f'SPLIT OK — {len(scenes)} scenes',flush=True); Path('work').mkdir(exist_ok=True); print('TTS starting',flush=True)
 for i,s in enumerate(scenes,1): synthesize(s['text'],a.language,Path(f'work/voice-{i:02d}.mp3')); print(f'TTS OK — scene {i}/{len(scenes)}',flush=True)
 print('TTS OK — all scene narrations ready',flush=True); print('FOOTAGE starting',flush=True); render(scenes,a.youtube_mode=='true',a.output,a.background_mode)
 if not Path(a.output).exists() or Path(a.output).stat().st_size<20000: raise RuntimeError('Final MP4 missing or too small')
 print('VIDEO READY',flush=True)
if __name__=='__main__': main()
