let contractId = null;
let englishReport = '';
// Tracks the language currently displayed in the report tab.
// null = English (default). Set to {name: "Marathi", code: "mr"} after translation.
let activeReportLang = null;

// Maps language names (lowercase) to gTTS / BCP-47 codes, mirroring LANGUAGE_CODE_MAP in app.py.
const LANG_CODE_MAP = {
  english: 'en', hindi: 'hi', marathi: 'mr', tamil: 'ta',
  telugu: 'te', kannada: 'kn', malayalam: 'ml', gujarati: 'gu',
  bengali: 'bn', punjabi: 'pa', odia: 'or', urdu: 'ur',
  french: 'fr', spanish: 'es', german: 'de', italian: 'it',
  portuguese: 'pt', dutch: 'nl', russian: 'ru', arabic: 'ar',
  japanese: 'ja', korean: 'ko', chinese: 'zh-CN',
  'chinese (simplified)': 'zh-CN', 'chinese (traditional)': 'zh-TW',
  turkish: 'tr', polish: 'pl', vietnamese: 'vi', thai: 'th',
  indonesian: 'id', malay: 'ms', swahili: 'sw',
};

function getLangCode(langName) {
  return LANG_CODE_MAP[langName.toLowerCase()] || 'en';
}

const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

// Helper for escaping HTML
function escapeHTML(str) {
  if (!str) return "";
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// Marker-pen effect for key facts found in an agreement.
function highlightImportant(value) {
  return value.replace(
    /\b(?:INR|USD|EUR|GBP)\s?[\d,]+(?:\.\d{2})?|[₹$€£]\s?[\d,]+(?:\.\d{2})?|\b\d+\s*\((?:\d+)\)\s*(?:days?|months?|years?)\b|\b(?:\d+\s+)?(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b|\b(?:termination|terminate|payment|fee|liability|indemnity|confidential(?:ity)?|governing law|jurisdiction|effective date|notice|breach|penalty|renewal|intellectual property|data protection)\b/gi,
    '<mark class="important-highlight">$&</mark>'
  );
}

// Custom simple markdown parser for legal reports
function parseMarkdown(md) {
  if (!md) return "";
  // Render line-by-line so headings, lists, and paragraphs stay valid HTML.
  const inline = value => escapeHTML(value)
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\[Clause\s+(\d+)\]/gi, '<span class="citation-tag" onclick="highlightCitation($1)">Clause $1</span>')
    .replace(/(<[^>]+>)|([^<]+)/g, (match, tag, text) => tag || highlightImportant(text));
  const output = [];
  let listOpen = false;
  const closeList = () => { if (listOpen) { output.push('</ul>'); listOpen = false; } };
  md.split(/\r?\n/).forEach(line => {
    const heading = line.match(/^(#{1,3})\s+(.+)$/);
    const item = line.match(/^\s*[-*]\s+(.+)$/);
    if (heading) {
      closeList();
      const level = heading[1].length;
      output.push(`<h${level}>${inline(heading[2])}</h${level}>`);
    } else if (item) {
      if (!listOpen) { output.push('<ul>'); listOpen = true; }
      output.push(`<li>${inline(item[1])}</li>`);
    } else if (line.trim()) {
      closeList();
      output.push(`<p>${inline(line)}</p>`);
    } else {
      closeList();
    }
  });
  closeList();
  return output.join('');
}

// Function to focus and highlight a citation in the citations panel
window.highlightCitation = function (clauseNum) {
  // Switch to QA tab first so user can inspect citations
  switchTab('tab-qa');

  // Look for the citation clause card
  setTimeout(() => {
    const citationCards = $$('#citations article');
    let found = false;
    citationCards.forEach(card => {
      const header = card.querySelector('strong');
      if (header && header.textContent.includes(`Clause ${clauseNum}`)) {
        card.scrollIntoView({ behavior: 'smooth', block: 'center' });
        card.style.borderLeftColor = '#f6db48';
        card.style.background = 'linear-gradient(90deg, #fefce8, transparent)';
        setTimeout(() => {
          card.style.borderLeftColor = '#51c6a5';
          card.style.background = 'linear-gradient(90deg, #effcf5, transparent)';
        }, 3000);
        found = true;
      }
    });
    if (!found) {
      // Suggest search
      $('#question').value = `What does Clause ${clauseNum} state?`;
      $('#ask-form').requestSubmit();
    }
  }, 100);
};

// Drag and drop functionality for the upload dropzone
const dropzone = $('.dropzone');
const fileInput = $('#contract');
const selectedFileSpan = $('#selected-file');
let providerState = { gemini_configured: true, ollama_ready: false };

function updateProviderHelp() {
  const select = $('#upload-provider');
  const help = $('#provider-help');
  if (!select || !help) return;
  if (select.value === 'ollama' && !providerState.ollama_ready) {
    help.textContent = 'Ollama is not running. Choose Gemini Cloud, or start Ollama and install its configured model first.';
    help.classList.add('error');
  } else if (select.value === 'gemini' && !providerState.gemini_configured) {
    help.textContent = 'Gemini Cloud needs a valid GEMINI_API_KEY in the .env file.';
    help.classList.add('error');
  } else {
    help.textContent = 'For Tamil, Kannada, and other languages, Gemini Cloud translates the full document before analysis.';
    help.classList.remove('error');
  }
}

async function loadProviderStatus() {
  try {
    const response = await fetch('/api/providers');
    if (response.ok) providerState = await response.json();
  } catch (_) { /* Upload endpoint still gives the final provider error. */ }
  updateProviderHelp();
}

let analysisStatusTimer = null;
function setAnalysisLoading(visible, customSteps = null) {
  const overlay = $('#analysis-overlay');
  const status = $('#analysis-status');
  const fill = $('#analysis-progress-fill');
  const stepLabels = $$('#analysis-overlay .analysis-steps span');
  if (!overlay || !status) return;
  clearInterval(analysisStatusTimer);
  overlay.hidden = !visible;
  if (!visible) return;
  const steps = customSteps || [
    'Reading the document securely…',
    'Translating to English when needed…',
    'Finding key clauses and obligations…',
    'Preparing your plain-language report…'
  ];
  const setStep = (index) => {
    status.textContent = steps[index];
    if (fill) fill.style.width = `${24 + index * 24}%`;
    stepLabels.forEach((label, labelIndex) => label.classList.toggle('active', labelIndex <= index));
  };
  let step = 0;
  setStep(step);
  analysisStatusTimer = setInterval(() => {
    step = (step + 1) % steps.length;
    setStep(step);
  }, 2600);
}

if (dropzone) {
  ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    dropzone.addEventListener(eventName, preventDefaults, false);
  });

  function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
  }

  ['dragenter', 'dragover'].forEach(eventName => {
    dropzone.addEventListener(eventName, () => dropzone.classList.add('dragover'), false);
  });

  ['dragleave', 'drop'].forEach(eventName => {
    dropzone.addEventListener(eventName, () => dropzone.classList.remove('dragover'), false);
  });

  dropzone.addEventListener('drop', (e) => {
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      fileInput.files = files;
      displayFileName(files[0].name);
    }
  });

  fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
      displayFileName(e.target.files[0].name);
    }
  });
}

function displayFileName(name) {
  selectedFileSpan.textContent = name;
  selectedFileSpan.classList.add('show');
}

// Load and render history of saved contracts
async function loadContractsHistory() {
  try {
    const res = await fetch('/api/contracts');
    if (!res.ok) throw new Error('Could not fetch contract history.');
    const contractsList = await res.json();

    const container = $('#saved-contracts-panel');
    const tbody = $('#saved-contracts-list');

    if (contractsList.length > 0) {
      tbody.innerHTML = '';
      contractsList.forEach(c => {
        const tr = document.createElement('tr');

        // Date parsing
        const dateObj = new Date(c.created_at + 'Z');
        const formattedDate = dateObj.toLocaleDateString(undefined, {
          year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
        });

        tr.innerHTML = `
          <td style="font-weight: 600; color: var(--ink);">${escapeHTML(c.filename)}</td>
          <td><span class="file-badge badge-${c.file_type}">${c.file_type.toUpperCase()}</span></td>
          <td>${formattedDate}</td>
          <td>
            <div style="display: flex; gap: 8px;">
              <button class="btn-sm load-btn" data-id="${c.id}">View Analysis</button>
              <button class="btn-sm delete-btn" data-id="${c.id}" style="background:#e0565022; color:#e05650; box-shadow:none;">Delete</button>
            </div>
          </td>
        `;
        tbody.appendChild(tr);
      });

      // Hook up actions
      tbody.querySelectorAll('.load-btn').forEach(btn => {
        btn.onclick = () => loadContractSession(btn.dataset.id);
      });
      tbody.querySelectorAll('.delete-btn').forEach(btn => {
        btn.onclick = (e) => {
          e.stopPropagation();
          deleteContract(btn.dataset.id);
        };
      });

      container.style.display = 'block';
    } else {
      container.style.display = 'none';
    }
  } catch (err) {
    console.error('Error loading history:', err);
  }
}

// Load contract data from database
async function loadContractSession(id) {
  try {
    const res = await fetch(`/api/contracts/${id}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Failed to load contract session.');

    contractId = data.id;
    renderContractData(data);
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// Delete contract
async function deleteContract(id) {
  if (!confirm('Are you sure you want to delete this contract from your saved history?')) return;
  try {
    const res = await fetch(`/api/contracts/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Deletion failed.');

    if (contractId === id) {
      closeSession();
    } else {
      loadContractsHistory();
    }
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// Close session and reset back to dashboard
function closeSession() {
  contractId = null;
  $('#workspace').hidden = true;
  $('#dashboard-view').style.display = 'block';
  selectedFileSpan.textContent = '';
  selectedFileSpan.classList.remove('show');
  $('#upload-form').reset();
  loadContractsHistory();
}

$('#new-contract').onclick = closeSession;

const deleteCurrentBtn = $('#delete-current-btn');
if (deleteCurrentBtn) {
  deleteCurrentBtn.onclick = () => {
    if (contractId) deleteContract(contractId);
  };
}

const reanalyzeCurrentBtn = $('#reanalyze-current-btn');
if (reanalyzeCurrentBtn) {
  reanalyzeCurrentBtn.onclick = async () => {
    if (!contractId) return;
    const label = reanalyzeCurrentBtn.textContent;
    reanalyzeCurrentBtn.disabled = true;
    reanalyzeCurrentBtn.textContent = 'Reprocessing…';
    try {
      const response = await fetch(`/api/contracts/${contractId}/reanalyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider: getPreferredProvider() })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Could not reprocess this document.');
      renderContractData(data);
    } catch (error) {
      showToast(error.message, 'error');
    } finally {
      reanalyzeCurrentBtn.disabled = false;
      reanalyzeCurrentBtn.textContent = label;
    }
  };
}

// Render the contract structured analysis
function renderContractData(data) {
  $('#filename').textContent = data.filename;

  // Set Metadata Overview
  const meta = data.analysis.metadata || {};
  $('#meta-type').textContent = meta.agreement_type || 'Unknown';
  $('#meta-parties').textContent = meta.parties ? meta.parties.join(' vs ') : 'Not Specified';
  $('#meta-date').textContent = meta.effective_date || 'Not Specified';
  $('#meta-law').textContent = meta.governing_law || 'Not Specified';

  const riskBadge = $('#meta-risk');
  riskBadge.textContent = (meta.overall_risk_level || 'Medium').toUpperCase();
  riskBadge.className = 'risk-badge';
  riskBadge.classList.add(`badge-${(meta.overall_risk_level || 'medium').toLowerCase()}`);

  // Language badge: show "Translated from X" when contract was non-English
  const langSpan = $('#meta-lang');
  const origLang = meta.original_language || 'English';
  if (origLang === 'English') {
    langSpan.textContent = 'English';
    langSpan.className = '';
  } else {
    langSpan.innerHTML = `<span class="lang-translated-badge">Translated from ${escapeHTML(origLang)}</span>`;
  }

  // Tab 1: Executive Report
  englishReport = data.report || '';
  window.activeReportLang = null; // reset to English on each new contract load
  if (typeof window.setReportLanguage === 'function') {
    window.setReportLanguage('en-US');
  }
  $('#report-container').innerHTML = parseMarkdown(data.report);

  // Tab 2: Key Clauses (Accordions)
  const clausesContainer = $('#clauses-container');
  clausesContainer.innerHTML = '';

  const clauses = data.analysis.key_clauses || [];
  if (clauses.length > 0) {
    clauses.forEach((c, idx) => {
      const details = document.createElement('details');
      details.className = 'clause-accordion';
      details.innerHTML = `
        <summary class="clause-summary">
          <div style="display:flex; justify-content:space-between; align-items:center; width: 100%; padding-right: 10px;">
            <strong>${escapeHTML(c.clause_name)}</strong>
            <span class="badge-${(c.severity || 'low').toLowerCase()} btn-sm" style="border-radius:4px; padding:2px 8px; font-size:10px;">${c.severity || 'Low'} Risk</span>
          </div>
        </summary>
        <div class="clause-content">
          <div class="summary-box">
            <strong>Plain Language Interpretation:</strong>
            <p>${escapeHTML(c.summary)}</p>
          </div>
          <div class="snippet-box">
            <strong>Source excerpt (important words highlighted):</strong>
            <blockquote>${highlightImportant(escapeHTML(c.text_snippet || 'No source excerpt available.'))}</blockquote>
          </div>
        </div>
      `;
      clausesContainer.appendChild(details);
    });
  } else {
    clausesContainer.innerHTML = '<p class="empty-msg">No structured key clauses extracted.</p>';
  }

  // Tab 3: Risks & Compliance Audit
  const risksList = $('#risks-list');
  risksList.innerHTML = '';
  const risks = data.analysis.risks || [];
  if (risks.length > 0) {
    risks.forEach(r => {
      const div = document.createElement('div');
      div.className = 'audit-item risk-item';
      div.innerHTML = `
        <div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">
          <span class="badge-${(r.severity || 'medium').toLowerCase()}" style="padding:2px 8px; border-radius:4px; font-size:11px; font-weight:700;">${r.severity.toUpperCase()} RISK</span>
          <strong style="font-size:14px; color:var(--ink);">${escapeHTML(r.description)}</strong>
        </div>
        <p style="margin:5px 0 0 0; font-size:13px; color:var(--ink-soft);">
          <strong>Mitigation / Recommendation:</strong> ${escapeHTML(r.mitigation)}
        </p>
      `;
      risksList.appendChild(div);
    });
  } else {
    risksList.innerHTML = '<p class="empty-msg">✓ No significant risks flagged automatically.</p>';
  }

  // Missing Clauses Check
  const missingList = $('#missing-list');
  missingList.innerHTML = '';
  const missing = data.analysis.missing_clauses || [];
  if (missing.length > 0) {
    missing.forEach(m => {
      const div = document.createElement('div');
      div.className = 'audit-item missing-item';
      div.innerHTML = `
        <strong style="display:block; color:#bd3d35; font-size:14px; margin-bottom:4px;">Missing: ${escapeHTML(m.clause_name)}</strong>
        <p style="margin:0; font-size:13px; color:var(--ink-soft);">${escapeHTML(m.description)}</p>
      `;
      missingList.appendChild(div);
    });
  } else {
    missingList.innerHTML = '<p class="empty-msg">✓ All standard clauses present in this document.</p>';
  }

  // Term Inconsistencies Check
  const inconsistenciesList = $('#inconsistencies-list');
  inconsistenciesList.innerHTML = '';
  const inconsistencies = data.analysis.inconsistencies || [];
  if (inconsistencies.length > 0) {
    inconsistencies.forEach(inc => {
      const div = document.createElement('div');
      div.className = 'audit-item inconsistency-item';
      div.innerHTML = `
        <p style="margin:0; font-size:13px; color:var(--ink-soft); font-weight: 500;">
          <span style="color:#f6db48; font-size:16px; margin-right:6px;">⚡</span>${escapeHTML(inc)}
        </p>
      `;
      inconsistenciesList.appendChild(div);
    });
  } else {
    inconsistenciesList.innerHTML = '<p class="empty-msg">✓ No internal inconsistencies or contradictions detected.</p>';
  }

  // Clear QA tab answers
  $('#answer-card').hidden = true;
  $('#answer').replaceChildren();
  $('#citations').innerHTML = '';
  $('#question').value = '';

  // Show Workspace and hide upload dashboard
  $('#dashboard-view').style.display = 'none';
  $('#workspace').hidden = false;

  // Set tab back to first tab
  switchTab('tab-report');
}

// Upload Form Submission Handler
$('#upload-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const chosenProvider = $('#upload-provider').value;
  if (chosenProvider === 'ollama' && !providerState.ollama_ready) {
    $('#upload-error').textContent = 'Ollama is not running. Select Gemini Cloud for translation, or start Ollama first.';
    updateProviderHelp();
    return;
  }
  if (chosenProvider === 'gemini' && !providerState.gemini_configured) {
    $('#upload-error').textContent = 'Gemini Cloud is not configured. Add a valid GEMINI_API_KEY to .env, then restart the app.';
    updateProviderHelp();
    return;
  }
  const button = event.target.querySelector('button');
  button.disabled = true;
  button.textContent = 'Analyzing with AI...';
  $('#upload-error').textContent = '';
  setAnalysisLoading(true);

  try {
    const formData = new FormData(event.target);
    formData.append('provider', chosenProvider);

    const response = await fetch('/api/contracts', {
      method: 'POST',
      body: formData
    });

    const data = await response.json();
    if (!response.ok) throw new Error(data.error);

    contractId = data.id;
    renderContractData(data);
  } catch (error) {
    $('#upload-error').textContent = error.message;
  } finally {
    setAnalysisLoading(false);
    button.disabled = false;
    button.textContent = 'Analyze contract';
  }
});

// Q&A Form Submission Handler
$('#ask-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const question = $('#question').value.trim();
  if (!question) return;
  const button = event.target.querySelector('button');
  button.disabled = true;
  button.textContent = 'Analyzing…';

  try {
    const response = await fetch(`/api/contracts/${contractId}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question,
        provider: $('#provider').value,
        response_language: activeReportLang ? activeReportLang.name : ''
      })
    });
    if (response.status === 401) {
      window.location.href = '/login';
      return;
    }
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);

    $('#answer').replaceChildren();
    const mode = document.createElement('span');
    mode.className = 'mode';
    mode.textContent = data.mode === 'retrieval' ? 'Retrieved clauses' : 'Answered by ' + data.mode;

    $('#answer').append(mode, document.createTextNode(data.answer));
    $('#citations').innerHTML = data.citations.map(c => `
      <article>
        <strong>Clause ${c.clause} · ${c.relevance}% relevant</strong>
        <p>${escapeHTML(c.text)}</p>
      </article>
    `).join('');

    $('#answer-card').hidden = false;
    $('#answer-card').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (error) {
    $('#answer').textContent = error.message;
    $('#answer-card').hidden = false;
  } finally {
    button.disabled = false;
    button.textContent = 'Analyse';
  }
});

// Suggestion buttons click handler
$$('[data-q]').forEach(b => b.onclick = () => {
  $('#question').value = b.dataset.q;
  $('#ask-form').requestSubmit();
});

// Print report handler
const printBtn = $('#print-report-btn');
if (printBtn) {
  printBtn.onclick = () => {
    const printWindow = window.open('', '_blank');
    const content = $('#report-container').innerHTML;
    const filename = $('#filename').textContent;
    printWindow.document.write(`
      <html>
        <head>
          <title>Executive Report - ${escapeHTML(filename)}</title>
          <style>
            body { font-family: system-ui, -apple-system, sans-serif; line-height: 1.6; padding: 40px; color: #153c38; max-width: 800px; margin: 0 auto; }
            h1, h2, h3 { color: #079a85; }
            h1 { border-bottom: 2px solid #d5ebe3; padding-bottom: 10px; }
            p { margin-bottom: 1.5em; }
            ul { padding-left: 20px; }
            li { margin-bottom: 8px; }
            .citation-tag { background: #dff8ef; color: #079a85; padding: 2px 6px; border-radius: 4px; font-size: 11px; font-weight: bold; font-family: monospace; display: inline-block; margin: 0 2px; }
          </style>
        </head>
        <body>
          ${content}
          <script>window.print();</script>
        </body>
      </html>
    `);
    printWindow.document.close();
  };
}

const translateReportBtn = $('#translate-report-btn');
const restoreReportBtn = $('#restore-report-btn');
if (translateReportBtn) {
  translateReportBtn.onclick = async () => {
    const language = $('#report-language').value.trim();
    if (!language) {
      $('#report-language').focus();
      return;
    }
    const label = translateReportBtn.textContent;
    translateReportBtn.disabled = true;
    translateReportBtn.textContent = 'Translating…';
    setAnalysisLoading(true, [
      `Preparing the ${language} report…`,
      'Preserving dates, amounts and clause references…',
      'Translating the plain-language explanation…',
      'Finalizing your translated report…'
    ]);
    try {
      const response = await fetch(`/api/contracts/${contractId}/translate-report`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language, provider: getPreferredProvider() })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Could not translate this report.');

      // Stop any current speech and update TTS language
      if (typeof window.setReportLanguage === 'function') {
        window.setReportLanguage(language);
      }

      // Render translated report in the UI
      $('#report-container').innerHTML = parseMarkdown(data.report);
      restoreReportBtn.hidden = false;
      translateReportBtn.textContent = `Translated: ${language}`;

      // Resolve language code
      const langCode = getLangCode(language);

      // Store active language client-side
      activeReportLang = { name: language, code: langCode, report: data.report };
      window.activeReportLang = activeReportLang;

      // Tell the server so Q&A answers come back in this language
      fetch(`/api/contracts/${contractId}/language`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: language, code: langCode })
      }).catch(() => {}); // best-effort — Q&A still works even if this fails

      // Update the Listen to Summary button to use the translated text + language
      const ttsBtn = $('#tts-summary-btn');
      if (ttsBtn) {
        ttsBtn.onclick = () => playSummaryTTS(contractId, ttsBtn, language);
        ttsBtn.title = `Listen to ${language} summary`;
      }

    } catch (error) {
      showToast(error.message, 'error');
    } finally {
      setAnalysisLoading(false);
      translateReportBtn.disabled = false;
      if (!restoreReportBtn || restoreReportBtn.hidden) translateReportBtn.textContent = label;
    }
  };
}
if (restoreReportBtn) {
  restoreReportBtn.onclick = () => {
    // Stop any ongoing speech and reset language back to English
    if (typeof window.setReportLanguage === 'function') {
      window.setReportLanguage('en-US');
    }

    // Restore English report text
    $('#report-container').innerHTML = parseMarkdown(englishReport);
    restoreReportBtn.hidden = true;
    translateReportBtn.textContent = 'Translate report';

    // Reset language state
    activeReportLang = null;
    window.activeReportLang = null;

    // Tell the server to reset to English Q&A
    if (contractId) {
      fetch(`/api/contracts/${contractId}/language`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: 'English', code: 'en' })
      }).catch(() => {});
    }

    // Restore the TTS button to English default
    const ttsBtn = $('#tts-summary-btn');
    if (ttsBtn) {
      ttsBtn.onclick = () => playSummaryTTS(contractId, ttsBtn, 'en');
      ttsBtn.title = 'Listen to executive summary';
    }
  };
}

// Workspace tab navigation
function switchTab(tabId) {
  $$('.tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tabId);
  });
  $$('.tab-content').forEach(content => {
    content.hidden = content.id !== tabId;
  });
}

$$('.tab-btn').forEach(btn => {
  btn.onclick = () => switchTab(btn.dataset.tab);
});

// Chatbot Drawer & Toggle Interactivity
const chatbotToggle = $('#chatbot-toggle');
const chatbotWidget = $('#chatbot-widget');
const closeChatbot = $('#close-chatbot');
const chatbotForm = $('#chatbot-form');
const chatbotInput = $('#chatbot-input');
const chatbotMessages = $('#chatbot-messages');

if (chatbotToggle) {
  chatbotToggle.addEventListener('click', () => {
    chatbotWidget.hidden = !chatbotWidget.hidden;
    if (!chatbotWidget.hidden && chatbotInput) {
      chatbotInput.focus();
    }
  });
}

if (closeChatbot) {
  closeChatbot.addEventListener('click', () => {
    chatbotWidget.hidden = true;
  });
}

if (chatbotForm) {
  chatbotForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const query = chatbotInput.value.trim();
    if (!query) return;

    const userMsg = document.createElement('div');
    userMsg.className = 'chat-msg user-msg';
    userMsg.replaceChildren(document.createTextNode(query));
    chatbotMessages.appendChild(userMsg);
    chatbotInput.value = '';
    chatbotMessages.scrollTop = chatbotMessages.scrollHeight;

    if (contractId) {
      const aiMsg = document.createElement('div');
      aiMsg.className = 'chat-msg ai-msg';
      aiMsg.textContent = 'Analysing contract…';
      chatbotMessages.appendChild(aiMsg);
      chatbotMessages.scrollTop = chatbotMessages.scrollHeight;

      try {
        const res = await fetch(`/api/contracts/${contractId}/ask`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            question: query,
            provider: getPreferredProvider(),
            response_language: activeReportLang ? activeReportLang.name : ''
          })
        });
        if (res.status === 401) {
          aiMsg.textContent = 'Session expired. Please refresh the page to log in again.';
          return;
        }
        const data = await res.json();
        if (!res.ok) throw new Error(data.error);
        aiMsg.textContent = data.answer;
      } catch (err) {
        aiMsg.textContent = 'Error: ' + err.message;
      }
    } else {
      const aiMsg = document.createElement('div');
      aiMsg.className = 'chat-msg ai-msg';
      aiMsg.textContent = 'Please upload or select a contract above first so I can analyze it and answer your questions!';
      chatbotMessages.appendChild(aiMsg);
    }
    chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
  });
}

// Read saved preferences from localStorage and apply them to the page.
// Called on every page load so Settings choices take effect everywhere.
function loadPreferences() {
  const engine = localStorage.getItem('contractlens_pref_engine');
  const lang   = localStorage.getItem('contractlens_pref_lang');

  if (engine) {
    // Apply to upload form provider dropdown
    const uploadSel = $('#upload-provider');
    if (uploadSel) uploadSel.value = engine;

    // Apply to Q&A answer engine dropdown
    const qaSel = $('#provider');
    if (qaSel) qaSel.value = engine;
  }

  if (lang) {
    // Pre-fill the translation language input
    const langInput = $('#report-language');
    if (langInput && !langInput.value) langInput.value = lang;
  }
}

// Expose so other code can read the active engine at any time
function getPreferredProvider() {
  return localStorage.getItem('contractlens_pref_engine') || 'auto';
}

// On document load, fetch the history of contracts and check URL params
document.addEventListener('DOMContentLoaded', () => {
  loadPreferences();
  loadContractsHistory();
  loadProviderStatus();
  const urlParams = new URLSearchParams(window.location.search);
  const idParam = urlParams.get('id');
  if (idParam) {
    loadContractSession(idParam);
  }
});

const uploadProvider = $('#upload-provider');
if (uploadProvider) uploadProvider.addEventListener('change', updateProviderHelp);

// Custom cursor - highly visible ring + dot design
(function () {
  const ring = document.createElement('div');
  ring.style.cssText = [
    'position:fixed',
    'top:0', 'left:0',
    'width:36px', 'height:36px',
    'border-radius:50%',
    'border:2.5px solid rgba(246,219,72,1)',
    'pointer-events:none',
    'z-index:999999',
    'will-change:transform',
    'transition:width .12s ease,height .12s ease,border-color .12s ease,opacity .12s ease',
    'transform:translate(-50%,-50%)',
    'box-shadow:0 0 12px rgba(246,219,72,0.7)',
    'opacity:0',
  ].join(';');

  const dot = document.createElement('div');
  dot.style.cssText = [
    'position:fixed',
    'top:0', 'left:0',
    'width:8px', 'height:8px',
    'border-radius:50%',
    'background:#f6db48',
    'pointer-events:none',
    'z-index:999999',
    'will-change:transform',
    'transform:translate(-50%,-50%)',
    'box-shadow:0 0 6px rgba(246,219,72,0.9)',
    'opacity:0',
  ].join(';');

  document.body.appendChild(ring);
  document.body.appendChild(dot);

  const s = document.createElement('style');
  s.textContent = '*{cursor:none!important}';
  document.head.appendChild(s);

  let cx = -200, cy = -200, rafId = null;

  function move() {
    const tx = `translate(${cx}px,${cy}px)`;
    ring.style.transform = `${tx} translate(-50%,-50%)`;
    dot.style.transform = `${tx} translate(-50%,-50%)`;
    rafId = null;
  }

  function isClickable(el) {
    return el.matches('button,a,label,.dropzone,.upload-title,.upload-subtitle,.upload-icon,select,textarea,.chatbot-toggle-btn,.chatbot-close-btn,.chatbot-send-btn,#chatbot-input,[role="button"],summary,.clause-summary,.citation-tag,.mic-btn,.hint-tag,.voice-cmd-toggle-btn')
      || el.closest('button,a,label,.dropzone,.chatbot-toggle-btn,[role="button"],summary,.clause-summary,.citation-tag,.mic-btn,.hint-tag,.voice-cmd-toggle-btn');
  }

  document.addEventListener('mousemove', e => {
    cx = e.clientX; cy = e.clientY;
    ring.style.opacity = '1';
    dot.style.opacity = '1';

    if (isClickable(e.target)) {
      ring.style.width = '48px';
      ring.style.height = '48px';
      ring.style.borderColor = 'rgba(18,191,162,1)';
      ring.style.boxShadow = '0 0 16px rgba(18,191,162,0.8)';
      dot.style.background = '#12bfa2';
      dot.style.boxShadow = '0 0 8px rgba(18,191,162,0.9)';
    } else {
      ring.style.width = '36px';
      ring.style.height = '36px';
      ring.style.borderColor = 'rgba(246,219,72,1)';
      ring.style.boxShadow = '0 0 12px rgba(246,219,72,0.7)';
      dot.style.background = '#f6db48';
      dot.style.boxShadow = '0 0 6px rgba(246,219,72,0.9)';
    }

    if (!rafId) rafId = requestAnimationFrame(move);
  }, { passive: true });

  document.addEventListener('mousedown', () => {
    ring.style.width = '28px';
    ring.style.height = '28px';
  }, { passive: true });

  document.addEventListener('mouseup', () => {
    ring.style.width = '36px';
    ring.style.height = '36px';
  }, { passive: true });

  document.addEventListener('mouseleave', () => {
    ring.style.opacity = '0';
    dot.style.opacity = '0';
  }, { passive: true });

  document.addEventListener('mouseenter', () => {
    ring.style.opacity = '1';
    dot.style.opacity = '1';
  }, { passive: true });
})();
