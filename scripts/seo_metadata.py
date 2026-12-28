#!/usr/bin/env python3
"""
YouTube Shorts SEO & Metadata Optimizer for Bhagavad Gita Shorts.
Generates high-CTR titles, keyword-rich Hindi descriptions, and tags.
"""


def build_metadata(shloka: dict) -> dict:
    ch = shloka["chapter"]
    vs = shloka["verse"]
    ch_name = shloka.get("chapter_name_hi", f"अध्याय {ch}")
    sanskrit = shloka["sanskrit"].strip()
    meaning = shloka["hindi_meaning"].strip()

    # Keep title under 95 chars for full mobile Shorts visibility
    title = f"गीता अध्याय {ch} श्लोक {vs} का रहस्य 🙏 | {ch_name} #shorts #bhagavadgita"
    if len(title) > 98:
        title = f"श्रीमद्भगवद्गीता अध्याय {ch}, श्लोक {vs} 🙏 | हिंदी अर्थ #shorts #bhagavadgita"

    description = (
        f"श्रीमद्भगवद्गीता — अध्याय {ch}, श्लोक {vs} ({ch_name})\n\n"
        f"॥ संस्कृत श्लोक ॥\n{sanskrit}\n\n"
        f"॥ सरल हिंदी भावार्थ ॥\n{meaning}\n\n"
        f"हर दिन एक गीता श्लोक सुनने और जीवन में शांति पाने के लिए चैनल को Subscribe करें 🙏\n"
        f"Channel: @GitaSaarHindi\n\n"
        f"#BhagavadGita #GitaShlok #KrishnaVaani #ShrimadBhagavadGita "
        f"#SanatanDharma #HindiMotivation #GitaSaar #Shorts #YouTubeShorts #Spiritual"
    )

    tags = [
        "Bhagavad Gita",
        "Bhagavad Gita in Hindi",
        "Gita Shlok",
        f"Bhagavad Gita Chapter {ch} Verse {vs}",
        f"Gita Chapter {ch}",
        "Krishna Vaani",
        "Shrimad Bhagavad Gita",
        "Gita Saar Hindi",
        "Sanskrit Shloka",
        "Sanatan Dharma",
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
