# Vickxx Reels V2
Plain paragraphs are split automatically: first paragraph is the hook, Method/Step/Tip numbered paragraphs become method scenes, other paragraphs are supporting scenes, and the last paragraph is the ending. Legacy [INTRO]/[METHOD] tags remain optional.

Each scene receives one Edge TTS audio file. Tamil uses ta-IN-ValluvarNeural and a pre-TTS phonetic dictionary; English uses en-US-JennyNeural. Each scene displays a two-second black title card followed by one looped matching clip (Pixabay, then Pexels). Missing footage keys or failed searches fall back to a generated dark gradient. Search keywords are extracted only from script text; no AI API is used.

YouTube Mode renders 16:9, narration only, no subtitles or music. Normal mode renders 9:16. GitHub Actions uploads vickxx-reel containing the MP4. Optional secrets: PIXABAY_API_KEY and PEXELS_API_KEY.

Reference architecture reviewed: ashish20007/faceless-video-maker and Chamanrajragu/purffle-shorts. This is an independent implementation; if upstream source is later copied, retain its license and attribution.
