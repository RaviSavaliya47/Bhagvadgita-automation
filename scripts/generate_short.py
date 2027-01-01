#!/usr/bin/env python3
"""
Bhagavad Gita YouTube Shorts Generator (High-Retention Edition)
Generates a 1080x1920 (9:16) Short in continuous sequential order (1.1 -> 18.78):
  - Animated Ken Burns zoom on the chapter-matched devotional artwork
  - 2-second visual hook + Sanskrit shloka recitation
  - Multi-beat Hindi explanation cards synced to audio for >80% retention
  - Animated golden progress bar + tight pacing for seamless looping
"""

import argparse
import asyncio
import html
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import edge_tts
try:
    from gtts import gTTS
except ImportError:
    gTTS = None
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features
from quill_animator import QuillStage, detect_text_lines, render_quill_video
from seo_metadata import get_curated_entry

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets" / "branding"
BACKGROUNDS_DIR = ROOT_DIR / "assets" / "backgrounds"
SCENES_DIR = ROOT_DIR / "assets" / "scenes"
DATA_FILE = ROOT_DIR / "data" / "shlokas.json"
STATE_FILE = ROOT_DIR / "data" / "state.json"
OUTPUT_DIR = ROOT_DIR / "output"

def _pick_font(primary: str, *fallbacks: str) -> str:
    for candidate in (primary, *fallbacks):
        if Path(candidate).exists():
            return candidate
    return primary


FONT_DISPLAY = _pick_font(str(ROOT_DIR / "assets" / "fonts" / "RozhaOne-Regular.ttf"), "/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Bold.ttf", "C:/Windows/Fonts/NirmalaB.ttf")
FONT_SERIF_BOLD = _pick_font("/usr/share/fonts/truetype/noto/NotoSerifDevanagari-Bold.ttf", "C:/Windows/Fonts/NirmalaB.ttf", "C:/Windows/Fonts/Nirmala.ttc")
FONT_SANS_BOLD = _pick_font("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", "C:/Windows/Fonts/NirmalaB.ttf", "C:/Windows/Fonts/Nirmala.ttc")
FONT_SANS_REG = _pick_font("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf", "C:/Windows/Fonts/Nirmala.ttc")
FONT_LATIN_BOLD = _pick_font("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/NirmalaB.ttf")
FONT_LATIN_REG = _pick_font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/Nirmala.ttc")

WIDTH, HEIGHT = 1080, 1920
CHANNEL_HANDLE = "@gitasaarhindi-1"
CHANNEL_NAME = "गीता सार हिंदी"

# Scene window geometry (used for both alpha cutout and ffmpeg zoompan placement)
SCENE_W, SCENE_H = 920, 490
SCENE_X, SCENE_Y = (WIDTH - SCENE_W) // 2, 315

# Default fallback palette
GOLD = (245, 199, 107)
GOLD_DIM = (212, 175, 55)
CREAM = (248, 241, 228)
WHITE = (255, 255, 255)
SAFFRON = (232, 122, 62)
CARD_BG = (10, 15, 36, 226)
CARD_BORDER = (212, 175, 55, 185)

# 10 distinct devotional theme styles paired with 9:16 backgrounds & 16 scene artworks
THEME_STYLES = [
    {
        "name": "midnight_indigo_gold",
        "bg_file": "01_Midnight_Indigo_Sacred_Gold.jpg",
        "bg_tint": (8, 13, 30, 80),
        "badge_bg": (14, 20, 48, 235),
        "card_bg": (10, 15, 36, 228),
        "card_border": (212, 175, 55, 195),
        "accent": (245, 199, 107),
        "accent_dim": (212, 175, 55),
        "shloka_color": (248, 241, 228),
        "meaning_color": (255, 255, 255),
        "hook_bg": (180, 72, 24, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (212, 175, 55, 225),
        "progress_hex": "0xF5C76B",
    },
    {
        "name": "royal_maroon_gold",
        "bg_file": "02_Royal_Maroon_Temple_Gold.jpg",
        "bg_tint": (42, 8, 14, 150),
        "badge_bg": (58, 12, 20, 238),
        "card_bg": (40, 9, 15, 232),
        "card_border": (242, 201, 109, 200),
        "accent": (242, 201, 109),
        "accent_dim": (214, 165, 72),
        "shloka_color": (255, 244, 224),
        "meaning_color": (255, 250, 242),
        "hook_bg": (200, 75, 17, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (242, 201, 109, 230),
        "progress_hex": "0xF2C96D",
    },
    {
        "name": "vrindavan_emerald",
        "bg_file": "03_Vrindavan_Emerald_Peacock.jpg",
        "bg_tint": (6, 32, 28, 155),
        "badge_bg": (8, 42, 36, 238),
        "card_bg": (7, 30, 26, 232),
        "card_border": (110, 220, 195, 190),
        "accent": (243, 200, 106),
        "accent_dim": (100, 210, 185),
        "shloka_color": (242, 252, 246),
        "meaning_color": (255, 255, 255),
        "hook_bg": (22, 128, 108, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (243, 200, 106, 225),
        "progress_hex": "0x64D2B9",
    },
    {
        "name": "sacred_saffron_amber",
        "bg_file": "04_Sacred_Saffron_Dawn_Amber.jpg",
        "bg_tint": (48, 20, 6, 155),
        "badge_bg": (62, 26, 8, 238),
        "card_bg": (44, 18, 6, 232),
        "card_border": (255, 179, 71, 200),
        "accent": (255, 188, 92),
        "accent_dim": (224, 130, 50),
        "shloka_color": (255, 243, 224),
        "meaning_color": (255, 255, 255),
        "hook_bg": (204, 82, 20, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (255, 188, 92, 230),
        "progress_hex": "0xFFBC5C",
    },
    {
        "name": "twilight_violet_lotus",
        "bg_file": "05_Twilight_Violet_Lotus.jpg",
        "bg_tint": (26, 10, 44, 155),
        "badge_bg": (38, 14, 62, 238),
        "card_bg": (26, 10, 42, 232),
        "card_border": (244, 184, 196, 195),
        "accent": (244, 196, 206),
        "accent_dim": (190, 148, 230),
        "shloka_color": (252, 242, 255),
        "meaning_color": (255, 255, 255),
        "hook_bg": (158, 54, 118, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (244, 196, 206, 225),
        "progress_hex": "0xF4C4CE",
    },
    {
        "name": "antique_gita_parchment",
        "bg_file": "06_Antique_Gita_Parchment.jpg",
        "bg_tint": (244, 236, 216, 40),
        "badge_bg": (244, 236, 216, 240),
        "card_bg": (244, 236, 216, 236),
        "card_border": (201, 154, 46, 220),
        "accent": (200, 75, 17),
        "accent_dim": (201, 154, 46),
        "shloka_color": (107, 29, 29),
        "meaning_color": (30, 30, 30),
        "hook_bg": (200, 75, 17, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (107, 29, 29, 230),
        "progress_hex": "0xC84B11",
    },
    {
        "name": "yamuna_night_fireflies",
        "bg_file": "07_Yamuna_Night_Fireflies.jpg",
        "bg_tint": (5, 19, 36, 120),
        "badge_bg": (8, 28, 52, 238),
        "card_bg": (6, 22, 42, 230),
        "card_border": (245, 208, 112, 195),
        "accent": (245, 208, 112),
        "accent_dim": (130, 195, 230),
        "shloka_color": (244, 249, 255),
        "meaning_color": (255, 255, 255),
        "hook_bg": (196, 98, 28, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (245, 208, 112, 225),
        "progress_hex": "0xF5D070",
    },
    {
        "name": "sacred_ash_rudraksha",
        "bg_file": "08_Sacred_Ash_Rudraksha_Bronze.jpg",
        "bg_tint": (20, 18, 16, 120),
        "badge_bg": (34, 28, 22, 238),
        "card_bg": (24, 20, 18, 232),
        "card_border": (218, 168, 92, 195),
        "accent": (232, 186, 114),
        "accent_dim": (188, 134, 68),
        "shloka_color": (250, 243, 232),
        "meaning_color": (255, 255, 255),
        "hook_bg": (176, 86, 32, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (232, 186, 114, 225),
        "progress_hex": "0xE8BA72",
    },
    {
        "name": "golden_sunrise_sanctum",
        "bg_file": "09_Golden_Sunrise_Sanctum.jpg",
        "bg_tint": (26, 16, 6, 120),
        "badge_bg": (44, 26, 10, 238),
        "card_bg": (32, 20, 8, 230),
        "card_border": (255, 204, 96, 205),
        "accent": (255, 210, 108),
        "accent_dim": (224, 158, 58),
        "shloka_color": (255, 246, 228),
        "meaning_color": (255, 255, 255),
        "hook_bg": (208, 92, 22, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (255, 210, 108, 230),
        "progress_hex": "0xFFD26C",
    },
    {
        "name": "celestial_krishna_blue",
        "bg_file": "10_Celestial_Krishna_Blue.jpg",
        "bg_tint": (7, 16, 42, 120),
        "badge_bg": (12, 26, 68, 238),
        "card_bg": (9, 20, 52, 230),
        "card_border": (160, 210, 255, 195),
        "accent": (245, 204, 116),
        "accent_dim": (136, 190, 245),
        "shloka_color": (244, 248, 255),
        "meaning_color": (255, 255, 255),
        "hook_bg": (32, 102, 188, 245),
        "hook_text": (255, 255, 255),
        "footer_color": (245, 204, 116, 225),
        "progress_hex": "0xF5CC74",
    },
]

HOOK_QUESTIONS_BY_THEME = {
    "kurukshetra_chariot": [
        "जब जीवन के कठिन फैसले समझ न आएं, तो श्रीकृष्ण ने क्या कहा?",
        "जब मन डर और उलझन से भर जाए, तो गीता क्या सिखाती है?",
    ],
    "karma_yoga": [
        "मेहनत के बाद भी फल की चिंता सताए, तो कृष्ण ने क्या कहा?",
        "बिना तनाव के अपना काम पूरे मन से कैसे करें?",
    ],
    "divine_knowledge": [
        "सही और गलत की पहचान कैसे करें? गीता का अनमोल उत्तर!",
        "जब मन भटके, तो सही दिशा कैसे पाएं?",
    ],
    "meditation_peace": [
        "जब मन बहुत अशांत हो, तो शांति पाने के लिए कृष्ण ने क्या कहा?",
        "गुस्से और बेचैनी पर काबू कैसे पाएं? गीता उपदेश सुनें!",
    ],
    "bhakti_devotion": [
        "मुश्किल समय में ईश्वर पर भरोसा कैसे रखें? कृष्ण वाणी सुनें!",
        "अकेलेपन और दुख में मन को शक्ति कहां से मिलती है?",
    ],
    "vishwaroopa": [
        "जीवन की हर परिस्थिति में धैर्य कैसे रखें? गीता सार सुनें!",
        "जब सब कुछ नियंत्रण से बाहर लगे, तो श्रीकृष्ण क्या सिखाते हैं?",
    ],
}

SAAR_BY_THEME = {
    "kurukshetra_chariot": "रोज़मर्रा के कठिन निर्णयों में घबराने की जगह शांत मन से सही और गलत को देखें — यही गीता का पहला सबक है।",
    "karma_yoga": "आज के काम पर पूरा ध्यान दें और परिणाम की चिंता छोड़ दें — यही तनाव-मुक्त सफलता का मार्ग है।",
    "divine_knowledge": "हर दिन थोड़ा समय आत्मचिंतन और सही ज्ञान को दें, तभी जीवन के फैसले स्पष्ट और मजबूत होते हैं।",
    "meditation_peace": "दिन में कुछ मिनट शांत बैठकर अपने मन को देखें — शांत मन ही हर समस्या का सही हल खोजता है।",
    "bhakti_devotion": "कठिन समय में भी श्रद्धा और सकारात्मकता न छोड़ें; ईश्वर पर विश्वास मन को अद्भुत शक्ति देता है।",
    "vishwaroopa": "जीवन के उतार-चढ़ाव को बड़े दृष्टिकोण से देखें और हर हाल में अपना कर्तव्य निभाते रहें।",
}


def get_hook_question(shloka: dict) -> str:
    """Return a unique, verse-specific hook question derived from the chapter & verse."""
    if shloka.get("hook_question"):
        return shloka["hook_question"].strip()
    curated = get_curated_entry(shloka)
    if curated:
        return curated[0]
    meaning = clean_hindi_meaning(shloka.get("hindi_meaning", ""))
    ch = shloka["chapter"]
    vs = shloka["verse"]
    ch_name = shloka.get("chapter_name_hi", f"अध्याय {ch}")
    clause = re.split(r"[।?!,]", meaning)[0].strip()
    if len(clause) > 46:
        clause = clause[:46].rsplit(" ", 1)[0]
    if clause:
        return f"गीता {ch}.{vs}: \"{clause}\" — श्रीकृष्ण का क्या संदेश है?"
    return f"गीता अध्याय {ch}, श्लोक {vs} ({ch_name}) का असली संदेश क्या है?"


def get_saar_text(shloka: dict) -> str:
    """Return a unique, verse-specific Jivan Saar derived from the chapter & verse."""
    if shloka.get("saar"):
        return shloka["saar"].strip()
    curated = get_curated_entry(shloka)
    if curated:
        return curated[1]
    meaning = clean_hindi_meaning(shloka.get("hindi_meaning", ""))
    ch = shloka["chapter"]
    vs = shloka["verse"]
    ch_name = shloka.get("chapter_name_hi", f"अध्याय {ch}")
    sentences = [s.strip() for s in re.split(r"[।?!]", meaning) if s.strip()]
    core = sentences[-1] if sentences else meaning
    if len(core) > 110:
        core = core[:110].rsplit(" ", 1)[0]
    return f"अध्याय {ch}.{vs} ({ch_name}) की सीख: {core} — इसे अपने दैनिक जीवन में अपनाएं।"


HOOK_PILLS = [
    "अनमोल गीता उपदेश — पूरा ज़रूर सुनें",
    "जब मन अशांत हो — श्रीकृष्ण का यह श्लोक सुनें",
    "जीवन बदल देने वाला गीता सार 🙏",
    "हर समस्या का समाधान — श्रीमद्भगवद्गीता",
    "आज का दिव्य गीता संदेश — अंत तक देखें",
]


def get_theme_style(order: int) -> dict:
    return THEME_STYLES[(max(1, order) - 1) % len(THEME_STYLES)]


def get_scene_path(shloka: dict) -> Path:
    """Rotate across all available scene images so consecutive videos never repeat."""
    all_scenes = sorted(
        p for p in SCENES_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")
    )
    if all_scenes:
        idx = (max(1, int(shloka.get("order", 1))) - 1) % len(all_scenes)
        return all_scenes[idx]
    scene_file = THEME_IMAGE_MAP.get(shloka.get("theme", "kurukshetra_chariot"), "kurukshetra_chariot.jpg")
    return SCENES_DIR / scene_file

THEME_IMAGE_MAP = {
    "kurukshetra_chariot": "kurukshetra_chariot.jpg",
    "karma_yoga": "karma_yoga.jpg",
    "divine_knowledge": "divine_knowledge.jpg",
    "meditation_peace": "meditation_peace.jpg",
    "bhakti_devotion": "bhakti_devotion.jpg",
    "vishwaroopa": "vishwaroopa.jpg",
    "cosmic_divine": "vishwaroopa.jpg",
}


def load_dataset() -> list[dict]:
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_state() -> dict:
    if STATE_FILE.exists():
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"next_order": 1, "completed_orders": []}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def get_shloka(chapter: int | None = None, verse: int | None = None, order: int | None = None) -> dict:
    dataset = load_dataset()
    if order is not None:
        for item in dataset:
            if item["order"] == order:
                return item
        raise ValueError(f"Shloka order {order} not found")
    if chapter is not None and verse is not None:
        for item in dataset:
            if item["chapter"] == chapter and item["verse"] == verse:
                return item
        raise ValueError(f"Shloka {chapter}.{verse} not found")
    state = load_state()
    next_order = state.get("next_order", 1)
    for item in dataset:
        if item["order"] == next_order:
            return item
    raise ValueError(f"No shloka found for next_order={next_order}")


async def _edge_tts_save(text: str, out_path: Path, voice: str, rate: str, pitch: str) -> None:
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_path))


def synthesize_tts(text: str, out_path: Path, voice: str, rate: str, pitch: str, slow_fallback: bool = False) -> None:
    import random
    import time

    # Enforce male voice only (hi-IN-MadhurNeural); never fall back to female gTTS
    if not voice or "Swara" in voice:
        voice = "hi-IN-MadhurNeural"

    last_exc: Exception | None = None
    for attempt in range(6):
        try:
            asyncio.run(_edge_tts_save(text, out_path, voice, rate, pitch))
            time.sleep(0.35)  # avoid WebSocket burst throttling
            return
        except Exception as exc:
            last_exc = exc
            if attempt < 5:
                delay = (0.7 * (1.6 ** attempt)) + random.uniform(0.1, 0.4)
                print(f"[TTS] Retry {attempt + 1}/5 after {type(exc).__name__} ({delay:.1f}s)...")
                time.sleep(delay)

    raise RuntimeError(
        f"Failed to synthesize male voice ({voice}) after 6 attempts: {last_exc}"
    )


def _resolve_ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def get_duration(media_path: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        cmd = [
            ffprobe, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(res.stdout.strip())
    res = subprocess.run([_resolve_ffmpeg(), "-i", str(media_path)], capture_output=True, text=True, errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        raise RuntimeError(f"Could not determine duration of {media_path}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _is_devanagari(ch: str) -> bool:
    code = ord(ch)
    return (0x0900 <= code <= 0x097F) or (0xA8E0 <= code <= 0xA8FF)


def _split_runs(text: str) -> list[tuple[str, bool]]:
    if not text:
        return []
    runs = []
    cur = text[0]
    cur_dev = _is_devanagari(cur)
    for ch in text[1:]:
        if ch == " ":
            cur += ch
            continue
        ch_dev = _is_devanagari(ch)
        if ch_dev == cur_dev:
            cur += ch
        else:
            runs.append((cur, cur_dev))
            cur = ch
            cur_dev = ch_dev
    runs.append((cur, cur_dev))
    return runs


def draw_mixed_centered(
    draw: ImageDraw.ImageDraw,
    text: str,
    dev_font: ImageFont.FreeTypeFont,
    latin_font: ImageFont.FreeTypeFont,
    y: int,
    fill: tuple,
) -> tuple[int, int]:
    runs = _split_runs(text)
    total_w = 0
    max_h = 0
    widths = []
    for seg, is_dev in runs:
        f = dev_font if is_dev else latin_font
        bbox = draw.textbbox((0, 0), seg, font=f)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        widths.append(w)
        total_w += w
        max_h = max(max_h, h)

    x = (WIDTH - total_w) // 2
    for (seg, is_dev), w in zip(runs, widths):
        f = dev_font if is_dev else latin_font
        draw.text((x, y), seg, font=f, fill=fill)
        x += w
    return total_w, max_h


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), test, font=font)
            if bbox[2] - bbox[0] <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
    return lines


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    y_start: int,
    line_spacing: int,
    fill: tuple,
) -> int:
    y = y_start
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        x = (WIDTH - w) // 2
        draw.text((x, y), line, font=font, fill=fill)
        y += h + line_spacing
    return y


def fit_text_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: str,
    max_width: int,
    max_height: int,
    start_size: int,
    min_size: int,
    line_spacing_ratio: float = 0.45,
) -> tuple[ImageFont.FreeTypeFont, list[str], int, int]:
    for size in range(start_size, min_size - 1, -2):
        font = ImageFont.truetype(font_path, size)
        lines = wrap_text(draw, text, font, max_width)
        spacing = max(10, int(size * line_spacing_ratio))
        total_h = 0
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            total_h += (bbox[3] - bbox[1]) + spacing
        if total_h <= max_height:
            return font, lines, spacing, total_h
    font = ImageFont.truetype(font_path, min_size)
    lines = wrap_text(draw, text, font, max_width)
    spacing = max(8, int(min_size * line_spacing_ratio))
    total_h = sum((draw.textbbox((0, 0), l, font=font)[3] - draw.textbbox((0, 0), l, font=font)[1]) + spacing for l in lines)
    return font, lines, spacing, total_h


def clean_hindi_meaning(text: str) -> str:
    """Fix common OCR punctuation artifacts in shloka Hindi meanings."""
    cleaned = text.strip()
    cleaned = re.sub(r"।{2,}", "।", cleaned)
    cleaned = cleaned.replace(" -- ", " — ").replace("--", "—")
    # Mis-OCR'd '?' inside declarative Hindi clauses (e.g., 'अधिकार है? फल में')
    cleaned = re.sub(r"(\S+)\?\s+(?=[^\s])", r"\1, ", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def split_meaning_beats(text: str) -> list[str]:
    """Keep complete Hindi meaning on 1 clean card unless it exceeds 40 words."""
    cleaned = clean_hindi_meaning(text)
    words = cleaned.split()
    if len(words) <= 40:
        return [cleaned]

    parts = re.split(r"(?<=[।?!])\s+", cleaned)
    if len(parts) >= 2:
        mid = len(parts) // 2
        b1 = " ".join(parts[:mid]).strip()
        b2 = " ".join(parts[mid:]).strip()
        if b1 and b2:
            return [b1, b2]

    mid_w = len(words) // 2
    return [" ".join(words[:mid_w]), " ".join(words[mid_w:])]


def _rgba_css(c: tuple[int, ...]) -> str:
    if len(c) == 4:
        return f"rgba({c[0]},{c[1]},{c[2]},{c[3]/255:.3f})"
    return f"rgb({c[0]},{c[1]},{c[2]})"


def _find_headless_browser() -> str | None:
    for name in ("google-chrome", "chromium", "chromium-browser", "msedge", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(candidate).exists():
            return candidate
    return None


def _render_html_text_layer(
    shloka: dict,
    style: dict,
    out_path: Path,
    mode: str,
    text_chunk: str = "",
    beat_idx: int = 1,
    total_beats: int = 1,
) -> bool:
    """Render properly shaped Devanagari text, badges, and card on a transparent 1080x1920 layer."""
    browser = _find_headless_browser()
    if not browser:
        return False

    if mode == "hook":
        hook_q = get_hook_question(shloka)
        font_sans_uri = Path(FONT_SANS_BOLD).as_uri() if Path(FONT_SANS_BOLD).exists() else ""
        bg_candidate = BACKGROUNDS_DIR / style.get("bg_file", "")
        bg_uri = bg_candidate.as_uri() if bg_candidate.exists() else ""
        bg_css = f"url('{bg_uri}') center/cover no-repeat" if bg_uri else _rgba_css(style["card_bg"])
        hook_html_doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'GitaSans'; src:url('{font_sans_uri}'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
html, body {{
  width:{WIDTH}px; height:{HEIGHT}px; overflow:hidden;
  background:{bg_css};
  font-family:'GitaSans','Nirmala UI','Noto Sans Devanagari',sans-serif;
}}
.veil {{
  width:100%; height:100%;
  background:rgba(10,12,24,0.58);
  display:flex; flex-direction:column; align-items:center; justify-content:space-between;
  padding:230px 90px 210px 90px; text-align:center;
}}
.pill {{
  padding:14px 38px; border-radius:36px;
  background:{_rgba_css(style['hook_bg'])};
  border:2px solid {_rgba_css(style['accent'])};
  color:{_rgba_css(style['hook_text'])};
  font-size:32px; font-weight:700;
}}
.q-card {{
  width:100%; padding:54px 48px; border-radius:34px;
  background:{_rgba_css(style['card_bg'])};
  border:3px solid {_rgba_css(style['accent'])};
  color:{_rgba_css(style['shloka_color'])};
  font-size:56px; line-height:1.48; font-weight:700;
}}
.hint {{
  color:{_rgba_css(style['accent'])}; font-size:32px; font-weight:600;
}}
</style></head><body><div class="veil">
  <div class="pill">जीवन प्रश्न • गीता उत्तर</div>
  <div class="q-card">{html.escape(hook_q)}</div>
  <div class="hint">श्लोक और समाधान आगे सुनें...</div>
</div></body></html>"""
        html_file = out_path.with_suffix(".html")
        html_file.write_text(hook_html_doc, encoding="utf-8")
        try:
            subprocess.run(
                [
                    browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    f"--window-size={WIDTH},{HEIGHT}", f"--screenshot={out_path}", html_file.as_uri(),
                ],
                check=True, capture_output=True,
            )
            return True
        finally:
            html_file.unlink(missing_ok=True)

    badge_text = f"श्रीमद्भगवद्गीता  •  अध्याय {shloka['chapter']}, श्लोक {shloka['verse']}"
    ch_name = shloka.get("chapter_name_hi", "")
    footer_text = f"{CHANNEL_NAME}  •  {CHANNEL_HANDLE}"

    if mode == "shloka":
        hook_text = HOOK_PILLS[(max(1, int(shloka.get("order", 1))) - 1) % len(HOOK_PILLS)]
        hook_html = f'<div class="hook">{html.escape(hook_text)}</div>'
        card_label = "॥ संस्कृत श्लोक ॥"
        body_html = "<br>".join(html.escape(l) for l in shloka["sanskrit"].split("\n"))
        body_cls = "shloka-body"
        bottom_hint = "सरल हिंदी अर्थ आगे सुनें..."
    elif mode == "saar":
        hook_html = ""
        card_label = "॥ जीवन सार (दैनिक जीवन में उपयोग) ॥"
        body_html = html.escape(text_chunk)
        body_cls = "meaning-body"
        bottom_hint = "कमेंट में लिखें — जय श्री कृष्ण 🙏"
    else:
        hook_html = ""
        card_label = "॥ सरल हिंदी भावार्थ ॥" if total_beats == 1 else f"॥ सरल हिंदी भावार्थ ({beat_idx}/{total_beats}) ॥"
        body_html = html.escape(text_chunk)
        body_cls = "meaning-body"
        bottom_hint = "अंतिम जीवन सार आगे सुनें..." if beat_idx == total_beats else "अंतिम सार आगे देखें..."

    font_serif_uri = Path(FONT_SERIF_BOLD).as_uri() if Path(FONT_SERIF_BOLD).exists() else ""
    font_sans_uri = Path(FONT_SANS_BOLD).as_uri() if Path(FONT_SANS_BOLD).exists() else ""

    html_doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'GitaSerif'; src:url('{font_serif_uri}'); }}
@font-face {{ font-family:'GitaSans'; src:url('{font_sans_uri}'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
html, body {{
  width:{WIDTH}px; height:{HEIGHT}px; overflow:hidden;
  background:transparent;
  font-family:'GitaSans','Nirmala UI','Noto Sans Devanagari',sans-serif;
}}
.badge {{
  position:absolute; top:155px; left:50%; transform:translateX(-50%);
  white-space:nowrap; padding:12px 38px; border-radius:34px;
  background:{_rgba_css(style['badge_bg'])};
  border:2px solid {_rgba_css(style['accent_dim'])};
  color:{_rgba_css(style['accent'])};
  font-size:32px; font-weight:700;
}}
    .ch-name {{
  position:absolute; top:232px; left:0; width:100%; text-align:center;
  color:#F8F1E4; font-size:34px; font-weight:700;
}}
.scene-border {{
  position:absolute; left:{SCENE_X}px; top:{SCENE_Y}px;
  width:{SCENE_W}px; height:{SCENE_H}px; border-radius:28px;
  border:3px solid {_rgba_css(style['accent_dim'])};
}}
.hook {{
  position:absolute; top:782px; left:50%; transform:translateX(-50%);
  white-space:nowrap; padding:8px 30px; border-radius:22px;
  background:{_rgba_css(style['hook_bg'])};
  border:2px solid {_rgba_css(style['accent'])};
  color:{_rgba_css(style['hook_text'])};
  font-size:27px; font-weight:700; z-index:2;
}}
.card {{
  position:absolute; left:75px; top:845px; width:{WIDTH - 150}px; height:680px;
  border-radius:32px;
  background:{_rgba_css(style['card_bg'])};
  border:2px solid {_rgba_css(style['card_border'])};
  display:flex; flex-direction:column; align-items:center;
  padding:32px 44px 26px 44px; text-align:center;
}}
.card-label {{
  color:{_rgba_css(style['accent'])}; font-size:34px; font-weight:700;
}}
.div-line {{
  width:300px; height:2px; background:{_rgba_css(style['accent_dim'])}; margin:16px 0 18px 0;
}}
.shloka-body {{
  flex:1; display:flex; align-items:center; justify-content:center;
  font-family:'GitaSerif','GitaSans','Nirmala UI',serif;
  color:{_rgba_css(style['shloka_color'])};
  font-size:44px; line-height:1.58; font-weight:700;
}}
.meaning-body {{
  flex:1; display:flex; align-items:center; justify-content:center;
  color:{_rgba_css(style['meaning_color'])};
  font-size:38px; line-height:1.52; font-weight:700;
}}
.bottom-hint {{
  color:{_rgba_css(style['footer_color'])}; font-size:26px; margin-top:12px;
}}
.footer {{
  position:absolute; top:1562px; left:0; width:100%; text-align:center;
  color:#F5C76B; font-size:29px; font-weight:500;
}}
</style></head><body>
  <div class="badge">{html.escape(badge_text)}</div>
  <div class="ch-name">{html.escape(ch_name)}</div>
  <div class="scene-border"></div>
  {hook_html}
  <div class="card">
    <div class="card-label">{html.escape(card_label)}</div>
    <div class="div-line"></div>
    <div class="{body_cls}"><div>{body_html}</div></div>
    <div class="bottom-hint">{html.escape(bottom_hint)}</div>
  </div>
  <div class="footer">{html.escape(footer_text)}</div>
</body></html>"""

    html_file = out_path.with_suffix(".html")
    layer_png = out_path.with_suffix(".layer.png")
    html_file.write_text(html_doc, encoding="utf-8")
    try:
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--default-background-color=00000000",
                f"--window-size={WIDTH},{HEIGHT}",
                f"--screenshot={layer_png}",
                html_file.as_uri(),
            ],
            check=True,
            capture_output=True,
        )
        base_bg = _build_cutout_bg(style)
        fg = Image.open(layer_png).convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        Image.alpha_composite(base_bg, fg).save(out_path)
        return True
    finally:
        html_file.unlink(missing_ok=True)
        layer_png.unlink(missing_ok=True)


def _build_cutout_bg(style: dict) -> Image.Image:
    """Load 9:16 theme background with consistent full-video black overlay and scene cutout."""
    bg_candidate = BACKGROUNDS_DIR / style.get("bg_file", "")
    if bg_candidate.exists():
        img = Image.open(bg_candidate).convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    else:
        bg_path = ASSETS_DIR / "short_bg.jpg"
        img = Image.open(bg_path).convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        tint_layer = Image.new("RGBA", (WIDTH, HEIGHT), style["bg_tint"])
        img = Image.alpha_composite(img, tint_layer)

    # Consistent full-video black overlay matching the opening Hook (0.58 opacity)
    img = Image.alpha_composite(img, Image.new("RGBA", (WIDTH, HEIGHT), (10, 12, 24, 148)))

    alpha = img.getchannel("A")
    alpha_draw = ImageDraw.Draw(alpha)
    alpha_draw.rounded_rectangle(
        [SCENE_X, SCENE_Y, SCENE_X + SCENE_W, SCENE_Y + SCENE_H],
        radius=28,
        fill=0,
    )
    img.putalpha(alpha)
    return img


def create_overlay_base(shloka: dict, style: dict) -> Image.Image:
    """Create RGBA background with consistent black overlay, theme image, and scene cutout."""
    img = _build_cutout_bg(style)

    draw = ImageDraw.Draw(img, "RGBA")
    # Theme-colored border around the scene cutout
    draw.rounded_rectangle(
        [SCENE_X, SCENE_Y, SCENE_X + SCENE_W, SCENE_Y + SCENE_H],
        radius=28,
        outline=style["accent_dim"],
        width=3,
    )

    font_badge_dev = ImageFont.truetype(FONT_SANS_BOLD, 32)
    font_badge_lat = ImageFont.truetype(FONT_LATIN_BOLD, 30)
    font_ch_name = ImageFont.truetype(FONT_SANS_BOLD, 34)
    font_footer_dev = ImageFont.truetype(FONT_SANS_REG, 30)
    font_footer_lat = ImageFont.truetype(FONT_LATIN_REG, 28)

    # Chapter & Verse Pill at top
    badge_text = f"श्रीमद्भगवद्गीता  •  अध्याय {shloka['chapter']}, श्लोक {shloka['verse']}"
    runs = _split_runs(badge_text)
    bw = sum(
        (draw.textbbox((0, 0), seg, font=font_badge_dev if is_dev else font_badge_lat)[2]
         - draw.textbbox((0, 0), seg, font=font_badge_dev if is_dev else font_badge_lat)[0])
        for seg, is_dev in runs
    )
    bh = 40
    pad_x, pad_y = 38, 14
    rx0 = (WIDTH - bw) // 2 - pad_x
    ry0 = 155
    rx1 = (WIDTH + bw) // 2 + pad_x
    ry1 = ry0 + bh + pad_y * 2
    draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=34, fill=style["badge_bg"], outline=style["accent_dim"], width=2)
    draw_mixed_centered(draw, badge_text, font_badge_dev, font_badge_lat, ry0 + pad_y - 2, style["accent"])

    # Chapter Name below badge (light cream for crisp contrast over dark overlay)
    ch_name = shloka.get("chapter_name_hi", "")
    if ch_name:
        draw_centered_lines(draw, [ch_name], font_ch_name, ry1 + 14, 8, (248, 241, 228))

    # Channel Watermark above bottom lotus
    footer_text = f"{CHANNEL_NAME}  •  {CHANNEL_HANDLE}"
    draw_mixed_centered(draw, footer_text, font_footer_dev, font_footer_lat, 1565, (245, 199, 107, 230))

    return img


def render_hook_overlay(shloka: dict, style: dict, out_path: Path) -> None:
    """0-3s strict opener: real-life problem question only (no chapter/verse/shloka)."""
    if (not features.check("raqm")) and _render_html_text_layer(shloka, style, out_path, mode="hook"):
        return
    bg_candidate = BACKGROUNDS_DIR / style.get("bg_file", "")
    if bg_candidate.exists():
        img = Image.open(bg_candidate).convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    else:
        img = Image.open(ASSETS_DIR / "short_bg.jpg").convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    # Consistent full-video black overlay (same 0.58 opacity as Hook)
    img = Image.alpha_composite(img, Image.new("RGBA", (WIDTH, HEIGHT), (10, 12, 24, 148)))
    draw = ImageDraw.Draw(img, "RGBA")

    font_pill = ImageFont.truetype(FONT_SANS_BOLD, 32)
    font_hint = ImageFont.truetype(FONT_SANS_REG, 32)
    pill_txt = "जीवन प्रश्न • गीता उत्तर"
    pw = draw.textbbox((0, 0), pill_txt, font=font_pill)[2]
    draw.rounded_rectangle([(WIDTH - pw) // 2 - 38, 230, (WIDTH + pw) // 2 + 38, 300], radius=34, fill=style["hook_bg"], outline=style["accent"], width=2)
    draw_centered_lines(draw, [pill_txt], font_pill, 244, 0, style["hook_text"])

    draw.rounded_rectangle([85, 620, WIDTH - 85, 1220], radius=34, fill=style["card_bg"], outline=style["accent"], width=3)
    font_q, lines, spacing, total_h = fit_text_block(
        draw, get_hook_question(shloka), FONT_SANS_BOLD, WIDTH - 250, 480, start_size=56, min_size=36, line_spacing_ratio=0.48
    )
    draw_centered_lines(draw, lines, font_q, 680 + max(0, (480 - total_h) // 2), spacing, style["shloka_color"])
    draw_centered_lines(draw, ["श्लोक और समाधान आगे सुनें..."], font_hint, 1620, 8, style["accent"])
    img.save(out_path)


def render_saar_overlay(shloka: dict, style: dict, saar_text: str, out_path: Path) -> None:
    """Conclusion Saar beat: practical everyday-life takeaway + comment CTA."""
    if (not features.check("raqm")) and _render_html_text_layer(shloka, style, out_path, mode="saar", text_chunk=saar_text):
        return
    img = create_overlay_base(shloka, style)
    draw = ImageDraw.Draw(img, "RGBA")
    font_label = ImageFont.truetype(FONT_SANS_BOLD, 32)
    font_cta = ImageFont.truetype(FONT_SANS_REG, 28)

    draw.rounded_rectangle([75, 845, WIDTH - 75, 1525], radius=32, fill=style["card_bg"], outline=style["accent"], width=3)
    draw_centered_lines(draw, ["॥ जीवन सार (दैनिक जीवन में उपयोग) ॥"], font_label, 880, 8, style["accent"])
    draw.line([(WIDTH // 2 - 200, 942), (WIDTH // 2 + 200, 942)], fill=style["accent_dim"], width=2)

    font_saar, lines, spacing, total_h = fit_text_block(
        draw, saar_text, FONT_SANS_BOLD, WIDTH - 200, 430, start_size=42, min_size=28, line_spacing_ratio=0.46
    )
    draw_centered_lines(draw, lines, font_saar, 975 + max(0, (430 - total_h) // 2), spacing, style["meaning_color"])
    draw_centered_lines(draw, ["कमेंट में लिखें — जय श्री कृष्ण 🙏"], font_cta, 1455, 8, style["footer_color"])
    img.save(out_path)


def render_shloka_overlay(shloka: dict, style: dict, out_path: Path) -> None:
    if (not features.check("raqm")) and _render_html_text_layer(shloka, style, out_path, mode="shloka"):
        return
    img = create_overlay_base(shloka, style)
    draw = ImageDraw.Draw(img, "RGBA")

    font_hook = ImageFont.truetype(FONT_SANS_BOLD, 28)
    font_label = ImageFont.truetype(FONT_SANS_BOLD, 34)
    font_hint = ImageFont.truetype(FONT_SANS_REG, 27)

    # Attention-grabbing Hook Pill overlapping top of text card
    hook_text = HOOK_PILLS[(max(1, int(shloka.get("order", 1))) - 1) % len(HOOK_PILLS)]
    hbbox = draw.textbbox((0, 0), hook_text, font=font_hook)
    hw = hbbox[2] - hbbox[0]
    hx0 = (WIDTH - hw) // 2 - 28
    draw.rounded_rectangle([hx0, 782, (WIDTH + hw) // 2 + 28, 830], radius=22, fill=style["hook_bg"], outline=style["accent"], width=2)
    draw_centered_lines(draw, [hook_text], font_hook, 788, 0, style["hook_text"])

    card_rect = [75, 845, WIDTH - 75, 1525]
    draw.rounded_rectangle(card_rect, radius=32, fill=style["card_bg"], outline=style["card_border"], width=2)

    draw_centered_lines(draw, ["॥ संस्कृत श्लोक ॥"], font_label, 880, 8, style["accent"])
    draw.line([(WIDTH // 2 - 140, 942), (WIDTH // 2 + 140, 942)], fill=style["accent_dim"], width=2)

    font_shloka, lines, spacing, total_h = fit_text_block(
        draw, shloka["sanskrit"], FONT_SERIF_BOLD, WIDTH - 210, 420, start_size=48, min_size=32, line_spacing_ratio=0.5
    )
    y_start = 978 + max(0, (420 - total_h) // 2)
    draw_centered_lines(draw, lines, font_shloka, y_start, spacing, style["shloka_color"])

    draw_centered_lines(draw, ["सरल हिंदी अर्थ आगे सुनें..."], font_hint, 1455, 8, style["footer_color"])
    img.save(out_path)


def render_meaning_overlay(shloka: dict, style: dict, text_chunk: str, beat_idx: int, total_beats: int, out_path: Path) -> None:
    if (not features.check("raqm")) and _render_html_text_layer(
        shloka, style, out_path, mode="meaning", text_chunk=text_chunk, beat_idx=beat_idx, total_beats=total_beats
    ):
        return
    img = create_overlay_base(shloka, style)
    draw = ImageDraw.Draw(img, "RGBA")

    font_label = ImageFont.truetype(FONT_SANS_BOLD, 34)
    font_cta = ImageFont.truetype(FONT_SANS_REG, 26)
    font_cta_lat = ImageFont.truetype(FONT_LATIN_REG, 24)

    card_rect = [75, 845, WIDTH - 75, 1525]
    draw.rounded_rectangle(card_rect, radius=32, fill=style["card_bg"], outline=style["card_border"], width=2)

    label = "॥ सरल हिंदी भावार्थ ॥" if total_beats == 1 else f"॥ सरल हिंदी भावार्थ ({beat_idx}/{total_beats}) ॥"
    draw_mixed_centered(draw, label, font_label, ImageFont.truetype(FONT_LATIN_BOLD, 30), 880, style["accent"])
    draw.line([(WIDTH // 2 - 160, 942), (WIDTH // 2 + 160, 942)], fill=style["accent_dim"], width=2)

    font_meaning, lines, spacing, total_h = fit_text_block(
        draw, text_chunk, FONT_SANS_BOLD, WIDTH - 200, 440, start_size=42, min_size=28, line_spacing_ratio=0.45
    )
    y_start = 975 + max(0, (430 - total_h) // 2)
    draw_centered_lines(draw, lines, font_meaning, y_start, spacing, style["meaning_color"])

    cta_text = "हर दिन एक गीता श्लोक के लिए Subscribe करें" if beat_idx == total_beats else "अंतिम सार आगे देखें..."
    draw_mixed_centered(draw, cta_text, font_cta, font_cta_lat, 1455, style["footer_color"])
    img.save(out_path)


def _render_html_only_text(
    shloka: dict,
    style: dict,
    mode: str,
    tmp_dir: Path,
    text_chunk: str = "",
    beat_idx: int = 1,
    total_beats: int = 1,
) -> tuple[Image.Image, Image.Image, tuple[int, int]] | None:
    """
    Build (bg_rgba, text_rgba, (y_min, y_max)) for quill animation.
    Returns None if headless browser is unavailable (falls back to Pillow).
    """
    browser = _find_headless_browser()
    if not browser:
        return None

    font_serif_uri = Path(FONT_SERIF_BOLD).as_uri() if Path(FONT_SERIF_BOLD).exists() else ""
    font_sans_uri = Path(FONT_SANS_BOLD).as_uri() if Path(FONT_SANS_BOLD).exists() else ""

    if mode == "hook":
        bg_img = _build_cutout_bg(style)
        hook_q = get_hook_question(shloka)
        chrome_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'GitaSans'; src:url('{font_sans_uri}'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
html, body {{ width:{WIDTH}px; height:{HEIGHT}px; overflow:hidden; background:transparent;
  font-family:'GitaSans','Nirmala UI','Noto Sans Devanagari',sans-serif; }}
.pill {{ position:absolute; top:200px; left:50%; transform:translateX(-50%); white-space:nowrap;
  padding:14px 38px; border-radius:36px; background:{_rgba_css(style['hook_bg'])};
  border:2px solid {_rgba_css(style['accent'])}; color:{_rgba_css(style['hook_text'])};
  font-size:32px; font-weight:700; }}
.scene-border {{ position:absolute; left:{SCENE_X}px; top:{SCENE_Y}px; width:{SCENE_W}px; height:{SCENE_H}px;
  border-radius:28px; border:3px solid {_rgba_css(style['accent_dim'])}; }}
.q-card {{ position:absolute; left:75px; top:845px; width:{WIDTH - 150}px; height:640px;
  border-radius:34px; background:{_rgba_css(style['card_bg'])};
  border:3px solid {_rgba_css(style['accent'])}; }}
.hint {{ position:absolute; top:1555px; left:0; width:100%; text-align:center;
  color:{_rgba_css(style['accent'])}; font-size:32px; font-weight:600; }}
</style></head><body>
  <div class="pill">जीवन प्रश्न • गीता उत्तर</div>
  <div class="scene-border"></div>
  <div class="q-card"></div>
  <div class="hint">श्लोक और समाधान आगे सुनें...</div>
</body></html>"""
        text_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'GitaSans'; src:url('{font_sans_uri}'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
html, body {{ width:{WIDTH}px; height:{HEIGHT}px; overflow:hidden; background:transparent;
  font-family:'GitaSans','Nirmala UI','Noto Sans Devanagari',sans-serif; }}
.q-txt {{ position:absolute; left:115px; top:875px; width:{WIDTH - 230}px; height:580px;
  display:flex; align-items:center; justify-content:center; text-align:center;
  color:{_rgba_css(style['shloka_color'])}; font-size:50px; line-height:1.48; font-weight:700; }}
</style></head><body><div class="q-txt"><div>{html.escape(hook_q)}</div></div></body></html>"""
        y_band = (875, 1465)
    else:
        bg_img = _build_cutout_bg(style)
        badge_text = f"श्रीमद्भगवद्गीता  •  अध्याय {shloka['chapter']}, श्लोक {shloka['verse']}"
        ch_name = shloka.get("chapter_name_hi", "")
        footer_text = f"{CHANNEL_NAME}  •  {CHANNEL_HANDLE}"

        if mode == "shloka":
            hook_text = HOOK_PILLS[(max(1, int(shloka.get("order", 1))) - 1) % len(HOOK_PILLS)]
            hook_html = f'<div class="hook">{html.escape(hook_text)}</div>'
            card_label = "॥ संस्कृत श्लोक ॥"
            body_html = "<br>".join(html.escape(l) for l in shloka["sanskrit"].split("\n"))
            body_cls = "shloka-body"
            bottom_hint = "सरल हिंदी अर्थ आगे सुनें..."
        elif mode == "saar":
            hook_html = ""
            card_label = "॥ जीवन सार (दैनिक जीवन में उपयोग) ॥"
            body_html = html.escape(text_chunk)
            body_cls = "meaning-body"
            bottom_hint = "कमेंट में लिखें — जय श्री कृष्ण 🙏"
        else:
            hook_html = ""
            card_label = "॥ सरल हिंदी भावार्थ ॥" if total_beats == 1 else f"॥ सरल हिंदी भावार्थ ({beat_idx}/{total_beats}) ॥"
            body_html = html.escape(text_chunk)
            body_cls = "meaning-body"
            bottom_hint = "अंतिम जीवन सार आगे सुनें..." if beat_idx == total_beats else "अंतिम सार आगे देखें..."

        chrome_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'GitaSans'; src:url('{font_sans_uri}'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
html, body {{ width:{WIDTH}px; height:{HEIGHT}px; overflow:hidden; background:transparent;
  font-family:'GitaSans','Nirmala UI','Noto Sans Devanagari',sans-serif; }}
.badge {{ position:absolute; top:155px; left:50%; transform:translateX(-50%); white-space:nowrap;
  padding:12px 38px; border-radius:34px; background:{_rgba_css(style['badge_bg'])};
  border:2px solid {_rgba_css(style['accent_dim'])}; color:{_rgba_css(style['accent'])}; font-size:32px; font-weight:700; }}
.ch-name {{ position:absolute; top:232px; left:0; width:100%; text-align:center; color:#F8F1E4; font-size:34px; font-weight:700; }}
.scene-border {{ position:absolute; left:{SCENE_X}px; top:{SCENE_Y}px; width:{SCENE_W}px; height:{SCENE_H}px;
  border-radius:28px; border:3px solid {_rgba_css(style['accent_dim'])}; }}
.hook {{ position:absolute; top:782px; left:50%; transform:translateX(-50%); white-space:nowrap;
  padding:8px 30px; border-radius:22px; background:{_rgba_css(style['hook_bg'])};
  border:2px solid {_rgba_css(style['accent'])}; color:{_rgba_css(style['hook_text'])}; font-size:27px; font-weight:700; z-index:2; }}
.card {{ position:absolute; left:75px; top:845px; width:{WIDTH - 150}px; height:680px; border-radius:32px;
  background:{_rgba_css(style['card_bg'])}; border:2px solid {_rgba_css(style['card_border'])};
  display:flex; flex-direction:column; align-items:center; padding:32px 44px 26px 44px; text-align:center; }}
.card-label {{ color:{_rgba_css(style['accent'])}; font-size:34px; font-weight:700; }}
.div-line {{ width:300px; height:2px; background:{_rgba_css(style['accent_dim'])}; margin:16px 0 18px 0; }}
.spacer {{ flex:1; }}
.bottom-hint {{ color:{_rgba_css(style['footer_color'])}; font-size:26px; margin-top:12px; }}
.footer {{ position:absolute; top:1562px; left:0; width:100%; text-align:center; color:#F5C76B; font-size:29px; font-weight:500; }}
</style></head><body>
  <div class="badge">{html.escape(badge_text)}</div>
  <div class="ch-name">{html.escape(ch_name)}</div>
  <div class="scene-border"></div>
  {hook_html}
  <div class="card">
    <div class="card-label">{html.escape(card_label)}</div>
    <div class="div-line"></div>
    <div class="spacer"></div>
    <div class="bottom-hint">{html.escape(bottom_hint)}</div>
  </div>
  <div class="footer">{html.escape(footer_text)}</div>
</body></html>"""

        text_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'GitaSerif'; src:url('{font_serif_uri}'); }}
@font-face {{ font-family:'GitaSans'; src:url('{font_sans_uri}'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
html, body {{ width:{WIDTH}px; height:{HEIGHT}px; overflow:hidden; background:transparent;
  font-family:'GitaSans','Nirmala UI','Noto Sans Devanagari',sans-serif; }}
.shloka-body {{ position:absolute; left:115px; top:965px; width:{WIDTH - 230}px; height:470px;
  display:flex; align-items:center; justify-content:center; text-align:center;
  font-family:'GitaSerif','GitaSans','Nirmala UI',serif; color:{_rgba_css(style['shloka_color'])};
  font-size:44px; line-height:1.58; font-weight:700; }}
.meaning-body {{ position:absolute; left:115px; top:965px; width:{WIDTH - 230}px; height:470px;
  display:flex; align-items:center; justify-content:center; text-align:center;
  color:{_rgba_css(style['meaning_color'])}; font-size:38px; line-height:1.52; font-weight:700; }}
</style></head><body><div class="{body_cls}"><div>{body_html}</div></div></body></html>"""
        y_band = (965, 1445)

    def _shot(doc: str, tag: str) -> Image.Image:
        hf = tmp_dir / f"{mode}_{beat_idx}_{tag}.html"
        pf = tmp_dir / f"{mode}_{beat_idx}_{tag}.png"
        hf.write_text(doc, encoding="utf-8")
        try:
            subprocess.run(
                [
                    browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--default-background-color=00000000", f"--window-size={WIDTH},{HEIGHT}",
                    f"--screenshot={pf}", hf.as_uri(),
                ],
                check=True, capture_output=True,
            )
            return Image.open(pf).convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        finally:
            hf.unlink(missing_ok=True)
            pf.unlink(missing_ok=True)

    chrome_layer = _shot(chrome_html, "chrome")
    text_layer = _shot(text_html, "text")
    full_bg = Image.alpha_composite(bg_img, chrome_layer)
    return full_bg, text_layer, y_band


def render_stage_layers(
    shloka: dict,
    style: dict,
    mode: str,
    tmp_dir: Path,
    text_chunk: str = "",
    beat_idx: int = 1,
    total_beats: int = 1,
) -> tuple[Image.Image, Image.Image, list[tuple[int, int, int, int]]]:
    """Return (bg_rgba, text_rgba, line_boxes) for animated Peacock Feather Quill writing."""
    if not features.check("raqm"):
        res = _render_html_only_text(shloka, style, mode, tmp_dir, text_chunk, beat_idx, total_beats)
        if res is not None:
            full_bg, text_layer, (y0, y1) = res
            return full_bg, text_layer, detect_text_lines(text_layer, y0, y1)

    # Pillow + libraqm path (GitHub Actions Ubuntu)
    text_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(text_layer, "RGBA")
    if mode == "hook":
        bg_img = _build_cutout_bg(style)
        draw = ImageDraw.Draw(bg_img, "RGBA")
        draw.rounded_rectangle([SCENE_X, SCENE_Y, SCENE_X + SCENE_W, SCENE_Y + SCENE_H], radius=28, outline=style["accent_dim"], width=3)
        font_pill = ImageFont.truetype(FONT_SANS_BOLD, 32)
        font_hint = ImageFont.truetype(FONT_SANS_REG, 32)
        pill_txt = "जीवन प्रश्न • गीता उत्तर"
        pw = draw.textbbox((0, 0), pill_txt, font=font_pill)[2]
        draw.rounded_rectangle([(WIDTH - pw) // 2 - 38, 200, (WIDTH + pw) // 2 + 38, 270], radius=34, fill=style["hook_bg"], outline=style["accent"], width=2)
        draw_centered_lines(draw, [pill_txt], font_pill, 214, 0, style["hook_text"])
        draw.rounded_rectangle([75, 845, WIDTH - 75, 1485], radius=34, fill=style["card_bg"], outline=style["accent"], width=3)
        draw_centered_lines(draw, ["श्लोक और समाधान आगे सुनें..."], font_hint, 1555, 8, style["accent"])
        font_q, lines, spacing, total_h = fit_text_block(tdraw, get_hook_question(shloka), FONT_SANS_BOLD, WIDTH - 230, 560, 50, 34, 0.48)
        draw_centered_lines(tdraw, lines, font_q, 875 + max(0, (560 - total_h) // 2), spacing, style["shloka_color"])
        return bg_img, text_layer, detect_text_lines(text_layer, 865, 1475)

    bg_img = create_overlay_base(shloka, style)
    draw = ImageDraw.Draw(bg_img, "RGBA")
    font_label = ImageFont.truetype(FONT_SANS_BOLD, 34)
    font_hint = ImageFont.truetype(FONT_SANS_REG, 26)
    draw.rounded_rectangle([75, 845, WIDTH - 75, 1525], radius=32, fill=style["card_bg"], outline=style["card_border"], width=2)
    if mode == "shloka":
        font_hook = ImageFont.truetype(FONT_SANS_BOLD, 28)
        hook_text = HOOK_PILLS[(max(1, int(shloka.get("order", 1))) - 1) % len(HOOK_PILLS)]
        hw = draw.textbbox((0, 0), hook_text, font=font_hook)[2]
        draw.rounded_rectangle([(WIDTH - hw) // 2 - 28, 782, (WIDTH + hw) // 2 + 28, 830], radius=22, fill=style["hook_bg"], outline=style["accent"], width=2)
        draw_centered_lines(draw, [hook_text], font_hook, 788, 0, style["hook_text"])
        draw_centered_lines(draw, ["॥ संस्कृत श्लोक ॥"], font_label, 880, 8, style["accent"])
        draw.line([(WIDTH // 2 - 140, 942), (WIDTH // 2 + 140, 942)], fill=style["accent_dim"], width=2)
        draw_centered_lines(draw, ["सरल हिंदी अर्थ आगे सुनें..."], font_hint, 1455, 8, style["footer_color"])
        font_s, lines, spacing, total_h = fit_text_block(tdraw, shloka["sanskrit"], FONT_SERIF_BOLD, WIDTH - 210, 420, 48, 32, 0.5)
        draw_centered_lines(tdraw, lines, font_s, 978 + max(0, (420 - total_h) // 2), spacing, style["shloka_color"])
    elif mode == "saar":
        draw_centered_lines(draw, ["॥ जीवन सार (दैनिक जीवन में उपयोग) ॥"], ImageFont.truetype(FONT_SANS_BOLD, 32), 880, 8, style["accent"])
        draw.line([(WIDTH // 2 - 200, 942), (WIDTH // 2 + 200, 942)], fill=style["accent_dim"], width=2)
        draw_centered_lines(draw, ["कमेंट में लिखें — जय श्री कृष्ण 🙏"], font_hint, 1455, 8, style["footer_color"])
        font_m, lines, spacing, total_h = fit_text_block(tdraw, text_chunk, FONT_SANS_BOLD, WIDTH - 200, 430, 42, 28, 0.46)
        draw_centered_lines(tdraw, lines, font_m, 975 + max(0, (430 - total_h) // 2), spacing, style["meaning_color"])
    else:
        label = "॥ सरल हिंदी भावार्थ ॥" if total_beats == 1 else f"॥ सरल हिंदी भावार्थ ({beat_idx}/{total_beats}) ॥"
        draw_mixed_centered(draw, label, font_label, ImageFont.truetype(FONT_LATIN_BOLD, 30), 880, style["accent"])
        draw.line([(WIDTH // 2 - 160, 942), (WIDTH // 2 + 160, 942)], fill=style["accent_dim"], width=2)
        hint = "अंतिम जीवन सार आगे सुनें..." if beat_idx == total_beats else "अंतिम सार आगे देखें..."
        draw_centered_lines(draw, [hint], font_hint, 1455, 8, style["footer_color"])
        font_m, lines, spacing, total_h = fit_text_block(tdraw, text_chunk, FONT_SANS_BOLD, WIDTH - 200, 440, 42, 28, 0.45)
        draw_centered_lines(tdraw, lines, font_m, 975 + max(0, (430 - total_h) // 2), spacing, style["meaning_color"])
    return bg_img, text_layer, detect_text_lines(text_layer, 960, 1450)


def get_thumb_headline(shloka: dict) -> tuple[str, str]:
    """Return a punchy 2-line (3-5 word) Hindi poster headline for 9:16 thumbnails."""
    curated = get_curated_entry(shloka)
    if curated:
        # e.g. "फल की चिंता छोड़ो 🙏 Krishna Karma Quote" -> "फल की" / "चिंता छोड़ो!"
        short = curated[2].split("🙏")[0].strip()
        words = short.split()
        if len(words) >= 3:
            mid = len(words) // 2
            return " ".join(words[:mid]), " ".join(words[mid:]) + ("!" if not words[-1].endswith(("!", "?")) else "")
        return short, "गीता का रहस्य!"

    meaning = clean_hindi_meaning(shloka.get("hindi_meaning", ""))
    clause = re.split(r"[।?!,]", meaning)[0].strip()
    words = [w for w in clause.split() if w][:5]
    if len(words) >= 3:
        mid = len(words) // 2
        return " ".join(words[:mid]), " ".join(words[mid:]) + "!"
    return f"गीता अध्याय {shloka['chapter']}", f"श्लोक {shloka['verse']} सार!"


def generate_9x16_thumbnail(shloka: dict, style: dict, scene_path: Path, out_thumb: Path, tmp_dir: Path) -> Path:
    """
    Generate a high-CTR full-bleed 9:16 (1080x1920) poster thumbnail matching
    the top 3D-gold / crimson-white viral Shorts style + A/B variant.
    """
    src = Image.open(scene_path).convert("RGB")
    scale = max(WIDTH / src.width, HEIGHT / src.height)
    nw, nh = int(round(src.width * scale)), int(round(src.height * scale))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - WIDTH) // 2
    y0 = (nh - HEIGHT) // 2
    canvas = resized.crop((x0, y0, x0 + WIDTH, y0 + HEIGHT)).convert("RGBA")

    # Strong top gradient scrim for 3D poster headline + subtle bottom vignette
    scrim = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scrim, "RGBA")
    for y in range(740):
        a = int(225 * (1.0 - y / 740.0) ** 1.15)
        sdraw.line([(0, y), (WIDTH, y)], fill=(8, 10, 18, a))
    for y in range(HEIGHT - 280, HEIGHT):
        t = (y - (HEIGHT - 280)) / 280.0
        a = int(165 * (t ** 1.3))
        sdraw.line([(0, y), (WIDTH, y)], fill=(8, 10, 18, a))
    canvas = Image.alpha_composite(canvas, scrim)

    line1, line2 = get_thumb_headline(shloka)
    sub_label = f"श्रीमद् भगवद् गीता | अध्याय {shloka['chapter']} • श्लोक {shloka['verse']}"
    # A/B thumbnail style: odd orders = 3D Gold Poster, even orders = Crimson-White Drama
    is_gold = (int(shloka.get("order", 1)) % 2 == 1)

    browser = _find_headless_browser()
    if (not features.check("raqm")) and browser:
        font_disp_uri = Path(FONT_DISPLAY).as_uri() if Path(FONT_DISPLAY).exists() else ""
        font_sans_uri = Path(FONT_SANS_BOLD).as_uri() if Path(FONT_SANS_BOLD).exists() else ""
        max_chars = max(len(line1), len(line2))
        hl_size = 112 if max_chars <= 10 else (98 if max_chars <= 14 else 84)
        if is_gold:
            l1_css = "color:#FFD646;"
            l2_css = "color:#FFBE2E;"
        else:
            l1_css = "color:#FFFFFF;"
            l2_css = "color:#FF3B24;"

        thumb_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'GitaDisplay'; src:url('{font_disp_uri}'); }}
@font-face {{ font-family:'GitaBold'; src:url('{font_sans_uri}'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
html, body {{ width:{WIDTH}px; height:{HEIGHT}px; overflow:hidden; background:transparent; }}
.top-wrap {{
  position:absolute; top:42px; left:28px; right:28px; padding:16px 12px;
  display:flex; flex-direction:column; align-items:center; text-align:center;
}}
.hl-wrap {{
  display:flex; flex-direction:column; align-items:center;
  font-family:'GitaDisplay','GitaBold','Nirmala UI',serif;
  line-height:1.24; padding:18px 20px 8px 20px;
}}
.l1, .l2 {{
  font-size:{hl_size}px; font-weight:400; letter-spacing:0.5px;
  padding:8px 16px; white-space:nowrap; paint-order:stroke fill;
  filter:drop-shadow(0 4px 0 #3A1800) drop-shadow(0 8px 0 #1A0800) drop-shadow(0 14px 26px rgba(0,0,0,0.95));
  -webkit-text-stroke:6px #1E0B00;
}}
.l1 {{ {l1_css} }}
.l2 {{ {l2_css} margin-top:2px; }}
.ribbon {{
  margin-top:16px; display:inline-flex; align-items:center; gap:16px;
  padding:10px 30px; border-radius:32px;
  background:rgba(16,12,8,0.82); border:2px solid rgba(245,199,107,0.8);
  box-shadow:0 6px 20px rgba(0,0,0,0.75);
  font-family:'GitaBold','Nirmala UI',sans-serif;
}}
.dot {{ width:34px; height:2px; background:linear-gradient(90deg,transparent,#F5C76B); }}
.dot.r {{ background:linear-gradient(90deg,#F5C76B,transparent); }}
.sub {{ color:#FFF0C2; font-size:30px; font-weight:700; white-space:nowrap; }}
</style></head><body>
  <div class="top-wrap">
    <div class="hl-wrap">
      <div class="l1">{html.escape(line1)}</div>
      <div class="l2">{html.escape(line2)}</div>
    </div>
    <div class="ribbon">
      <div class="dot"></div>
      <div class="sub">{html.escape(sub_label)}</div>
      <div class="dot r"></div>
    </div>
  </div>
</body></html>"""
        hf = tmp_dir / "thumb_9x16.html"
        pf = tmp_dir / "thumb_9x16.png"
        hf.write_text(thumb_html, encoding="utf-8")
        try:
            subprocess.run(
                [
                    browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--default-background-color=00000000", f"--window-size={WIDTH},{HEIGHT}",
                    f"--screenshot={pf}", hf.as_uri(),
                ],
                check=True, capture_output=True,
            )
            fg = Image.open(pf).convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
            canvas = Image.alpha_composite(canvas, fg)
        finally:
            hf.unlink(missing_ok=True)
            pf.unlink(missing_ok=True)
    else:
        draw = ImageDraw.Draw(canvas, "RGBA")
        max_chars = max(len(line1), len(line2))
        hl_size = 104 if max_chars <= 10 else (92 if max_chars <= 14 else 78)
        f_hl = ImageFont.truetype(FONT_DISPLAY, hl_size)
        c_l1 = (255, 224, 110) if is_gold else (255, 255, 255)
        c_l2 = (255, 198, 60) if is_gold else (255, 72, 48)
        for ln, y_pos, col in ((line1, 64, c_l1), (line2, 64 + hl_size + 14, c_l2)):
            bw = draw.textbbox((0, 0), ln, font=f_hl)[2]
            x = (WIDTH - bw) // 2
            draw.text((x, y_pos), ln, font=f_hl, fill=col, stroke_width=5, stroke_fill=(28, 10, 0))
        f_sub = ImageFont.truetype(FONT_SANS_BOLD, 30)
        sw = draw.textbbox((0, 0), sub_label, font=f_sub)[2]
        y_rib = 64 + (hl_size + 14) * 2 + 20
        draw.rounded_rectangle([(WIDTH - sw) // 2 - 36, y_rib, (WIDTH + sw) // 2 + 36, y_rib + 58], radius=29, fill=(16, 12, 8, 215), outline=(245, 199, 107, 220), width=2)
        draw_centered_lines(draw, [sub_label], f_sub, y_rib + 11, 0, (255, 240, 194))

    poster_rgb = canvas.convert("RGB")

    # Place sharp 9:16 poster (405x720) in the center of a 1280x720 (16:9) blurred-dark canvas
    # so YouTube displays the exact 9:16 poster uncropped on both Shorts shelves & Desktop/Search.
    out_w, out_h = 1280, 720
    pw, ph = 405, 720
    bg_16x9 = Image.open(scene_path).convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)
    bg_16x9 = bg_16x9.filter(ImageFilter.GaussianBlur(radius=16)).convert("RGBA")
    bg_16x9 = Image.alpha_composite(bg_16x9, Image.new("RGBA", (out_w, out_h), (8, 8, 14, 185))).convert("RGB")
    poster_small = poster_rgb.resize((pw, ph), Image.Resampling.LANCZOS)
    bg_16x9.paste(poster_small, ((out_w - pw) // 2, 0))
    bg_16x9.save(out_thumb, "JPEG", quality=92, optimize=True)
    return out_thumb


def build_video(shloka: dict, voice: str = "hi-IN-MadhurNeural") -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    order = shloka["order"]
    ch, vs = shloka["chapter"], shloka["verse"]
    out_mp4 = OUTPUT_DIR / f"{order:03d}_gita_{ch}_{vs}.mp4"

    style = get_theme_style(order)
    scene_path = get_scene_path(shloka)
    print(f"Theme: {style['name']} | Scene: {scene_path.name}")

    hook_question = get_hook_question(shloka)
    saar_text = get_saar_text(shloka)
    beats = split_meaning_beats(shloka["hindi_meaning"])

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        hook_audio = tmp_dir / "hook.mp3"
        shloka_audio = tmp_dir / "shloka.mp3"
        meaning_audios = [tmp_dir / f"meaning_{i}.mp3" for i in range(len(beats))]
        saar_audio = tmp_dir / "saar.mp3"

        # Calm Rishi/Muni voice with tight high-retention pacing + spoken comment CTA
        pre_hook = shloka.get("hook_audio", "").strip()
        if pre_hook and Path(pre_hook).exists():
            shutil.copy2(pre_hook, hook_audio)
        else:
            synthesize_tts(hook_question, hook_audio, voice, rate="+4%", pitch="-6Hz", slow_fallback=False)

        synthesize_tts(shloka["sanskrit_tts"], shloka_audio, voice, rate="-6%", pitch="-7Hz", slow_fallback=True)
        for i, beat_text in enumerate(beats):
            synthesize_tts(beat_text, meaning_audios[i], voice, rate="+2%", pitch="-6Hz", slow_fallback=False)
        synthesize_tts(f"जीवन सार: {saar_text} कमेंट में जय श्री कृष्ण लिखें।", saar_audio, voice, rate="+2%", pitch="-6Hz", slow_fallback=False)

        d_hook_speech = get_duration(hook_audio)
        d_shloka_speech = get_duration(shloka_audio)
        d_beats_speech = [get_duration(p) for p in meaning_audios]
        d_saar_speech = get_duration(saar_audio)

        # Natural tight pauses for >80% retention
        fps = 30.0
        def _align_frames(sec: float) -> float:
            return max(1, int(round(sec * fps))) / fps

        lead_in = 0.15
        pause_after_hook = 0.30
        pause_after_shloka = 0.35
        pause_between_beats = 0.25
        pause_after_arth = 0.35
        pause_after_saar = 0.45

        d_hook = _align_frames(d_hook_speech + pause_after_hook)
        d_shloka = _align_frames(lead_in + d_shloka_speech + pause_after_shloka)
        d_beats_seg = []
        for idx, db in enumerate(d_beats_speech):
            p_after = pause_after_arth if idx == len(d_beats_speech) - 1 else pause_between_beats
            d_beats_seg.append(_align_frames(lead_in + db + p_after))
        d_saar = _align_frames(lead_in + d_saar_speech + pause_after_saar)

        seg_durations = [d_hook, d_shloka, *d_beats_seg, d_saar]
        total_dur = sum(seg_durations)
        print(
            f"Timing (s): Hook={d_hook:.2f}, Shloka={d_shloka:.2f}, "
            f"Arth={[round(x, 2) for x in d_beats_seg]}, Saar={d_saar:.2f}, Total={total_dur:.2f}"
        )

        # Build animated Peacock Feather Quill stages: Hook (with Krishna scene visible) -> Shloka -> Meaning -> Saar
        stage_specs = [
            ("hook", seg_durations[0], "", 1, 1, True),
            ("shloka", seg_durations[1], "", 1, 1, True),
        ]
        for i, beat_text in enumerate(beats):
            stage_specs.append(("meaning", seg_durations[2 + i], beat_text, i + 1, len(beats), True))
        stage_specs.append(("saar", seg_durations[-1], saar_text, 1, 1, True))

        stages: list[QuillStage] = []
        for s_mode, s_dur, s_txt, b_idx, b_tot, show_sc in stage_specs:
            bg_rgba, text_rgba, line_boxes = render_stage_layers(
                shloka, style, s_mode, tmp_dir, text_chunk=s_txt, beat_idx=b_idx, total_beats=b_tot
            )
            stages.append(
                QuillStage(
                    name=s_mode,
                    duration=s_dur,
                    bg_rgba=bg_rgba,
                    text_rgba=text_rgba,
                    lines=line_boxes,
                    show_scene=show_sc,
                )
            )

        # Mix TTS segments cleanly (no truncation!) + warm Rishi/Muni voice mastering + subtle drone
        audio_segments = [hook_audio, shloka_audio, *meaning_audios, saar_audio]
        audio_inputs: list[str] = []
        audio_filters: list[str] = []
        audio_labels: list[str] = []
        for i, (seg_a, seg_d) in enumerate(zip(audio_segments, seg_durations)):
            audio_inputs.extend(["-i", str(seg_a)])
            if i == 0:
                audio_filters.append(f"[0:a]asetpts=PTS-STARTPTS,apad=whole_dur={seg_d:.3f}[a0]")
            else:
                delay_ms = int(round(lead_in * 1000))
                audio_filters.append(
                    f"[{i}:a]adelay={delay_ms}|{delay_ms},asetpts=PTS-STARTPTS,apad=whole_dur={seg_d:.3f}[a{i}]"
                )
            audio_labels.append(f"[a{i}]")

        audio_concat = "".join(audio_labels) + f"concat=n={len(audio_labels)}:v=0:a=1[voice_raw]"
        # Warm chest resonance + clear presence + gentle ancient ashram hall warmth
        voice_master = (
            "[voice_raw]equalizer=f=125:t=q:w=1.2:g=3.5,"
            "equalizer=f=260:t=q:w=1.5:g=2.0,"
            "equalizer=f=3000:t=q:w=1.5:g=1.5,"
            "aecho=0.8:0.88:28:0.10,asplit=2[voice][voice_env]"
        )
        audio_fc = ";".join([
            *audio_filters,
            audio_concat,
            voice_master,
            f"sine=frequency=130.81:sample_rate=44100:duration={total_dur:.3f},volume=0.022[d1]",
            f"sine=frequency=196.00:sample_rate=44100:duration={total_dur:.3f},volume=0.013[d2]",
            f"[d1][d2]amix=inputs=2:duration=longest,afade=t=in:st=0:d=0.6,afade=t=out:st={max(0.5, total_dur - 0.8):.3f}:d=0.8[drone]",
            "[voice][drone]amix=inputs=2:duration=first:normalize=0[aout]",
        ])
        mixed_audio = tmp_dir / "mixed_audio.wav"
        voice_only = tmp_dir / "voice_only.wav"
        subprocess.run(
            [
                _resolve_ffmpeg(), "-y", *audio_inputs, "-filter_complex", audio_fc,
                "-map", "[aout]", "-t", f"{total_dur:.3f}", str(mixed_audio),
                "-map", "[voice_env]", "-ac", "1", "-ar", "24000", "-t", f"{total_dur:.3f}", str(voice_only),
            ],
            check=True,
            capture_output=True,
        )

        prog_hex = style["progress_hex"].replace("0x", "")
        prog_rgb = (int(prog_hex[0:2], 16), int(prog_hex[2:4], 16), int(prog_hex[4:6], 16))
        render_quill_video(
            stages=stages,
            scene_path=scene_path,
            audio_path=mixed_audio,
            out_mp4=out_mp4,
            ffmpeg_bin=_resolve_ffmpeg(),
            progress_rgb=prog_rgb,
            motion_mode=order % 3,
            voice_audio_path=voice_only,
        )
        thumb_path = out_mp4.with_suffix(".jpg")
        generate_9x16_thumbnail(shloka, style, scene_path, thumb_path, tmp_dir)
        print(f"9:16 Thumbnail ready: {thumb_path}")

    return out_mp4


def main():
    parser = argparse.ArgumentParser(description="Generate a Bhagavad Gita YouTube Short.")
    parser.add_argument("--chapter", type=int, default=None, help="Bhagavad Gita chapter number")
    parser.add_argument("--verse", type=int, default=None, help="Bhagavad Gita verse number")
    parser.add_argument("--order", type=int, default=None, help="Sequential order (1..701)")
    parser.add_argument("--advance", action="store_true", help="Advance state.json to the next shloka after generation")
    parser.add_argument("--voice", type=str, default="hi-IN-MadhurNeural", help="edge-tts Hindi voice")
    args = parser.parse_args()

    shloka = get_shloka(chapter=args.chapter, verse=args.verse, order=args.order)
    out = build_video(shloka, args.voice)
    print(f"Generated [{shloka['order']}/701] Ch.{shloka['chapter']}.{shloka['verse']}: {out}")

    if args.advance:
        state = load_state()
        completed = state.get("completed_orders", [])
        if shloka["order"] not in completed:
            completed.append(shloka["order"])
        state["completed_orders"] = completed
        state["next_order"] = shloka["order"] + 1
        save_state(state)
        print(f"State updated: next_order={state['next_order']}")


if __name__ == "__main__":
    main()
