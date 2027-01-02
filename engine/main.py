import argparse
import json
from pathlib import Path
from split_script import split_script
from tts import synthesize
from render import render


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--script", required=True)
    parser.add_argument("--language", choices=["ta", "en"], default="ta")
    parser.add_argument("--youtube-mode", choices=["true", "false"], default="true")
    parser.add_argument("--background-mode", choices=["ai_image", "image", "video"], default="ai_image")
    parser.add_argument("--output", default="vickxx-reel.mp4")
    parser.add_argument("--stage", choices=["all", "split", "tts", "render"], default="all")
    args = parser.parse_args()
    work = Path("work")
    work.mkdir(exist_ok=True)
    scenes_path = work / "scenes.json"

    if args.stage in ("all", "split"):
        scenes = split_script(args.script, args.topic)
        scenes_path.write_text(json.dumps(scenes, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"SPLIT OK — {len(scenes)} scenes planned", flush=True)
        if args.stage == "split":
            return
    else:
        if not scenes_path.exists():
            raise RuntimeError("Scene plan missing. Run the split stage first.")
        scenes = json.loads(scenes_path.read_text(encoding="utf-8"))

    if args.stage in ("all", "tts"):
        for index, scene in enumerate(scenes, 1):
            path = work / f"voice-{index:02d}.mp3"
            synthesize(scene["text"], args.language, path)
            print(f"TTS OK — scene {index}/{len(scenes)}", flush=True)
        print("TTS OK — all scene narrations ready", flush=True)
        if args.stage == "tts":
            return

    if args.stage in ("all", "render"):
        render(scenes, args.youtube_mode == "true", args.output, args.background_mode)
        output = Path(args.output)
        if not output.exists() or output.stat().st_size < 20000:
            raise RuntimeError("Final MP4 missing or too small")
        print("VIDEO READY", flush=True)


if __name__ == "__main__":
    main()
