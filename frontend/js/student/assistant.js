/** Student AI Campus Assistant controller (strictly backend-mediated, zero API keys in frontend). */
(async () => {
  const user = await SC_NAV.initAppPage({ role: 'student', activePage: 'assistant', pageTitle: 'AI Campus Assistant' });
  if (!user) return;

  const messagesEl = document.getElementById('chat-messages');
  const inputEl = document.getElementById('chat-input');
  const sendBtn = document.getElementById('chat-send');

  const scrollToBottom = () => {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  };

  const appendMessage = (role, text, sources = [], mode = '') => {
    const bubble = document.createElement('div');
    bubble.className = `sc-msg ${role}`;
    let html = `<div>${SC_COMMON.escapeHtml(text)}</div>`;
    if (role === 'assistant' && sources.length > 0) {
      html += `<div class="sc-source-chips">${sources.map((s) => `
        <a class="sc-source-chip" href="${SC_COMMON.escapeHtml(s.link || '#')}">
          <i class="bi bi-link-45deg"></i>${SC_COMMON.escapeHtml(s.type)}: ${SC_COMMON.escapeHtml(s.title)}
        </a>`).join('')}</div>`;
    }
    if (role === 'assistant' && mode) {
      const label = mode === 'gemini_verified' ? 'Gemini • Verified DB' : mode === 'policy_guard' ? 'Policy Guard' : 'Verified SmartCampus DB';
      html += `<div class="text-muted mt-1" style="font-size:0.7rem;">${label}</div>`;
    }
    bubble.innerHTML = html;
    messagesEl.appendChild(bubble);
    scrollToBottom();
  };

  const renderGreeting = () => {
    messagesEl.innerHTML = '';
    appendMessage(
      'assistant',
      `Hello ${user.full_name.split(' ')[0]}! I am the SmartCampus AI Assistant. Ask me about notices, upcoming events, examination schedules, holidays, placement updates, or the status of your own complaints.`
    );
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
    const q = questionText.trim();
    if (q.length < 2) return;
    inputEl.value = '';
    sendBtn.disabled = true;
    appendMessage('user', q);

    const typing = document.createElement('div');
    typing.className = 'sc-msg assistant text-muted';
    typing.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Checking verified campus records...';
    messagesEl.appendChild(typing);
    scrollToBottom();

    try {
      const res = await SC_API.post('/assistant/ask', { question: q });
      typing.remove();
      appendMessage('assistant', res.answer, res.sources || [], res.mode);
    } catch (err) {
      typing.remove();
      appendMessage('assistant', `Unable to process your request right now: ${err.message}`);
    } finally {
      sendBtn.disabled = false;
      inputEl.focus();
    }
  };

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
