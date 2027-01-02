import re

METHOD = re.compile(r"^(?:(?:method|step|tip)\\s*(?:no\\.?\\s*)?\\d+|\\d+[.)])\\s*[:.)-]?\\s*(.+)?$", re.I)
TAG_INTRO = re.compile(r"^\\s*\\[INTRO\\]\\s*(.*)$", re.I)
TAG_METHOD = re.compile(r"^\\s*\\[METHOD\\s*\\d*\\s*:?\\s*([^]]*)\\]\\s*(.*)$", re.I)


def first_sentence(text):
    bits = re.split(r"(?<=[.!?。])\\s+", text.strip(), maxsplit=1)
    return bits[0].strip() if bits else text.strip()


def short_title(text, words=6):
    clean = re.sub(r"\\s+", " ", text).strip()
    sentence = first_sentence(clean).rstrip(".,!?;:")
    parts = sentence.split()
    if len(parts) <= words:
        return sentence or "Scene"
    return " ".join(parts[:words]).rstrip(".,!?;:") or "Scene"


def _sentence_chunks(paragraph, max_chars=360, max_sentences=2):
    # Preserve every character of the spoken script while keeping visual scenes short.
    sentences = re.split(r"(?<=[.!?।])\\s+", paragraph.strip())
    if len(sentences) <= 1:
        return [paragraph.strip()]
    chunks, current = [], []
    size = 0
    for sentence in sentences:
        if current and (len(current) >= max_sentences or size + len(sentence) > max_chars):
            chunks.append(" ".join(current))
            current, size = [], 0
        current.append(sentence)
        size += len(sentence)
    if current:
        chunks.append(" ".join(current))
    return chunks


def split_script(raw, topic="Your Topic"):
    raw = (raw or "").replace("\\r\\n", "\\n").replace("\\r", "\\n").strip()
    if not raw:
        raise ValueError("Script is empty.")
    tagged = bool(re.search(r"^\\s*\\[(?:INTRO|METHOD\\s*\\d*)", raw, re.I | re.M))
    paragraphs = [p.strip() for p in re.split(r"\\n\\s*\\n+", raw) if p.strip()]
    scenes = []
    for index, paragraph in enumerate(paragraphs):
        intro = TAG_INTRO.match(paragraph)
        method = TAG_METHOD.match(paragraph)
        if tagged and intro:
            body = intro.group(1).strip() or paragraph
            scenes.append({"kind": "intro", "title": short_title(body), "text": body})
            continue
        if tagged and method:
            body = (method.group(2) or method.group(1) or paragraph).strip()
            scenes.append({"kind": "method", "title": short_title(method.group(1) or body), "text": body})
            continue
        lines = [x.strip() for x in paragraph.splitlines() if x.strip()]
        is_method = bool(METHOD.match(lines[0] if lines else paragraph))
        kind = "intro" if index == 0 else ("method" if is_method else "normal")
        chunks = _sentence_chunks(paragraph)
        for chunk_index, chunk in enumerate(chunks):
            title_source = topic + " — " + chunk if index == 0 and chunk_index == 0 else chunk
            scenes.append({
                "kind": kind,
                "title": short_title(title_source),
                "text": chunk,
            })
    if len(scenes) > 1:
        scenes[-1]["kind"] = "ending"
    return scenes
