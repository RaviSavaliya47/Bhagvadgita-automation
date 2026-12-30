#!/usr/bin/env python3
"""
YouTube Shorts SEO & Metadata Optimizer for Bhagavad Gita Shorts.
Generates unique, high-CTR titles (Hindi + Hinglish/English), keyword-rich
descriptions, and trending Bhagavad Gita tags for Shorts & Search discovery.
"""


def _extract_shloka_hook(shloka: dict) -> str:
    """Use a short, meaningful Hindi hook instead of repetitive generic titles."""
    hook = (shloka.get("hook_question") or "").strip()
    if hook:
        return hook[:46].rstrip(" ?।,")
    # Fallback: first meaningful phrase of Hindi meaning
    meaning = (shloka.get("hindi_meaning") or "").strip()
    if meaning:
        snippet = meaning.split("।")[0].split(",")[0].strip()
        if len(snippet) > 42:
            snippet = snippet[:40].rsplit(" ", 1)[0]
        return snippet
    return shloka.get("chapter_name_hi", f"अध्याय {shloka['chapter']}")


def build_metadata(shloka: dict) -> dict:
    ch = shloka["chapter"]
    vs = shloka["verse"]
    ch_name = shloka.get("chapter_name_hi", f"अध्याय {ch}")
    sanskrit = shloka["sanskrit"].strip()
    meaning = shloka["hindi_meaning"].strip()
    hook = _extract_shloka_hook(shloka)

    # Combine Hindi hook + trending English/Hinglish keyword "Bhagavad Gita" under 95 chars
    title = f"{hook} | Bhagavad Gita {ch}.{vs} 🙏 #shorts #bhagavadgita"
    if len(title) > 96:
        title = f"Bhagavad Gita {ch}.{vs} ({ch_name}) 🙏 | Hindi Meaning #shorts #bhagavadgita"
    if len(title) > 96:
        title = f"Bhagavad Gita Chapter {ch} Verse {vs} in Hindi 🙏 #shorts #bhagavadgita"

    description = (
        f"Bhagavad Gita Chapter {ch}, Verse {vs} ({ch_name}) — Sanskrit Shloka & Hindi Meaning 🙏\n"
        f"श्रीमद्भगवद्गीता — अध्याय {ch}, श्लोक {vs}\n\n"
        f"॥ संस्कृत श्लोक ॥\n{sanskrit}\n\n"
        f"॥ सरल हिंदी भावार्थ ॥\n{meaning}\n\n"
        f"हर दिन एक गीता श्लोक सुनने और जीवन में शांति पाने के लिए Subscribe करें 🙏\n"
        f"Channel: https://www.youtube.com/@gitasaarhindi-1\n\n"
        f"#BhagavadGita #Bhagvadgita #Shorts #YouTubeShorts #Krishna #GitaUpdesh "
        f"#GitaShlok #KrishnaVaani #ShrimadBhagavadGita #SanatanDharma #HindiMotivation #Spiritual"
    )

    tags = [
        "Bhagavad Gita",
        "Bhagvadgita",
        "Bhagavad Gita in Hindi",
        "Bhagavad Gita Shorts",
        "Gita Shlok",
        "Gita Updesh",
        f"Bhagavad Gita Chapter {ch} Verse {vs}",
        f"Bhagavad Gita {ch}.{vs}",
        f"Gita Chapter {ch}",
        "Krishna Vaani",
        "Krishna Quotes",
        "Shrimad Bhagavad Gita",
        "Gita Saar Hindi",
        "Sanskrit Shloka",
        "Sanatan Dharma",
        "Mahabharat",
        "Daily Gita",
        "Shorts",
        "YouTube Shorts",
        "Spiritual Shorts",
    ]

    return {
        "title": title,
        "description": description,
        "tags": tags,
        "category_id": "27",  # Education
        "default_language": "hi",
        "default_audio_language": "hi",
    }
