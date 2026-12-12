/**
 * Multilingual Text-to-Speech (TTS) Engine for Lex AI
 * 
 * Supports:
 * - Tamil (ta-IN), Kannada (kn-IN), Malayalam (ml-IN)
 * - Hindi (hi-IN), Telugu (te-IN), Bengali (bn-IN), Marathi (mr-IN)
 * - Gujarati (gu-IN), Punjabi (pa-IN), Odia (or-IN), Assamese (as-IN), Urdu (ur-PK)
 * - English (en-IN / en-US) & Global Languages (Spanish, French, German, Arabic, Japanese, etc.)
 * 
 * Architecture:
 * 1. Live DOM extraction from the currently rendered #report-container element.
 * 2. Centralized language-to-locale mapping.
 * 3. Dynamic browser voice detection with onvoiceschanged handling.
 * 4. Dual-mode synthesis: Uses native client-side SpeechSynthesis when a native voice
 *    is installed; seamlessly falls back to native cloud audio (gTTS) for languages like
 *    Tamil, Kannada, or Malayalam if the host OS/browser lacks local voice packs.
 * 5. Full lifecycle button toggling (Listen to Summary <-> ⏹ Stop) & language reset.
 */

// Centralized Language to BCP-47 Speech Locale Map
const speechLanguageMap = {
  // Indian Languages
  "English": "en-IN",
  "Hindi": "hi-IN",
  "Tamil": "ta-IN",
  "Kannada": "kn-IN",
  "Malayalam": "ml-IN",
  "Telugu": "te-IN",
  "Bengali": "bn-IN",
  "Marathi": "mr-IN",
  "Gujarati": "gu-IN",
  "Punjabi": "pa-IN",
  "Odia": "or-IN",
  "Oriya": "or-IN",
  "Assamese": "as-IN",
  "Urdu": "ur-PK",
  "Sanskrit": "sa-IN",
  "Nepali": "ne-NP",

  // Lowercase & shortcode aliases
  "english": "en-IN", "en": "en-IN", "en-in": "en-IN", "en-us": "en-US",
  "hindi": "hi-IN", "hi": "hi-IN", "hi-in": "hi-IN", "हिन्दी": "hi-IN",
  "tamil": "ta-IN", "ta": "ta-IN", "ta-in": "ta-IN", "தமிழ்": "ta-IN",
  "kannada": "kn-IN", "kn": "kn-IN", "kn-in": "kn-IN", "ಕನ್ನಡ": "kn-IN",
  "malayalam": "ml-IN", "ml": "ml-IN", "ml-in": "ml-IN", "മലയാളം": "ml-IN",
  "telugu": "te-IN", "te": "te-IN", "te-in": "te-IN", "తెలుగు": "te-IN",
  "bengali": "bn-IN", "bn": "bn-IN", "bn-in": "bn-IN", "বাংলা": "bn-IN",
  "marathi": "mr-IN", "mr": "mr-IN", "mr-in": "mr-IN", "मराठी": "mr-IN",
  "gujarati": "gu-IN", "gu": "gu-IN", "gu-in": "gu-IN", "ગુજરાતી": "gu-IN",
  "punjabi": "pa-IN", "pa": "pa-IN", "pa-in": "pa-IN", "ਪੰਜਾਬੀ": "pa-IN",
  "odia": "or-IN", "or": "or-IN", "or-in": "or-IN", "ଓଡ଼ିଆ": "or-IN",
  "urdu": "ur-PK", "ur": "ur-PK", "ur-pk": "ur-PK", "اردو": "ur-PK",

  // Global Languages
  "Spanish": "es-ES", "spanish": "es-ES", "es": "es-ES",
  "French": "fr-FR", "french": "fr-FR", "fr": "fr-FR",
  "German": "de-DE", "german": "de-DE", "de": "de-DE",
  "Italian": "it-IT", "italian": "it-IT", "it": "it-IT",
  "Portuguese": "pt-PT", "portuguese": "pt-PT", "pt": "pt-PT",
  "Russian": "ru-RU", "russian": "ru-RU", "ru": "ru-RU",
  "Arabic": "ar-SA", "arabic": "ar-SA", "ar": "ar-SA",
  "Japanese": "ja-JP", "japanese": "ja-JP", "ja": "ja-JP",
  "Korean": "ko-KR", "korean": "ko-KR", "ko": "ko-KR",
  "Chinese": "zh-CN", "chinese": "zh-CN", "zh": "zh-CN", "zh-cn": "zh-CN"
};

// Short ISO codes for server-side audio fallback
const shortCodeMap = {
  "ta-IN": "ta", "kn-IN": "kn", "ml-IN": "ml", "hi-IN": "hi",
  "te-IN": "te", "bn-IN": "bn", "mr-IN": "mr", "gu-IN": "gu",
  "pa-IN": "pa", "or-IN": "or", "ur-PK": "ur", "en-IN": "en",
  "en-US": "en", "es-ES": "es", "fr-FR": "fr", "de-DE": "de",
  "it-IT": "it", "pt-PT": "pt", "ru-RU": "ru", "ar-SA": "ar",
  "ja-JP": "ja", "ko-KR": "ko", "zh-CN": "zh-CN"
};

// State Variables
let selectedLanguage = "English";
let currentSpeechLocale = "en-IN";
let availableVoices = [];
let isSpeaking = false;
let currentButton = null;
let currentAudio = null; // HTML5 Audio instance for fallback playback
let utteranceQueue = [];
let currentUtteranceIndex = 0;

/**
 * Voice loader handling browser initialization and onvoiceschanged events.
 */
function loadVoices() {
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    availableVoices = window.speechSynthesis.getVoices() || [];
  }
}
loadVoices();

if (typeof window !== "undefined" && "speechSynthesis" in window) {
  window.speechSynthesis.onvoiceschanged = () => {
    loadVoices();
  };
}

/**
 * Resolve any language name, label, or code to a standard speech locale tag.
 */
function resolveSpeechLocale(lang) {
  if (!lang) return "en-IN";
  const trimmed = String(lang).trim();
  if (speechLanguageMap[trimmed]) {
    return speechLanguageMap[trimmed];
  }
  const lower = trimmed.toLowerCase();
  if (speechLanguageMap[lower]) {
    return speechLanguageMap[lower];
  }
  for (const [k, v] of Object.entries(speechLanguageMap)) {
    if (lower.includes(k.toLowerCase()) || k.toLowerCase().includes(lower)) {
      return v;
    }
  }
  return "en-IN";
}

/**
 * Find the most suitable voice for the given language code.
 */
function getBestVoice(languageCode) {
  if (!availableVoices.length && "speechSynthesis" in window) {
    loadVoices();
  }
  if (!availableVoices.length) return null;

  const target = (languageCode || currentSpeechLocale || "en-IN").toLowerCase().replace("_", "-");
  const languagePrefix = target.split("-")[0];

  // 1. Exact match (e.g. ta-IN, kn-IN, ml-IN, hi-IN)
  let voice = availableVoices.find(
    v => v.lang && v.lang.toLowerCase().replace("_", "-") === target
  );
  if (voice) return voice;

  // 2. Prefix match (e.g. startsWith 'ta', 'kn', 'ml', 'hi')
  voice = availableVoices.find(
    v => v.lang && v.lang.toLowerCase().replace("_", "-").startsWith(languagePrefix)
  );
  if (voice) return voice;

  // 3. Name match for regional voice names in browser voice lists
  const nameKeywords = {
    "ta": ["tamil", "valluvar"],
    "kn": ["kannada", "gagan"],
    "ml": ["malayalam", "midhun"],
    "hi": ["hindi", "kalpana", "hemant"],
    "te": ["telugu", "mohan"],
    "mr": ["marathi", "aarohi"],
    "bn": ["bengali", "bashkar"],
    "gu": ["gujarati", "dhwani"]
  };

  if (nameKeywords[languagePrefix]) {
    voice = availableVoices.find(v => {
      const vName = (v.name || "").toLowerCase();
      return nameKeywords[languagePrefix].some(kw => vName.includes(kw));
    });
    if (voice) return voice;
  }

  // 4. English fallback match only if requested language is English
  if (languagePrefix === "en") {
    voice = availableVoices.find(v => v.lang && v.lang.toLowerCase().includes("en-in")) ||
            availableVoices.find(v => v.lang && v.lang.toLowerCase().includes("en-us")) ||
            availableVoices.find(v => v.lang && v.lang.toLowerCase().includes("en-gb")) ||
            availableVoices.find(v => v.lang && v.lang.toLowerCase().startsWith("en"));
    if (voice) return voice;
  }

  return null;
}

/**
 * Script-level language detection from raw DOM text as a secondary safety check.
 */
function detectScriptFromText(text) {
  if (!text) return currentSpeechLocale;
  if (/[\u0B80-\u0BFF]/.test(text)) return "ta-IN"; // Tamil
  if (/[\u0C80-\u0CFF]/.test(text)) return "kn-IN"; // Kannada
  if (/[\u0D00-\u0D7F]/.test(text)) return "ml-IN"; // Malayalam
  if (/[\u0C00-\u0C7F]/.test(text)) return "te-IN"; // Telugu
  if (/[\u0980-\u09FF]/.test(text)) return "bn-IN"; // Bengali
  if (/[\u0A80-\u0AFF]/.test(text)) return "gu-IN"; // Gujarati
  if (/[\u0A00-\u0A7F]/.test(text)) return "pa-IN"; // Punjabi
  if (/[\u0B00-\u0B7F]/.test(text)) return "or-IN"; // Odia
  if (/[\u0900-\u097F]/.test(text)) {
    return (currentSpeechLocale && currentSpeechLocale.startsWith("mr")) ? "mr-IN" : "hi-IN"; // Marathi or Hindi
  }
  return currentSpeechLocale;
}

/**
 * Read and clean visible text strictly from the rendered #report-container DOM element.
 * Never reads navigation, menus, buttons, or hidden content.
 */
function getReportContentFromDOM() {
  const reportElement = document.querySelector("#report-container") || document.querySelector("#report-content");
  if (!reportElement) {
    console.error("[TTS] Report content DOM container not found.");
    return "";
  }

  // Clone node to safely remove citation badges, scripts, and buttons without modifying the view
  const clone = reportElement.cloneNode(true);
  clone.querySelectorAll(".citation-tag, button, script, style, .empty-msg, [hidden], nav").forEach(el => el.remove());

  const raw = clone.innerText || clone.textContent || "";
  if (!raw.trim()) return "";

  // Clean Markdown heading characters, bold/italic markers, and list bullets for speech
  return raw
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/\*{1,3}([^*]+)\*{1,3}/g, "$1")
    .replace(/\[Clause\s+\d+\]/gi, "")
    .replace(/[•●▪-]\s+/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Stop any active speech (both browser SpeechSynthesis and HTML5 Audio fallback)
 * and restore button labels.
 */
function stopTTS() {
  // Cancel Web Speech API
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }

  // Stop HTML5 Audio fallback if playing
  if (currentAudio) {
    currentAudio.pause();
    currentAudio.currentTime = 0;
    currentAudio = null;
  }

  utteranceQueue = [];
  currentUtteranceIndex = 0;
  isSpeaking = false;

  const ttsBtn = currentButton || document.querySelector("#tts-summary-btn");
  if (ttsBtn) {
    ttsBtn.innerHTML = "Listen to Summary";
    ttsBtn.disabled = false;
    ttsBtn.classList.remove("speaking");
  }
  currentButton = null;
}

/**
 * Language change hook: Cancel any current playback and update active language.
 */
function setReportLanguage(newLanguage) {
  stopTTS();
  selectedLanguage = newLanguage || "English";
  currentSpeechLocale = resolveSpeechLocale(selectedLanguage);
  console.log(`[TTS] Active Speech Language set to: ${selectedLanguage} (${currentSpeechLocale})`);
}

/**
 * Helper to split long text into natural sentences to prevent SpeechSynthesis timeout.
 */
function chunkSpeechText(text) {
  if (!text) return [];
  const rawParts = text.split(/(?<=[.!?।\n])\s+/);
  const chunks = [];
  let cur = "";

  for (const part of rawParts) {
    if ((cur + " " + part).length < 180) {
      cur = cur ? (cur + " " + part) : part;
    } else {
      if (cur) chunks.push(cur.trim());
      cur = part;
    }
  }
  if (cur.trim()) chunks.push(cur.trim());
  return chunks.length ? chunks : [text];
}

/**
 * Play native cloud audio fallback when host OS lacks local Tamil/Kannada/Malayalam voice pack.
 */
async function playCloudAudioFallback(text, speechLang, button, contractId) {
  const shortLang = shortCodeMap[speechLang] || speechLang.split("-")[0] || "en";
  console.log(`[TTS] Streaming native cloud audio for ${speechLang} (${shortLang})...`);

  try {
    const endpoint = (contractId && contractId !== "null" && contractId !== "undefined")
      ? `/api/contracts/${contractId}/tts/summary`
      : `/api/tts/generate`;

    const payload = (endpoint.includes("/contracts/"))
      ? { lang: shortLang, report: text }
      : { text: text, language: shortLang, section: "summary" };

    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      throw new Error(`Audio stream request failed: ${res.statusText}`);
    }

    const data = await res.json();
    if (!data.audio_url) {
      throw new Error("No audio URL returned from server.");
    }

    currentAudio = new Audio(data.audio_url);
    currentAudio.onended = () => stopTTS();
    currentAudio.onerror = (e) => {
      console.warn("[TTS] Cloud audio error:", e);
      stopTTS();
    };

    await currentAudio.play();
  } catch (err) {
    console.error("[TTS] Cloud audio fallback failed:", err);
    // Last resort: let browser SpeechSynthesis try with best-effort voice
    speakWithBrowserSynthesis(text, speechLang, null);
  }
}

/**
 * Speak text using browser Web Speech API.
 */
function speakWithBrowserSynthesis(text, speechLang, voice) {
  const chunks = chunkSpeechText(text);
  utteranceQueue = chunks;
  currentUtteranceIndex = 0;
  isSpeaking = true;

  function speakNext() {
    if (!isSpeaking || currentUtteranceIndex >= utteranceQueue.length) {
      stopTTS();
      return;
    }

    const chunk = utteranceQueue[currentUtteranceIndex];
    currentUtteranceIndex++;

    const utterance = new SpeechSynthesisUtterance(chunk);
    utterance.lang = speechLang;

    if (voice) {
      utterance.voice = voice;
    }

    utterance.rate = 1.0;
    utterance.pitch = 1.0;

    utterance.onend = () => {
      if (isSpeaking) speakNext();
    };

    utterance.onerror = (e) => {
      console.warn("[TTS] Utterance error:", e);
      if (isSpeaking && currentUtteranceIndex < utteranceQueue.length) {
        speakNext();
      } else {
        stopTTS();
      }
    };

    window.speechSynthesis.speak(utterance);
  }

  speakNext();
}

/**
 * Primary Entry Point: Listen to Executive Summary
 * 
 * Always reads the currently visible report DOM text.
 * Determines matching speech locale and voice.
 */
function playSummaryTTS(contractId, button, lang) {
  // Toggle: If currently speaking, clicking the button stops speech
  if (isSpeaking) {
    stopTTS();
    return;
  }

  // Cancel any prior speech
  stopTTS();

  const ttsBtn = button || document.querySelector("#tts-summary-btn");
  if (ttsBtn) {
    currentButton = ttsBtn;
    ttsBtn.innerHTML = "⏹ Stop";
    ttsBtn.classList.add("speaking");
  }

  // 1. Read the currently visible report DOM text
  const text = getReportContentFromDOM();
  if (!text) {
    alert("No report content available on screen to read.");
    stopTTS();
    return;
  }

  // 2. Determine target speech locale
  let speechLang = currentSpeechLocale;
  if (lang) {
    speechLang = resolveSpeechLocale(lang);
  } else if (window.activeReportLang && window.activeReportLang.name) {
    speechLang = resolveSpeechLocale(window.activeReportLang.name);
  } else {
    // Detect script from visible characters (e.g. Tamil, Kannada, Malayalam characters)
    speechLang = detectScriptFromText(text);
  }
  currentSpeechLocale = speechLang;

  console.log(`[TTS] Speaking visible report in language: ${speechLang}`);

  // 3. Find compatible browser voice
  const voice = getBestVoice(speechLang);
  isSpeaking = true;

  if (voice) {
    console.log(`[TTS] Using Browser Voice: ${voice.name} (${voice.lang}) for ${speechLang}`);
    speakWithBrowserSynthesis(text, speechLang, voice);
  } else {
    // If browser/OS lacks an installed voice for Tamil (ta-IN), Kannada (kn-IN),
    // Malayalam (ml-IN), etc., use native cloud stream fallback for 100% authentic pronunciation!
    console.log(`[TTS] No local voice installed for ${speechLang}. Using native audio stream fallback.`);
    const cid = contractId || (window.contractId ? window.contractId : null);
    playCloudAudioFallback(text, speechLang, ttsBtn, cid);
  }
}

/**
 * Generic section TTS helper
 */
function playTTS(text, section, button, lang) {
  if (isSpeaking && currentButton === button) {
    stopTTS();
    return;
  }
  stopTTS();

  const speechLang = resolveSpeechLocale(lang || currentSpeechLocale);
  const voice = getBestVoice(speechLang);

  if (button) {
    currentButton = button;
    button.innerHTML = "⏹ Stop";
    button.classList.add("speaking");
  }

  if (voice) {
    speakWithBrowserSynthesis(text, speechLang, voice);
  } else {
    playCloudAudioFallback(text, speechLang, button, null);
  }
}

/**
 * Toggle pause / resume
 */
function togglePauseTTS(button) {
  if (currentAudio) {
    if (currentAudio.paused) {
      currentAudio.play();
      if (button) button.innerHTML = "⏸ Pause";
    } else {
      currentAudio.pause();
      if (button) button.innerHTML = "▶ Resume";
    }
    return true;
  }
  if (window.speechSynthesis && window.speechSynthesis.speaking) {
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
      if (button) button.innerHTML = "⏸ Pause";
    } else {
      window.speechSynthesis.pause();
      if (button) button.innerHTML = "▶ Resume";
    }
    return true;
  }
  return false;
}

// Global Exports
window.speechLanguageMap = speechLanguageMap;
window.selectedLanguage = selectedLanguage;
window.currentSpeechLocale = currentSpeechLocale;
window.getBestVoice = getBestVoice;
window.setReportLanguage = setReportLanguage;
window.playSummaryTTS = playSummaryTTS;
window.playTTS = playTTS;
window.stopTTS = stopTTS;
window.togglePauseTTS = togglePauseTTS;
