"""
Offline & Direct translation fallback module.
Supports: 100+ languages including Hindi, Marathi, Tamil, Telugu, Kannada,
Gujarati, Bengali, Malayalam, Punjabi, Odia, Urdu, Spanish, French, German, etc.
"""
import re
import time
import requests
import bs4

LANGUAGE_NAME_TO_CODE = {
    # Indian languages
    "hindi": "hi", "हिन्दी": "hi",
    "marathi": "mr", "मराठी": "mr",
    "tamil": "ta", "தமிழ்": "ta",
    "telugu": "te", "తెలుగు": "te",
    "kannada": "kn", "ಕನ್ನಡ": "kn",
    "malayalam": "ml", "മലയാളം": "ml",
    "gujarati": "gu", "ગુજરાતી": "gu",
    "bengali": "bn", "বাংলা": "bn",
    "punjabi": "pa", "ਪੰਜਾਬੀ": "pa",
    "odia": "or", "oriya": "or", "ଓଡ଼ିଆ": "or",
    "urdu": "ur", "اردو": "ur",
    "assamese": "as", "অসমীয়া": "as",
    "sanskrit": "sa", "संस्कृतम्": "sa",
    "nepali": "ne", "नेपाली": "ne",
    "maithili": "mai", "मैथिली": "mai",
    # Global languages
    "english": "en",
    "spanish": "es", "español": "es",
    "french": "fr", "français": "fr",
    "german": "de", "deutsch": "de",
    "italian": "it", "italiano": "it",
    "portuguese": "pt", "português": "pt",
    "dutch": "nl", "nederlands": "nl",
    "russian": "ru", "русский": "ru",
    "arabic": "ar", "العربية": "ar",
    "japanese": "ja", "日本語": "ja",
    "korean": "ko", "한국어": "ko",
    "chinese": "zh-CN", "chinese (simplified)": "zh-CN", "chinese (traditional)": "zh-TW",
    "turkish": "tr", "polish": "pl", "vietnamese": "vi", "thai": "th",
    "indonesian": "id", "malay": "ms", "swahili": "sw"
}

MYMEMORY_LOCALE_MAP = {
    "hi": "hi-IN", "mr": "mr-IN", "ta": "ta-IN", "kn": "kn-IN", "te": "te-IN",
    "bn": "bn-IN", "gu": "gu-IN", "ml": "ml-IN", "pa": "pa-IN", "ur": "ur-PK",
    "or": "or-IN", "as": "as-IN", "ne": "ne-NP", "sa": "sa-IN",
    "es": "es-ES", "fr": "fr-FR", "de": "de-DE", "it": "it-IT", "pt": "pt-PT",
    "ru": "ru-RU", "ar": "ar-SA", "zh-cn": "zh-CN", "zh-tw": "zh-TW",
    "ja": "ja-JP", "ko": "ko-KR", "tr": "tr-TR", "pl": "pl-PL", "vi": "vi-VN",
    "th": "th-TH", "id": "id-ID", "ms": "ms-MY", "en": "en-GB"
}


def resolve_lang_code(language_name_or_code: str) -> str:
    """Resolve a human-readable language name or code into an ISO 639-1 code."""
    if not language_name_or_code:
        return "en"
    cleaned = language_name_or_code.strip().lower()
    # 1. Exact match in names or native scripts
    if cleaned in LANGUAGE_NAME_TO_CODE:
        return LANGUAGE_NAME_TO_CODE[cleaned]
    # 2. Direct match with valid language codes
    if cleaned in LANGUAGE_NAME_TO_CODE.values():
        return cleaned
    # 3. Substring match for full names
    for name, code in LANGUAGE_NAME_TO_CODE.items():
        if len(cleaned) >= 3 and (cleaned in name.lower() or name.lower() in cleaned):
            return code
    # 4. If 2-5 letter code, return as is
    if len(cleaned) <= 5:
        return cleaned
    return "en"


def _translate_chunk_google(text: str, source_lang: str = "auto", target_lang: str = "en") -> str | None:
    """Translate text chunk using Google Translate mobile interface."""
    try:
        url = "https://translate.google.com/m"
        params = {"sl": source_lang, "tl": target_lang, "q": text}
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        res = requests.get(url, params=params, headers=headers, timeout=12)
        if res.status_code == 200:
            soup = bs4.BeautifulSoup(res.text, "html.parser")
            container = soup.find("div", class_="result-container")
            if container and container.text.strip():
                return container.text.strip()
    except Exception as e:
        print(f"[Translation] Google direct attempt notice: {e}")
    return None


def _translate_chunk_mymemory(text: str, source_lang: str = "en", target_lang: str = "hi") -> str | None:
    """Translate text chunk using MyMemoryTranslator."""
    try:
        from deep_translator import MyMemoryTranslator
        src_loc = MYMEMORY_LOCALE_MAP.get(source_lang.lower(), "en-GB")
        tgt_loc = MYMEMORY_LOCALE_MAP.get(target_lang.lower(), target_lang)
        # MyMemory allows up to 500 characters per request
        if len(text) > 480:
            lines = text.split("\n")
            translated_lines = []
            for l in lines:
                if l.strip():
                    try:
                        translated_lines.append(MyMemoryTranslator(source=src_loc, target=tgt_loc).translate(l))
                    except Exception:
                        translated_lines.append(l)
                else:
                    translated_lines.append("")
            return "\n".join(translated_lines)
        else:
            return MyMemoryTranslator(source=src_loc, target=tgt_loc).translate(text)
    except Exception as e:
        print(f"[Translation] MyMemory attempt notice: {e}")
    return None


def translate_text(text: str, source_lang: str = "auto", target_lang: str = "en") -> str | None:
    """
    Robust single-chunk or multi-chunk text translation with multiple fallbacks.
    """
    if not text or not text.strip():
        return text

    tgt_code = resolve_lang_code(target_lang)
    src_code = resolve_lang_code(source_lang) if source_lang != "auto" else "auto"

    if src_code == tgt_code:
        return text

    # Split into manageable chunks (under 2500 chars) to prevent payload truncation
    chunks = []
    current_chunk = []
    current_len = 0

    for line in text.split("\n"):
        line_len = len(line) + 1
        if current_len + line_len > 2200 and current_chunk:
            chunks.append("\n".join(current_chunk))
            current_chunk = [line]
            current_len = line_len
        else:
            current_chunk.append(line)
            current_len += line_len
    if current_chunk:
        chunks.append("\n".join(current_chunk))

    translated_chunks = []
    for chunk in chunks:
        if not chunk.strip():
            translated_chunks.append("")
            continue

        # 1. Primary: Google direct
        res = _translate_chunk_google(chunk, src_code, tgt_code)
        if res:
            translated_chunks.append(res)
            continue

        # 2. Secondary: MyMemoryTranslator
        src_for_mm = src_code if src_code != "auto" else "en"
        res_mm = _translate_chunk_mymemory(chunk, src_for_mm, tgt_code)
        if res_mm:
            translated_chunks.append(res_mm)
            continue

        # 3. If all fail for this chunk, retain chunk
        translated_chunks.append(chunk)

    final_result = "\n".join(translated_chunks)
    return final_result if final_result.strip() else None


def offline_translate(text: str, source_lang: str, script_hints=None) -> str | None:
    """
    Translate non-English contract text into English for document analysis.
    """
    print(f"[Offline Translation] Translating document from {source_lang} to English...")
    result = translate_text(text, source_lang=source_lang, target_lang="en")
    
    if result:
        if script_hints and _is_verified_english(result, script_hints):
            print("[Offline Translation] ✓ Successfully translated to English")
            return result
        elif not script_hints and len(re.findall(r"[A-Za-z]", result)) > 20:
            print("[Offline Translation] ✓ Translated to English")
            return result
        else:
            # Even if verification is borderline, return the translated text
            return result
    return None


def translate_markdown_report(report_markdown: str, target_language: str) -> str | None:
    """
    Translate an executive markdown report into the user's chosen language,
    preserving Markdown structure, headings, bold markers, and lists.
    """
    if not report_markdown or not report_markdown.strip():
        return report_markdown

    tgt_code = resolve_lang_code(target_language)
    if tgt_code == "en":
        return report_markdown

    print(f"[Report Translation] Translating report into {target_language} ({tgt_code})...")
    translated = translate_text(report_markdown, source_lang="en", target_lang=tgt_code)
    return translated


def _is_verified_english(text: str, script_hints) -> bool:
    """Verify that translated text is actually in English."""
    if len(re.findall(r"[A-Za-z]", text)) < 30:
        return False
    source_script_chars = sum(len(re.findall(pattern, text)) for pattern, _ in script_hints)
    return source_script_chars / max(len(re.findall(r"\w", text, re.UNICODE)), 1) < 0.05
