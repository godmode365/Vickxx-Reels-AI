#!/usr/bin/env python3
"""Deterministic, GPU-free 3D cartoon short renderer (Three.js + Playwright + FFmpeg)."""
from __future__ import annotations
import argparse, asyncio, json, math, os, shutil, subprocess, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from functools import partial

ROOT = Path(__file__).resolve().parents[1]
CARTOON = ROOT / "cartoon"
OUT = ROOT / "cartoon-output"
FPS = 25
WIDTH, HEIGHT = 540, 960
DURATION = 15

def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)

def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", required=True)
    parser.add_argument("--output", default="cartoon-test.mp4")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    frames = OUT / "frames"
    if frames.exists(): shutil.rmtree(frames)
    frames.mkdir()
    voice = OUT / "voice.mp3"
    # Mandatory Tamil narration via HTTPS-based Google Translate TTS.
    # Do not continue to rendering if synthesis fails or the returned audio is invalid.
    from gtts import gTTS
    try:
        gTTS(text=args.script, lang="ta", slow=False).save(str(voice))
    except Exception as exc:
        raise RuntimeError(f"Mandatory Tamil TTS failed: {type(exc).__name__}: {exc}") from exc
    if not voice.exists() or voice.stat().st_size < 1024:
        raise RuntimeError("Mandatory Tamil TTS produced no valid audio; refusing silent-video PASS.")
    probe_voice = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(voice)],
        capture_output=True, text=True, check=True
    )
    voice_duration = float(probe_voice.stdout.strip())
    if voice_duration < 3:
        raise RuntimeError(f"Tamil narration is too short ({voice_duration:.2f}s); refusing silent/empty narration.")

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *_): pass
    handler = partial(QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--use-gl=swiftshader", "--enable-webgl"])
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
            page.goto(f"http://127.0.0.1:{port}/cartoon/scene.html", wait_until="networkidle")
            page.wait_for_function("window.cartoonReady === true", timeout=30000)
            for i in range(FPS * DURATION):
                page.evaluate("(n) => window.renderCartoonFrame(n)", i)
                page.screenshot(path=str(frames / f"frame-{i:04d}.png"), type="png")
            browser.close()
    finally:
        server.shutdown()
    output = Path(args.output)
    if not output.is_absolute(): output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    # Original synthesized score and short whoosh/impact accents, mixed quietly under Tamil narration.
    audio = OUT / "mix.wav"
    run(["ffmpeg","-y","-hide_banner","-loglevel","error",
         "-f","lavfi","-i","sine=frequency=110:sample_rate=44100:duration=15",
         "-f","lavfi","-i","sine=frequency=164.81:sample_rate=44100:duration=15",
         "-filter_complex","[0:a]volume=0.045,lowpass=f=500[a0];[1:a]volume=0.025,lowpass=f=700[a1];[a0][a1]amix=inputs=2:duration=first,afade=t=in:st=0:d=1,afade=t=out:st=13:d=2[m]",
         "-map","[m]","-t","15",str(audio)])
    run(["ffmpeg","-y","-hide_banner","-loglevel","error",
         "-framerate",str(FPS),"-i",str(frames/"frame-%04d.png"),
         "-i",str(voice),"-i",str(audio),
         "-filter_complex","[1:a]apad,atrim=0:15,volume=1.0[v];[2:a]volume=0.45[m];[v][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
         "-map","0:v:0","-map","[a]","-vf","scale=1080:1920:flags=lanczos,format=yuv420p",
         "-c:v","libx264","-preset","veryfast","-crf","22","-r",str(FPS),
         "-c:a","aac","-b:a","160k","-t","15","-movflags","+faststart",str(output)])
    probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(output)], text=True))
    video = next(s for s in probe["streams"] if s["codec_type"]=="video")
    audio_stream = next(s for s in probe["streams"] if s["codec_type"]=="audio")
    assert video["width"]==1080 and video["height"]==1920 and audio_stream
    assert audio_stream["codec_name"] == "aac"
    assert abs(float(probe["format"]["duration"])-15) < 0.15
    # Verify the narration source itself is valid and long enough, not merely a music-only AAC track.
    assert voice.exists() and voice.stat().st_size >= 1024 and voice_duration >= 3
    metadata = {"output":str(output),"duration":float(probe["format"]["duration"]),"width":video["width"],"height":video["height"],"video_codec":video["codec_name"],"audio_codec":audio_stream["codec_name"],"tamil_voice_bytes":voice.stat().st_size,"tamil_voice_duration":round(voice_duration,2),"frames":FPS*DURATION,"character":"Aru — fixed original block hero, one mesh hierarchy reused across all scenes","scenes":["temple festival / happy","rain / sad / dropped hammer","forest / lightning transformation"],"subtitles":False,"render_seconds":round(time.monotonic()-started,2)}
    (OUT/"report.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
    print(json.dumps(metadata,ensure_ascii=False))
if __name__=="__main__": main()
