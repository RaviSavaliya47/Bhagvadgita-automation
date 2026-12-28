#!/usr/bin/env python3
"""
Builds the complete Bhagavad Gita dataset (all 18 chapters, 700+ shlokas)
in continuous sequential order from the open-source gita/gita repository.
"""

import json
import re
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT_DIR / "data" / "shlokas.json"
STATE_FILE = ROOT_DIR / "data" / "state.json"

BASE_URL = "https://raw.githubusercontent.com/gita/gita/main/data"

# Map each chapter (1-18) to a related devotional illustration theme
CHAPTER_THEMES = {
    1: "kurukshetra_chariot",     # अर्जुनविषादयोग - Arjuna & Krishna on the chariot at Kurukshetra
    2: "kurukshetra_chariot",     # सांख्ययोग - Krishna's first teachings on the battlefield
    3: "karma_yoga",              # कर्मयोग - Selfless action & duty
    4: "divine_knowledge",        # ज्ञानकर्मसंन्यासयोग - Divine wisdom & avatar
    5: "meditation_peace",        # कर्मसंन्यासयोग - Inner peace & renunciation
    6: "meditation_peace",        # आत्मसंयमयोग - Dhyana / meditation
    7: "cosmic_divine",           # ज्ञानविज्ञानयोग - Supreme cosmic nature
    8: "cosmic_divine",           # अक्षरब्रह्मयोग - Eternal cosmic truth
    9: "bhakti_devotion",         # राजविद्याराजगुह्ययोग - Supreme devotion
    10: "cosmic_divine",          # विभूतियोग - Divine manifestations
    11: "vishwaroopa",            # विश्वरूपदर्शनयोग - Cosmic Universal Form
    12: "bhakti_devotion",        # भक्तियोग - Path of devotion
    13: "divine_knowledge",       # क्षेत्रक्षेत्रज्ञविभागयोग - Body & Soul wisdom
    14: "meditation_peace",       # गुणत्रयविभागयोग - Three Gunas & transcendence
    15: "cosmic_divine",          # पुरुषोत्तमयोग - Eternal Ashvattha tree & Supreme Being
    16: "divine_knowledge",       # दैवासुरसम्पद्विभागयोग - Divine virtues
    17: "karma_yoga",             # श्रद्धात्रयविभागयोग - Faith & right action
    18: "kurukshetra_chariot",    # मोक्षसंन्यासयोग - Final liberation & Gita conclusion
}


def fetch_json(filename: str):
    url = f"{BASE_URL}/{filename}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean_sanskrit(text: str) -> str:
    # Remove trailing verse numbers like ।।1.1।। or ||1.1||
    text = re.sub(r"[।|]{1,2}\s*\d+\.\d+\s*[।|]{1,2}", "", text)
    lines = [line.strip() for line in text.replace("\xa0", " ").splitlines() if line.strip()]
    return "\n".join(lines)


def clean_hindi(text: str) -> str:
    text = text.replace("\xa0", " ")
    # Remove leading verse marker like ।।1.1।।
    text = re.sub(r"^[\s।|]*\d+\.\d+[\s।|]*", "", text.strip())
    text = re.sub(r"\s+", " ", text).strip()
    return text


def main():
    print("Fetching chapters, verses, and Hindi translations...")
    chapters = fetch_json("chapters.json")
    verses = fetch_json("verse.json")
    translations = fetch_json("translation.json")

    chapter_map = {c["chapter_number"]: c for c in chapters}

    # Prefer Swami Tejomayananda, fallback to Swami Ramsukhdas
    hindi_map = {}
    for t in translations:
        if t.get("lang") == "hindi" and t.get("authorName") == "Swami Tejomayananda":
            hindi_map[t["verse_id"]] = clean_hindi(t["description"])
    for t in translations:
        if t.get("lang") == "hindi" and t["verse_id"] not in hindi_map:
            hindi_map[t["verse_id"]] = clean_hindi(t["description"])

    verses_sorted = sorted(verses, key=lambda v: (v["chapter_number"], v["verse_number"]))

    dataset = []
    for idx, v in enumerate(verses_sorted, start=1):
        ch = v["chapter_number"]
        vs = v["verse_number"]
        ch_info = chapter_map.get(ch, {})
        sanskrit = clean_sanskrit(v["text"])
        sanskrit_tts = sanskrit.replace("\n", "। ").replace("।।", "॥")
        hindi = hindi_map.get(v["id"], "")

        dataset.append({
            "order": idx,
            "chapter": ch,
            "verse": vs,
            "chapter_name_hi": ch_info.get("name", f"अध्याय {ch}"),
            "title_hi": ch_info.get("name_meaning", ch_info.get("name", "")),
            "sanskrit": sanskrit,
            "sanskrit_tts": sanskrit_tts,
            "hindi_meaning": hindi,
            "theme": CHAPTER_THEMES.get(ch, "kurukshetra_chariot"),
        })

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)

    if not STATE_FILE.exists():
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"next_order": 1, "completed_orders": []}, f, indent=2)

    print(f"Saved {len(dataset)} shlokas to {DATA_FILE}")


if __name__ == "__main__":
    main()
