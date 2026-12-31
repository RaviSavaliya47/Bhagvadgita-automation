#!/usr/bin/env python3
"""
YouTube Shorts SEO, Curated High-Impact Hook/Saar, and A/B Metadata Optimizer.
Targets 80%+ retention and 10K+ daily views via problem-first titles,
Hinglish/Hindi search keywords, and A/B hook/title testing.
"""

from __future__ import annotations

# High-impact, famous Bhagavad Gita shlokas prioritized for Shorts growth
# (chapter, verse): (hook_question_hi, practical_saar_hi, ab_curiosity_title)
CURATED_WISDOM: dict[tuple[int, int], tuple[str, str, str]] = {
    (2, 47): (
        "मेहनत के बाद भी फल की चिंता सताए, तो कृष्ण ने क्या कहा?",
        "आज के काम पर 100% ध्यान दें और परिणाम ईश्वर पर छोड़ दें — यही तनाव-मुक्त सफलता का सूत्र है।",
        "फल की चिंता छोड़ो 🙏 Krishna Karma Quote",
    ),
    (2, 14): (
        "बुरा समय और दुख हमेशा क्यों नहीं रहते? श्रीकृष्ण का उत्तर!",
        "सुख और दुख मौसम की तरह आते-जाते हैं; कठिन समय में धैर्य रखें, यह भी बदल जाएगा।",
        "बुरा समय कब बदलेगा? 🙏 Gita Updesh",
    ),
    (2, 20): (
        "मौत या खोने के डर से मन घबराए, तो गीता क्या सिखाती है?",
        "शरीर बदलता है पर आत्मा अमर है — डर छोड़कर निडरता से अपना कर्तव्य निभाएं।",
        "डर पर जीत कैसे पाएं? 🙏 Gita Soul Truth",
    ),
    (2, 22): (
        "बदलाव से डर लगता है? सुनिए श्रीकृष्ण का अद्भुत ज्ञान!",
        "पुराने को छोड़कर नया अपनाना ही जीवन का नियम है — बदलाव से घबराएं नहीं।",
        "जीवन का सबसे बड़ा सत्य 🙏 Krishna Vaani",
    ),
    (2, 62): (
        "गुस्सा और तनाव आपका सब कुछ कैसे बर्बाद कर देता है?",
        "क्रोध से पहले अपनी इच्छाओं और अपेक्षाओं को शांत करें, तभी बुद्धि सही निर्णय ले पाएगी।",
        "गुस्सा कैसे काबू करें? 🙏 Gita Psychology",
    ),
    (2, 63): (
        "गुस्से में लिया गया एक फैसला जीवन कैसे बिगाड़ सकता है?",
        "क्रोध आने पर तुरंत प्रतिक्रिया न दें — 10 सेकंड रुककर शांत मन से बोलें।",
        "क्रोध से बुद्धि कैसे भ्रष्ट होती है? 🙏",
    ),
    (3, 19): (
        "बिना स्वार्थ के काम करने से जीवन कैसे बदलता है?",
        "दिखावे और लालच से ऊपर उठकर अपना फर्ज़ निभाएं — सम्मान और सफलता खुद चलकर आएगी।",
        "सफलता का असली गीता नियम 🙏 Karma Yoga",
    ),
    (3, 21): (
        "लोग आपकी बात क्यों नहीं मानते? श्रीकृष्ण ने बताया असली कारण!",
        "दूसरों को उपदेश देने से पहले खुद वैसा आचरण करें — आपका कर्म ही सबसे बड़ी प्रेरणा है।",
        "असली लीडर कौन होता है? 🙏 Krishna Quote",
    ),
    (4, 7): (
        "जब अन्याय बढ़े और सब गलत लगे, तो ईश्वर क्या करते हैं?",
        "बुराई कितनी भी बड़ी लगे, अंत में जीत सत्य और धर्म की ही होती है — सही का साथ न छोड़ें।",
        "जब अधर्म बढ़े तो कृष्ण क्या करते हैं? 🙏",
    ),
    (4, 8): (
        "क्या अच्छे लोगों की रक्षा ईश्वर स्वयं करते हैं?",
        "सच्चाई के मार्ग पर चलने वालों का साथ कभी नहीं छूटता — ईमानदारी और धर्म पर टिके रहें।",
        "अच्छे लोगों का साथ कौन देता है? 🙏",
    ),
    (6, 5): (
        "अपनी किस्मत खुद कैसे बदलें? गीता का सबसे बड़ा मंत्र!",
        "कोई दूसरा आपको नहीं बचाएगा — अपने मन को अपना मित्र बनाएं, शत्रु नहीं।",
        "खुद को कैसे बदलें? 🙏 Self Mastery Gita",
    ),
    (6, 35): (
        "मन बहुत भटकता है और शांत नहीं होता? कृष्ण ने बताया उपाय!",
        "अभ्यास और वैराग्य से चंचल मन भी वश में हो जाता है — रोज़ 5 मिनट ध्यान जरूर करें।",
        "भटकते मन को शांत कैसे करें? 🙏",
    ),
    (9, 22): (
        "अगर आप अकेले और असहाय महसूस कर रहे हैं, तो यह श्लोक सुनें!",
        "जब आप सच्चे मन से ईश्वर पर भरोसा रखते हैं, तो आपकी हर जरूरत का ध्यान वे स्वयं रखते हैं।",
        "कृष्ण आपका ध्यान कैसे रखते हैं? 🙏",
    ),
    (11, 32): (
        "समय की ताकत से क्यों कोई नहीं बच सकता? गीता रहस्य!",
        "समय सबसे बलवान है — आज का हर पल व्यर्थ चिंता के बजाय अच्छे कर्म में लगाएं।",
        "समय की सबसे बड़ी सच्चाई 🙏 Vishwaroopa",
    ),
    (12, 13): (
        "श्रीकृष्ण को सबसे प्रिय इंसान कौन होता है? जानिए 3 गुण!",
        "किसी से नफरत न करें, सबके प्रति करुणा और क्षमा रखें — यही सच्ची भक्ति है।",
        "कृष्ण को कौन सबसे प्रिय है? 🙏 Bhakti",
    ),
    (18, 66): (
        "जब सारे रास्ते बंद लगें, तो श्रीकृष्ण का अंतिम वचन सुनें!",
        "सारी चिंताएं छोड़कर सच्चे मन से ईश्वर की शरण में आ जाएं — हर भय से मुक्ति मिलेगी।",
        "जब कोई रास्ता न दिखे 🙏 Gita Last Verse",
    ),
}

PRIORITY_ORDERS_PAIRS = list(CURATED_WISDOM.keys())


def get_curated_entry(shloka: dict) -> tuple[str, str, str] | None:
    return CURATED_WISDOM.get((int(shloka["chapter"]), int(shloka["verse"])))


def _extract_shloka_hook(shloka: dict) -> str:
    curated = get_curated_entry(shloka)
    if curated:
        raw = curated[0]
        return (raw[:48].rsplit(" ", 1)[0] if len(raw) > 48 else raw).rstrip(" ?।,")
    hook = (shloka.get("hook_question") or "").strip()
    if hook:
        return (hook[:46].rsplit(" ", 1)[0] if len(hook) > 46 else hook).rstrip(" ?।,")
    meaning = (shloka.get("hindi_meaning") or "").strip()
    if meaning:
        snippet = meaning.split("।")[0].split(",")[0].strip()
        if len(snippet) > 42:
            snippet = snippet[:40].rsplit(" ", 1)[0]
        return snippet
    return shloka.get("chapter_name_hi", f"अध्याय {shloka['chapter']}")


def pick_ab_variant(order: int) -> str:
    """Alternate A/B variants cleanly across uploads."""
    return "A" if order % 2 == 1 else "B"


def build_metadata(shloka: dict, ab_variant: str | None = None) -> dict:
    ch = shloka["chapter"]
    vs = shloka["verse"]
    order = int(shloka.get("order", 1))
    variant = ab_variant or pick_ab_variant(order)
    ch_name = shloka.get("chapter_name_hi", f"अध्याय {ch}")
    sanskrit = shloka["sanskrit"].strip()
    meaning = shloka["hindi_meaning"].strip()

    curated = get_curated_entry(shloka)
    if variant == "A" and curated:
        title_core = curated[2]
    else:
        hook = _extract_shloka_hook(shloka)
        title_core = f"{hook}? 🙏 | Krishna Quotes"

    title = f"{title_core} | Bhagavad Gita {ch}.{vs} #shorts #bhagavadgita"
    if len(title) > 96:
        title = f"{title_core} #shorts #bhagavadgita"
    if len(title) > 96:
        title = f"Bhagavad Gita {ch}.{vs} ({ch_name}) 🙏 | Hindi Meaning #shorts #bhagavadgita"

    saar_line = curated[1] if curated else ""
    saar_block = f"\n॥ जीवन सार ॥\n{saar_line}\n" if saar_line else ""

    description = (
        f"Bhagavad Gita Chapter {ch} Verse {vs} ({ch_name}) | Krishna Motivational Status & Hindi Meaning 🙏\n"
        f"श्रीमद्भगवद्गीता अध्याय {ch} श्लोक {vs} — संस्कृत श्लोक, हिंदी अर्थ और जीवन सार।\n\n"
        f"॥ संस्कृत श्लोक ॥\n{sanskrit}\n\n"
        f"॥ सरल हिंदी भावार्थ ॥\n{meaning}\n"
        f"{saar_block}\n"
        f"💬 कमेंट में लिखें: जय श्री कृष्ण 🙏\n"
        f"🔔 रोज़ाना गीता सार Shorts के लिए Subscribe करें: https://www.youtube.com/@gitasaarhindi-1\n\n"
        f"Keywords: krishna motivational status, gita gyan, bhagavad gita updesh in hindi, karma quotes in hindi\n"
        f"#BhagavadGita #Shorts #KrishnaVaani #GitaUpdesh #GitaSaarHindi #SanatanDharma"
    )

    tags = [
        "Bhagavad Gita",
        "Bhagavad Gita in Hindi",
        "Bhagavad Gita Shorts",
        "Krishna Motivational Status",
        "Krishna Quotes in Hindi",
        "Gita Gyan",
        "Gita Updesh",
        "Karma Quotes in Hindi",
        f"Bhagavad Gita Chapter {ch} Verse {vs}",
        f"Bhagavad Gita {ch}.{vs}",
        "Krishna Vaani",
        "Shrimad Bhagavad Gita",
        "Gita Saar Hindi",
        "Sanskrit Shloka",
        "Sanatan Dharma",
        "Shri Krishna Status",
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
        "ab_variant": variant,
    }
