/**
 * Voice Command & Speech-to-Text System for Lex AI
 * Supports Web Speech API (Chrome, Edge, Safari, Opera)
 * Handles input dictation and intelligent hands-free voice commands
 */

(function () {
  'use strict';

  // Check speech recognition support
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;
  let isListening = false;
  let currentTargetInput = null;
  let activeMicButton = null;
  let hudElement = null;
  let audioCtx = null;

  // --- Toast Notification ---
  // Replaces browser alert() with a non-blocking in-app message.
  function showVoiceToast(message, type) {
    // type: 'error' | 'warning' | 'info'
    var existing = document.getElementById('voice-toast');
    if (existing) existing.remove();

    var toast = document.createElement('div');
    toast.id = 'voice-toast';
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');

    var colors = {
      error:   { bg: '#fff1f0', border: '#ff4d4f', icon: '🎤', text: '#a8071a' },
      warning: { bg: '#fffbe6', border: '#faad14', icon: '⚠️',  text: '#874d00' },
      info:    { bg: '#e6f4ff', border: '#1677ff', icon: 'ℹ️',  text: '#003eb3' }
    };
    var c = colors[type] || colors.info;

    toast.style.cssText = [
      'position:fixed', 'bottom:28px', 'left:50%', 'transform:translateX(-50%)',
      'z-index:99999', 'display:flex', 'align-items:flex-start', 'gap:10px',
      'max-width:440px', 'width:calc(100% - 48px)',
      'padding:14px 18px', 'border-radius:10px',
      'box-shadow:0 4px 18px rgba(0,0,0,0.14)',
      'font-size:13.5px', 'line-height:1.5', 'font-family:inherit',
      'background:' + c.bg, 'border:1.5px solid ' + c.border, 'color:' + c.text,
      'animation:voiceToastIn 0.22s ease'
    ].join(';');

    // Inject keyframe once
    if (!document.getElementById('voice-toast-style')) {
      var style = document.createElement('style');
      style.id = 'voice-toast-style';
      style.textContent = '@keyframes voiceToastIn{from{opacity:0;transform:translateX(-50%) translateY(12px)}to{opacity:1;transform:translateX(-50%) translateY(0)}}';
      document.head.appendChild(style);
    }

    var icon = document.createElement('span');
    icon.textContent = c.icon;
    icon.style.cssText = 'font-size:18px;flex-shrink:0;margin-top:1px';

    var body = document.createElement('span');
    body.style.cssText = 'flex:1';
    body.innerHTML = message;

    var closeBtn = document.createElement('button');
    closeBtn.textContent = '✕';
    closeBtn.setAttribute('aria-label', 'Dismiss');
    closeBtn.style.cssText = [
      'background:none', 'border:none', 'cursor:pointer', 'padding:0',
      'font-size:14px', 'color:' + c.text, 'opacity:0.6', 'flex-shrink:0',
      'align-self:flex-start', 'margin-top:2px'
    ].join(';');
    closeBtn.addEventListener('click', function () { toast.remove(); });

    toast.appendChild(icon);
    toast.appendChild(body);
    toast.appendChild(closeBtn);
    document.body.appendChild(toast);

    // Auto-dismiss after 7 s
    setTimeout(function () { if (toast.parentNode) toast.remove(); }, 7000);
  }

  // Detect insecure context: Web Speech API requires HTTPS or localhost.
  // On plain HTTP served from a LAN IP the browser auto-denies the mic.
  var isSecureContext = window.isSecureContext ||
    location.protocol === 'https:' ||
    location.hostname === 'localhost' ||
    location.hostname === '127.0.0.1';

  var voiceUnavailableReason = null;
  if (!SpeechRecognition) {
    voiceUnavailableReason = 'unsupported';
  } else if (!isSecureContext) {
    voiceUnavailableReason = 'insecure';
  }

  // Sound cues via Web Audio API
  function playSoundCue(type) {
    try {
      if (!audioCtx) {
        audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      }
      if (audioCtx.state === 'suspended') {
        audioCtx.resume();
      }
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.connect(gain);
      gain.connect(audioCtx.destination);

      if (type === 'start') {
        osc.frequency.setValueAtTime(440, audioCtx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(880, audioCtx.currentTime + 0.15);
        gain.gain.setValueAtTime(0.1, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.15);
        osc.start();
        osc.stop(audioCtx.currentTime + 0.15);
      } else if (type === 'stop') {
        osc.frequency.setValueAtTime(880, audioCtx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(440, audioCtx.currentTime + 0.12);
        gain.gain.setValueAtTime(0.1, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.12);
        osc.start();
        osc.stop(audioCtx.currentTime + 0.12);
      } else if (type === 'command') {
        osc.frequency.setValueAtTime(587.33, audioCtx.currentTime); // D5
        osc.frequency.setValueAtTime(880, audioCtx.currentTime + 0.08); // A5
        gain.gain.setValueAtTime(0.12, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.2);
        osc.start();
        osc.stop(audioCtx.currentTime + 0.2);
      }
    } catch (_) {}
  }

  // Create or retrieve Voice HUD overlay
  function getOrCreateHUD() {
    if (hudElement) return hudElement;

    hudElement = document.createElement('div');
    hudElement.id = 'voice-hud';
    hudElement.className = 'voice-hud';
    hudElement.innerHTML = `
      <div class="voice-hud-card">
        <div class="voice-hud-header">
          <div class="voice-hud-status">
            <span class="voice-hud-pulse"></span>
            <span class="voice-hud-title">Voice Listening Active</span>
          </div>
          <button type="button" class="voice-hud-close" id="voice-hud-close-btn" title="Stop listening">✕</button>
        </div>
        <div class="voice-hud-body">
          <div class="voice-hud-waves">
            <span></span><span></span><span></span><span></span><span></span>
          </div>
          <p class="voice-hud-preview" id="voice-hud-preview">Speak now (e.g. "What are the payment terms?", "Analyse", "Go to risks")...</p>
        </div>
        <div class="voice-hud-hints">
          <span class="hint-tag" onclick="window.executeVoiceCommand('Analyse')">💬 "Analyse"</span>
          <span class="hint-tag" onclick="window.executeVoiceCommand('Go to risks')">⚠️ "Go to risks"</span>
          <span class="hint-tag" onclick="window.executeVoiceCommand('Go to clauses')">📜 "Clauses"</span>
          <span class="hint-tag" onclick="window.executeVoiceCommand('Listen to summary')">🔊 "Listen to summary"</span>
          <span class="hint-tag" onclick="window.executeVoiceCommand('Clear')">🗑️ "Clear"</span>
        </div>
      </div>
    `;

    document.body.appendChild(hudElement);

    document.getElementById('voice-hud-close-btn').addEventListener('click', () => {
      stopListening();
    });

    return hudElement;
  }

  function showHUD(initialText) {
    const hud = getOrCreateHUD();
    const preview = document.getElementById('voice-hud-preview');
    if (preview) preview.textContent = initialText || 'Listening... Speak clearly into your microphone.';
    hud.classList.add('active');
  }

  function hideHUD() {
    if (hudElement) {
      hudElement.classList.remove('active');
    }
  }

  function updateHUDPreview(text, isCommand = false) {
    const preview = document.getElementById('voice-hud-preview');
    if (preview) {
      if (isCommand) {
        preview.innerHTML = `⚡ <strong style="color: #f6db48;">Command:</strong> ${text}`;
      } else {
        preview.textContent = text || 'Listening...';
      }
    }
  }

  // Voice Command Execution Engine
  window.executeVoiceCommand = function (rawCommand) {
    const cmd = rawCommand.toLowerCase().trim();
    if (!cmd) return false;

    // 1. Navigation Commands
    if (cmd.includes('summary') || cmd.includes('report') || cmd.includes('executive summary') || cmd.includes('go to summary') || cmd.includes('show summary') || cmd.includes('open summary')) {
      if (typeof window.switchTab === 'function') window.switchTab('tab-report');
      playSoundCue('command');
      updateHUDPreview('Switching to Executive Summary Report', true);
      return true;
    }

    if (cmd.includes('clause') || cmd.includes('clauses') || cmd.includes('go to clause') || cmd.includes('show clauses') || cmd.includes('key clauses')) {
      if (typeof window.switchTab === 'function') window.switchTab('tab-clauses');
      playSoundCue('command');
      updateHUDPreview('Switching to Key Clauses', true);
      return true;
    }

    if (cmd.includes('risk') || cmd.includes('risks') || cmd.includes('compliance') || cmd.includes('audit') || cmd.includes('go to risk') || cmd.includes('show risks')) {
      if (typeof window.switchTab === 'function') window.switchTab('tab-risks');
      playSoundCue('command');
      updateHUDPreview('Switching to Risks & Compliance Audit', true);
      return true;
    }

    if (cmd.includes('q&a') || cmd.includes('qa') || cmd.includes('ask') || cmd.includes('intelligent qa') || cmd.includes('questions') || cmd.includes('go to qa') || cmd.includes('go to q&a')) {
      if (typeof window.switchTab === 'function') window.switchTab('tab-qa');
      const qInput = document.getElementById('question');
      if (qInput) qInput.focus();
      playSoundCue('command');
      updateHUDPreview('Opening Intelligent Q&A', true);
      return true;
    }

    // 2. Chatbot Assistant Commands
    if (cmd === 'open chat' || cmd === 'open assistant' || cmd === 'chat' || cmd === 'show assistant' || cmd === 'start chat') {
      const widget = document.getElementById('chatbot-widget');
      if (widget) {
        widget.hidden = false;
        const cInput = document.getElementById('chatbot-input');
        if (cInput) cInput.focus();
      }
      playSoundCue('command');
      updateHUDPreview('Opened Contract AI Assistant', true);
      return true;
    }

    if (cmd === 'close chat' || cmd === 'close assistant' || cmd === 'hide chat') {
      const widget = document.getElementById('chatbot-widget');
      if (widget) widget.hidden = true;
      playSoundCue('command');
      updateHUDPreview('Closed Contract AI Assistant', true);
      return true;
    }

    // 3. Audio TTS Commands
    if (cmd.includes('listen to summary') || cmd.includes('read summary') || cmd.includes('play audio') || cmd.includes('listen summary') || cmd.includes('read report')) {
      const ttsBtn = document.getElementById('tts-summary-btn');
      if (ttsBtn && window.contractId && typeof window.playSummaryTTS === 'function') {
        window.playSummaryTTS(window.contractId, ttsBtn);
        playSoundCue('command');
        updateHUDPreview('Playing Audio Executive Summary', true);
        return true;
      }
    }

    if (cmd.includes('stop audio') || cmd.includes('stop reading') || cmd.includes('pause audio') || cmd.includes('stop listening') || cmd === 'stop') {
      if (typeof window.stopTTS === 'function') {
        window.stopTTS();
        playSoundCue('command');
        updateHUDPreview('Audio playback stopped', true);
        return true;
      }
    }

    // 4. Action & Submission Commands
    if (cmd === 'analyse' || cmd === 'analyze' || cmd === 'submit' || cmd === 'run analysis' || cmd === 'ask question') {
      // Check if Chatbot is open and focused
      const chatWidget = document.getElementById('chatbot-widget');
      const chatInput = document.getElementById('chatbot-input');
      if (chatWidget && !chatWidget.hidden && chatInput && chatInput.value.trim()) {
        const chatForm = document.getElementById('chatbot-form');
        if (chatForm) chatForm.requestSubmit();
        playSoundCue('command');
        updateHUDPreview('Sending question to AI Assistant...', true);
        return true;
      }

      // Check Intelligent Q&A
      const qInput = document.getElementById('question');
      if (qInput && qInput.value.trim()) {
        const askForm = document.getElementById('ask-form');
        if (askForm) askForm.requestSubmit();
        playSoundCue('command');
        updateHUDPreview('Analyzing question with AI Engine...', true);
        return true;
      }

      // Check Upload form
      const fileInput = document.getElementById('contract');
      if (fileInput && fileInput.files && fileInput.files.length > 0) {
        const upForm = document.getElementById('upload-form');
        if (upForm) upForm.requestSubmit();
        playSoundCue('command');
        updateHUDPreview('Analyzing uploaded contract...', true);
        return true;
      }
    }

    // 5. Input Clear / Reset Commands
    if (cmd === 'clear' || cmd === 'clear text' || cmd === 'clear question' || cmd === 'reset input') {
      if (currentTargetInput) {
        currentTargetInput.value = '';
        currentTargetInput.focus();
      } else {
        const qInput = document.getElementById('question');
        if (qInput) qInput.value = '';
        const cInput = document.getElementById('chatbot-input');
        if (cInput) cInput.value = '';
      }
      playSoundCue('command');
      updateHUDPreview('Cleared input field', true);
      return true;
    }

    // 6. Print Report Command
    if (cmd.includes('print report') || cmd === 'print') {
      const printBtn = document.getElementById('print-report-btn');
      if (printBtn) {
        printBtn.click();
        playSoundCue('command');
        updateHUDPreview('Opening print preview...', true);
        return true;
      }
    }

    // 7. Session Close Command
    if (cmd === 'close session' || cmd === 'new contract' || cmd === 'close contract') {
      const closeBtn = document.getElementById('new-contract');
      if (closeBtn) {
        closeBtn.click();
        playSoundCue('command');
        updateHUDPreview('Closed contract session', true);
        return true;
      }
    }

    // 8. Translation Commands (e.g. "translate to Tamil", "translate to Hindi")
    if (cmd.startsWith('translate to ') || cmd.startsWith('translate report to ')) {
      const langName = cmd.replace('translate report to ', '').replace('translate to ', '').trim();
      if (langName) {
        const capitalizedLang = langName.charAt(0).toUpperCase() + langName.slice(1);
        const langInput = document.getElementById('report-language');
        const transBtn = document.getElementById('translate-report-btn');
        if (langInput && transBtn) {
          langInput.value = capitalizedLang;
          transBtn.click();
          playSoundCue('command');
          updateHUDPreview(`Translating report to ${capitalizedLang}...`, true);
          return true;
        }
      }
    }

    // 9. Quick Suggestions
    if (cmd.includes('termination right') || cmd.includes('termination notice')) {
      if (typeof window.switchTab === 'function') window.switchTab('tab-qa');
      const qInput = document.getElementById('question');
      if (qInput) {
        qInput.value = 'What are the termination rights and notice periods?';
        const askForm = document.getElementById('ask-form');
        if (askForm) askForm.requestSubmit();
        playSoundCue('command');
        updateHUDPreview('Analyzing termination rights...', true);
        return true;
      }
    }

    if (cmd.includes('payment term') || cmd.includes('payment obligation')) {
      if (typeof window.switchTab === 'function') window.switchTab('tab-qa');
      const qInput = document.getElementById('question');
      if (qInput) {
        qInput.value = 'What are the payment obligations and deadlines?';
        const askForm = document.getElementById('ask-form');
        if (askForm) askForm.requestSubmit();
        playSoundCue('command');
        updateHUDPreview('Analyzing payment terms...', true);
        return true;
      }
    }

    if (cmd.includes('key risk') || cmd.includes('major risk') || cmd.includes('main risk')) {
      if (typeof window.switchTab === 'function') window.switchTab('tab-qa');
      const qInput = document.getElementById('question');
      if (qInput) {
        qInput.value = 'What are the major risks for the customer?';
        const askForm = document.getElementById('ask-form');
        if (askForm) askForm.requestSubmit();
        playSoundCue('command');
        updateHUDPreview('Analyzing key risks...', true);
        return true;
      }
    }

    return false;
  };

  // Initialize Speech Recognition
  function initSpeechRecognition() {
    if (!SpeechRecognition) {
      console.warn('SpeechRecognition API not available in this browser.');
      return null;
    }

    try {
      const rec = new SpeechRecognition();
      rec.continuous = false;
      rec.interimResults = true;
      rec.lang = 'en-US';

      rec.onstart = function () {
        isListening = true;
        playSoundCue('start');
        showHUD(currentTargetInput ? `Dictating into ${currentTargetInput.id || 'field'}... Speak now.` : 'Listening for voice commands & questions...');
        if (activeMicButton) {
          activeMicButton.classList.add('recording');
        }
        const statusInd = document.getElementById('voice-status-indicator');
        if (statusInd) statusInd.hidden = false;
      };

      rec.onresult = function (event) {
        let interimTranscript = '';
        let finalTranscript = '';

        for (let i = event.resultIndex; i < event.results.length; ++i) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += transcript;
          } else {
            interimTranscript += transcript;
          }
        }

        const currentText = (finalTranscript || interimTranscript).trim();
        if (currentText) {
          updateHUDPreview(currentText);

          // Update target input if present
          if (currentTargetInput) {
            currentTargetInput.value = currentText;
            // Dispatch input event for reactivity
            currentTargetInput.dispatchEvent(new Event('input', { bubbles: true }));
          }
        }

        // Check if final result is a command
        if (finalTranscript.trim()) {
          const executed = window.executeVoiceCommand(finalTranscript);
          if (!executed && currentTargetInput) {
            // Keep the transcribed text in the input
            currentTargetInput.value = finalTranscript.trim();
            currentTargetInput.dispatchEvent(new Event('change', { bubbles: true }));
          }
        }
      };

      rec.onerror = function (event) {
        console.warn('Speech recognition error:', event.error);
        if (event.error === 'not-allowed' || event.error === 'permission-denied') {
          showVoiceToast(
            '<strong>Microphone access denied.</strong><br>' +
            'To use voice input, allow mic permissions in your browser:<br>' +
            '<em>Click the 🔒 icon in the address bar → Allow microphone.</em>',
            'error'
          );
        } else if (event.error === 'no-speech') {
          showVoiceToast('No speech detected. Please speak closer to your microphone.', 'warning');
        } else if (event.error === 'network') {
          showVoiceToast('Network error during speech recognition. Check your internet connection.', 'warning');
        } else if (event.error === 'audio-capture') {
          showVoiceToast('No microphone found. Please connect a microphone and try again.', 'error');
        }
        stopListening();
      };

      rec.onend = function () {
        stopListening();
      };

      return rec;
    } catch (e) {
      console.error('Error initializing SpeechRecognition:', e);
      return null;
    }
  }

  // Start voice listening
  function startListening(targetInput = null, button = null) {
    if (!SpeechRecognition) {
      showVoiceToast(
        '<strong>Voice input is not supported</strong> in this browser.<br>' +
        'Please use <strong>Google Chrome</strong>, <strong>Microsoft Edge</strong>, or <strong>Safari</strong>.',
        'warning'
      );
      return;
    }

    if (!isSecureContext) {
      showVoiceToast(
        '<strong>Microphone is unavailable on this connection.</strong><br>' +
        'Voice input requires a secure connection. Open the app via ' +
        '<strong>localhost:5000</strong> or enable HTTPS to use voice features.',
        'error'
      );
      return;
    }

    if (isListening) {
      stopListening();
      return;
    }

    currentTargetInput = targetInput;
    activeMicButton = button;

    if (!recognition) {
      recognition = initSpeechRecognition();
    }

    if (recognition) {
      try {
        recognition.start();
      } catch (err) {
        console.error('Error starting recognition:', err);
        // Retry with fresh instance
        recognition = initSpeechRecognition();
        recognition.start();
      }
    }
  }

  // Stop voice listening
  function stopListening() {
    isListening = false;
    playSoundCue('stop');
    hideHUD();

    if (activeMicButton) {
      activeMicButton.classList.remove('recording');
      activeMicButton = null;
    }

    const allMics = document.querySelectorAll('.mic-btn, .voice-cmd-toggle-btn');
    allMics.forEach(btn => btn.classList.remove('recording'));

    const statusInd = document.getElementById('voice-status-indicator');
    if (statusInd) statusInd.hidden = true;

    if (recognition) {
      try {
        recognition.stop();
      } catch (_) {}
    }
  }

  // Bind to DOM elements
  function setupVoiceButtons() {
    // For 'unsupported' browsers, hard-disable since there's nothing the user can do.
    // For 'insecure' context (HTTP on LAN), keep buttons enabled so they remain
    // discoverable — startListening() will show an explanatory toast on click.
    if (voiceUnavailableReason === 'unsupported') {
      var unsupportedTitle = 'Voice input is not supported in this browser. Use Chrome, Edge, or Safari.';
      document.querySelectorAll('#qa-mic-btn, #chatbot-mic-btn, #lang-mic-btn, #global-voice-cmd-btn')
        .forEach(function (btn) {
          btn.disabled = true;
          btn.title = unsupportedTitle;
          btn.style.opacity = '0.4';
          btn.style.cursor = 'not-allowed';
        });
      return; // No point attaching click handlers
    }
    // 1. Q&A Textarea Mic Button
    const qaMicBtn = document.getElementById('qa-mic-btn');
    const questionInput = document.getElementById('question');
    if (qaMicBtn && questionInput) {
      qaMicBtn.addEventListener('click', (e) => {
        e.preventDefault();
        startListening(questionInput, qaMicBtn);
      });
    }

    // 2. Chatbot Input Mic Button
    const chatMicBtn = document.getElementById('chatbot-mic-btn');
    const chatInput = document.getElementById('chatbot-input');
    if (chatMicBtn && chatInput) {
      chatMicBtn.addEventListener('click', (e) => {
        e.preventDefault();
        startListening(chatInput, chatMicBtn);
      });
    }

    // 3. Translation Language Input Mic Button
    const langMicBtn = document.getElementById('lang-mic-btn');
    const langInput = document.getElementById('report-language');
    if (langMicBtn && langInput) {
      langMicBtn.addEventListener('click', (e) => {
        e.preventDefault();
        startListening(langInput, langMicBtn);
      });
    }

    // 4. Global Voice Command Toggle Button
    const globalVoiceBtn = document.getElementById('global-voice-cmd-btn');
    if (globalVoiceBtn) {
      globalVoiceBtn.addEventListener('click', (e) => {
        e.preventDefault();
        // Listen globally for commands/Q&A
        const activeInput = document.activeElement && (document.activeElement.tagName === 'INPUT' || document.activeElement.tagName === 'TEXTAREA')
          ? document.activeElement
          : (document.getElementById('question') || null);
        startListening(activeInput, globalVoiceBtn);
      });
    }

    // 5. In-form Stop button
    const stopBtn = document.getElementById('voice-stop-btn');
    if (stopBtn) {
      stopBtn.addEventListener('click', (e) => {
        e.preventDefault();
        stopListening();
      });
    }
  }

  // Initialize on DOM load
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', setupVoiceButtons);
  } else {
    setupVoiceButtons();
  }

  // Expose global functions
  window.startVoiceInput = startListening;
  window.stopVoiceInput = stopListening;
})();
