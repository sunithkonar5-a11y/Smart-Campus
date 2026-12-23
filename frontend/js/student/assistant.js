/** Student AI Campus Assistant controller (strictly backend-mediated, zero API keys in frontend). */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'student', activePage: 'assistant', pageTitle: 'AI Campus Assistant' });
  if (!user) return;

  const messagesEl = document.getElementById('chat-messages');
  const inputEl = document.getElementById('chat-input');
  const sendBtn = document.getElementById('chat-send');
  const suggestionsEl = document.getElementById('chat-suggestions');
  const charCountEl = document.getElementById('chat-char-count');

  const scrollToBottom = () => {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  };

  const modeLabel = (mode) => {
    if (mode === 'groq_verified') return 'Groq • Verified DB';
    if (mode === 'policy_guard') return 'Policy Guard';
    if (mode === 'clarification') return 'Clarification Needed';
    if (mode === 'error') return 'System Error';
    return 'Verified SmartCampus DB';
  };

  const copyAnswer = async (text, btnEl) => {
    try {
      await navigator.clipboard.writeText(text);
      btnEl.innerHTML = '<i class="bi bi-check2" aria-hidden="true"></i>Copied';
      setTimeout(() => {
        if (btnEl.isConnected) {
          btnEl.innerHTML = '<i class="bi bi-copy" aria-hidden="true"></i>Copy';
        }
      }, 1500);
    } catch (_err) {
      SC_COMMON.toast('Unable to copy text in this browser.', 'warning');
    }
  };

  const appendMessage = (role, text, sources = [], mode = '') => {
    const welcomeEl = document.getElementById('sc-chat-welcome');
    if (welcomeEl) welcomeEl.remove();
    if (suggestionsEl) suggestionsEl.classList.remove('d-none');

    const bubble = document.createElement('div');
    bubble.className = `sc-msg ${role}`;
    const body = document.createElement('div');
    body.textContent = text;
    bubble.appendChild(body);

    const textLower = String(text || '').trim().toLowerCase();
    const isUnavailable =
      textLower.includes('not available in smartcampus') ||
      (textLower.startsWith('sorry, no ') && textLower.includes('currently available') && textLower.includes('smartcampus'));
    const hideSources = isUnavailable || mode === 'policy_guard' || mode === 'clarification' || mode === 'error';

    if (role === 'assistant' && sources.length > 0 && !hideSources) {
      const chipsWrap = document.createElement('div');
      chipsWrap.className = 'sc-source-chips';
      chipsWrap.innerHTML = sources.map((s) => `
        <a class="sc-source-chip" href="${SC_COMMON.escapeHtml(s.link || '#')}">
          <i class="bi bi-link-45deg" aria-hidden="true"></i>${SC_COMMON.escapeHtml(s.type)}: ${SC_COMMON.escapeHtml(s.title)}
        </a>`).join('');
      bubble.appendChild(chipsWrap);
    }

    if (role === 'assistant') {
      const footer = document.createElement('div');
      footer.className = 'sc-msg-footer';

      const meta = document.createElement('span');
      meta.className = 'sc-msg-meta';
      meta.textContent = mode ? modeLabel(mode) : 'Verified SmartCampus DB';
      footer.appendChild(meta);

      const copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'sc-copy-btn';
      copyBtn.setAttribute('aria-label', 'Copy assistant response');
      copyBtn.innerHTML = '<i class="bi bi-copy" aria-hidden="true"></i>Copy';
      copyBtn.addEventListener('click', () => copyAnswer(text, copyBtn));
      footer.appendChild(copyBtn);

      bubble.appendChild(footer);
    }

    messagesEl.appendChild(bubble);
    scrollToBottom();
  };

  const renderGreeting = () => {
    messagesEl.innerHTML = '';
    if (suggestionsEl) suggestionsEl.classList.add('d-none');

    const firstName = user.full_name.split(' ')[0];
    const starterItems = [
      { icon: 'bi-chat-left-text', q: 'What is my complaint status?' },
      { icon: 'bi-megaphone', q: 'What are the latest examination notices?' },
      { icon: 'bi-building', q: 'Who is the IT HOD?' },
      { icon: 'bi-calendar-event', q: 'What are the upcoming events?' }
    ];

    const wrap = document.createElement('div');
    wrap.id = 'sc-chat-welcome';
    wrap.className = 'sc-chat-welcome';
    wrap.innerHTML = `
      <div class="sc-chat-welcome-icon" aria-hidden="true"><i class="bi bi-stars"></i></div>
      <h3 class="h5 fw-bold mb-1">Hello, ${SC_COMMON.escapeHtml(firstName)}</h3>
      <p class="small text-muted mb-0 mx-auto sc-section-lead">
        Ask about verified JIS College of Engineering notices, exams, events, departments, sports results, or your own complaints.
      </p>
      <div class="sc-starter-grid">
        ${starterItems.map((item) => `
          <button type="button" class="sc-starter-card" data-q="${SC_COMMON.escapeHtml(item.q)}">
            <i class="bi ${item.icon}" aria-hidden="true"></i>
            <span>${SC_COMMON.escapeHtml(item.q)}</span>
          </button>
        `).join('')}
      </div>
    `;
    messagesEl.appendChild(wrap);
    wrap.querySelectorAll('.sc-starter-card').forEach((btn) => {
      btn.addEventListener('click', () => sendQuestion(btn.dataset.q));
    });
  };

  const loadHistory = async () => {
    try {
      const history = await SC_API.get('/assistant/history');
      if (!history.length) {
        renderGreeting();
        return;
      }
      messagesEl.innerHTML = '';
      history.forEach((h) => {
        appendMessage('user', h.question);
        appendMessage('assistant', h.answer, h.sources || [], h.mode);
      });
    } catch (_err) {
      renderGreeting();
    }
  };

  const sendQuestion = async (questionText) => {
    const q = String(questionText || '').trim();
    if (q.length < 2) return;
    inputEl.value = '';
    if (charCountEl) charCountEl.classList.add('d-none');
    sendBtn.disabled = true;
    appendMessage('user', q);

    const typing = document.createElement('div');
    typing.className = 'sc-msg assistant';
    typing.setAttribute('aria-label', 'Assistant is checking verified records');
    typing.innerHTML = `
      <div class="d-flex align-items-center gap-2 text-muted small">
        <span class="sc-typing-dots" aria-hidden="true"><span></span><span></span><span></span></span>
        <span>Checking verified campus records...</span>
      </div>`;
    messagesEl.appendChild(typing);
    scrollToBottom();

    try {
      const res = await SC_API.post('/assistant/ask', { question: q });
      typing.remove();
      const replyText = res && res.answer ? res.answer : 'Sorry, this information is currently not available in SmartCampus.';
      appendMessage('assistant', replyText, res.sources || [], res.mode);
    } catch (err) {
      typing.remove();
      appendMessage('assistant', `Unable to process your request right now: ${err.message}`, [], 'error');
    } finally {
      sendBtn.disabled = false;
      inputEl.focus();
    }
  };

  inputEl.addEventListener('input', () => {
    if (!charCountEl) return;
    const len = inputEl.value.length;
    if (len >= 400) {
      charCountEl.textContent = `${len}/600`;
      charCountEl.classList.remove('d-none');
    } else {
      charCountEl.classList.add('d-none');
    }
  });

  document.getElementById('chat-form').addEventListener('submit', (e) => {
    e.preventDefault();
    sendQuestion(inputEl.value);
  });

  document.querySelectorAll('.sc-suggestion-btn').forEach((btn) => {
    btn.addEventListener('click', () => sendQuestion(btn.textContent));
  });

  document.getElementById('clear-chat-btn').addEventListener('click', async () => {
    const ok = await SC_MODAL.confirm({
      title: 'Clear Chat History',
      message: 'This will permanently delete your AI Assistant conversation history.',
      confirmText: 'Clear History'
    });
    if (!ok) return;
    try {
      await SC_API.delete('/assistant/history');
      SC_COMMON.toast('Chat history cleared.', 'success');
      renderGreeting();
    } catch (err) {
      SC_COMMON.toast(err.message, 'error');
    }
  });

  await loadHistory();
})();
