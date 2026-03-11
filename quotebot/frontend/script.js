/**
 * QuoteBot — Frontend Script
 * Connects to the Flask NLP backend at /webhooks/rest/webhook
 */

// ── Config ─────────────────────────────────────────────
const SERVER_URL = 'http://localhost:5005/webhooks/rest/webhook';
let sessionId  = 'user_' + Date.now() + '_' + Math.random().toString(36).slice(2, 9);
let chatActive = false;

// ── DOM refs ────────────────────────────────────────────
const welcomeEl    = document.getElementById('welcome');
const messagesEl   = document.getElementById('messages');
const typingEl     = document.getElementById('typing');
const quickEl      = document.getElementById('quickActions');
const inputEl      = document.getElementById('userInput');
const sendBtn      = document.getElementById('sendBtn');
const clearBtn     = document.getElementById('clearBtn');
const dailyBtn     = document.getElementById('dailyQuoteBtn');
const randomBtn    = document.getElementById('randomBtn');
const voiceBtn     = document.getElementById('voiceBtn');
const emojiBtn     = document.getElementById('emojiBtn');
const menuBtn      = document.getElementById('menuBtn');
const sidebar      = document.getElementById('sidebar');
const statusText   = document.getElementById('statusText');
const statusPill   = document.querySelector('.status-pill');
const statusDot    = document.querySelector('.status-dot');

// ── Init ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  restoreHistory();
  attachListeners();
  checkServerStatus();
  inputEl.focus();
});

function attachListeners() {
  // Send
  sendBtn.addEventListener('click', handleSend);
  inputEl.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  });

  // Sidebar nav buttons (category)
  document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const cat = btn.dataset.cat;
      const msgs = {
        motivation: 'motivate me',
        success:    'success quote',
        love:       'love quote',
        humor:      'tell me a joke',
        inspiration:'inspire me',
        wisdom:     'give me wisdom',
      };
      dispatch(msgs[cat] || `${cat} quote`);
      closeSidebar();
    });
  });

  // Emotion buttons
  document.querySelectorAll('.emo-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const emo = btn.dataset.emo;
      const msgs = {
        happy:    "I'm feeling happy today!",
        sad:      "I feel sad",
        stressed: "I'm really stressed",
        excited:  "I'm so excited",
        tired:    "I'm exhausted and tired",
        anxious:  "I feel anxious",
        lonely:   "I feel lonely",
        romantic: "I'm feeling romantic",
      };
      dispatch(msgs[emo] || `I feel ${emo}`);
      closeSidebar();
    });
  });

  // Welcome cards
  document.querySelectorAll('.card').forEach(card => {
    card.addEventListener('click', () => dispatch(card.dataset.msg));
  });

  // Quick actions
  document.querySelectorAll('.quick-btn').forEach(btn => {
    btn.addEventListener('click', () => dispatch(btn.dataset.msg));
  });

  // Sidebar footer
  dailyBtn.addEventListener('click', () => { dispatch('daily quote'); closeSidebar(); });
  randomBtn.addEventListener('click', () => { dispatch('random quote'); closeSidebar(); });
  clearBtn.addEventListener('click', clearChat);

  // Utilities
  voiceBtn.addEventListener('click', handleVoice);
  emojiBtn.addEventListener('click', insertEmoji);
  menuBtn.addEventListener('click', toggleSidebar);

  // Close sidebar on outside click (mobile)
  document.addEventListener('click', e => {
    if (sidebar.classList.contains('open') &&
        !sidebar.contains(e.target) &&
        e.target !== menuBtn) {
      closeSidebar();
    }
  });
}

// ── Core send flow ──────────────────────────────────────
function handleSend() {
  const text = inputEl.value.trim();
  if (!text) return;
  dispatch(text);
  inputEl.value = '';
}

async function dispatch(text) {
  if (!text) return;
  addUserMessage(text);
  showTyping();

  try {
    const res = await fetch(SERVER_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sender: sessionId, message: text }),
    });

    if (!res.ok) throw new Error(`Server error ${res.status}`);
    const data = await res.json();
    hideTyping();

    if (data && data.length > 0) {
      // Collect all text parts
      const parts = data.map(d => d.text || '').filter(Boolean);
      addBotMessage(parts);
    } else {
      addBotMessage(["I'm here! Try asking for motivation, love quotes, or tell me how you're feeling."]);
    }
  } catch (err) {
    hideTyping();
    addBotMessage([
      "⚠️ Can't reach the server.",
      "Make sure the Python server is running:\n\npython app.py\n\nThen refresh the page."
    ]);
    setStatus('offline');
  }

  saveHistory();
}

// ── Message rendering ───────────────────────────────────
function activateChat() {
  if (!chatActive) {
    welcomeEl.classList.add('hidden');
    messagesEl.classList.remove('hidden');
    quickEl.classList.remove('hidden');
    chatActive = true;
  }
}

function addUserMessage(text) {
  activateChat();
  const row = document.createElement('div');
  row.className = 'message-row user';
  row.innerHTML = `
    <div class="msg-avatar user"><i class="fas fa-user"></i></div>
    <div class="msg-bubble">
      ${escHtml(text)}
      <div class="msg-time">${now()}</div>
    </div>
  `;
  messagesEl.appendChild(row);
  scrollBottom();
}

function addBotMessage(parts) {
  activateChat();
  const row = document.createElement('div');
  row.className = 'message-row bot';

  // Build bubble content
  let inner = '';
  for (const part of parts) {
    if (looksLikeQuote(part)) {
      inner += renderQuote(part);
    } else {
      inner += `<div class="msg-prefix">${escHtml(part).replace(/\n/g, '<br>')}</div>`;
    }
  }
  inner += `<div class="msg-time">${now()}</div>`;

  row.innerHTML = `
    <div class="msg-avatar">✦</div>
    <div class="msg-bubble">${inner}</div>
  `;
  messagesEl.appendChild(row);
  scrollBottom();
}

function looksLikeQuote(text) {
  return (text.startsWith('"') || text.startsWith('\u201c') || text.includes('\u2014') || text.includes('— '));
}

function renderQuote(text) {
  // Split "quote" — Author
  const dashIdx = text.lastIndexOf('—');
  let quoteText = text, author = '';
  if (dashIdx > 0) {
    quoteText = text.slice(0, dashIdx).trim();
    author    = text.slice(dashIdx).trim();
  }
  // Strip outer quotes
  quoteText = quoteText.replace(/^[""\u201c\u201d]+|[""\u201c\u201d]+$/g, '').trim();
  return `
    <div class="msg-quote">${escHtml(quoteText)}</div>
    ${author ? `<div class="msg-author">${escHtml(author)}</div>` : ''}
  `;
}

// ── Typing indicator ─────────────────────────────────────
function showTyping() {
  typingEl.classList.remove('hidden');
  scrollBottom();
}
function hideTyping() {
  typingEl.classList.add('hidden');
}

// ── Utilities ────────────────────────────────────────────
function scrollBottom() {
  const wrap = document.querySelector('.chat-wrap');
  wrap.scrollTop = wrap.scrollHeight;
}

function now() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function escHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ── Sidebar ──────────────────────────────────────────────
function toggleSidebar() {
  sidebar.classList.toggle('open');
}
function closeSidebar() {
  sidebar.classList.remove('open');
}

// ── Status check ─────────────────────────────────────────
async function checkServerStatus() {
  try {
    const res = await fetch(SERVER_URL.replace('/webhooks/rest/webhook', '/health'));
    if (res.ok) {
      const data = await res.json();
      setStatus('online', `Online · ${data.quotes_loaded || '100+'} quotes`);
    }
  } catch {
    setStatus('offline');
  }
}

function setStatus(state, label) {
  if (state === 'offline') {
    statusDot.style.background = 'var(--red)';
    statusPill.style.borderColor = 'rgba(248,113,113,0.3)';
    statusPill.style.background = 'rgba(248,113,113,0.08)';
    statusPill.style.color = 'var(--red)';
    statusText.textContent = 'Offline';
  } else {
    statusDot.style.background = 'var(--green)';
    statusText.textContent = label || 'Online';
  }
}

// ── Clear chat ────────────────────────────────────────────
function clearChat() {
  if (!confirm('Clear all messages?')) return;
  messagesEl.innerHTML = '';
  messagesEl.classList.add('hidden');
  welcomeEl.classList.remove('hidden');
  quickEl.classList.add('hidden');
  chatActive = false;
  sessionId = 'user_' + Date.now() + '_' + Math.random().toString(36).slice(2, 9);
  localStorage.removeItem('qb_history');
  closeSidebar();
}

// ── History persistence ───────────────────────────────────
function saveHistory() {
  try {
    localStorage.setItem('qb_history', messagesEl.innerHTML);
  } catch {}
}

function restoreHistory() {
  try {
    const saved = localStorage.getItem('qb_history');
    if (saved && saved.trim()) {
      messagesEl.innerHTML = saved;
      welcomeEl.classList.add('hidden');
      messagesEl.classList.remove('hidden');
      quickEl.classList.remove('hidden');
      chatActive = true;
      scrollBottom();
    }
  } catch {}
}

// ── Voice input ───────────────────────────────────────────
let recognition = null;
function handleVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    alert('Speech recognition is not supported in this browser. Try Chrome or Edge.');
    return;
  }
  if (recognition) {
    recognition.stop();
    recognition = null;
    voiceBtn.classList.remove('recording');
    return;
  }
  recognition = new SR();
  recognition.lang = 'en-US';
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  voiceBtn.classList.add('recording');

  recognition.onresult = e => {
    const t = e.results[0][0].transcript;
    inputEl.value = t;
    inputEl.focus();
  };
  recognition.onerror = () => {
    voiceBtn.classList.remove('recording');
    recognition = null;
  };
  recognition.onend = () => {
    voiceBtn.classList.remove('recording');
    recognition = null;
  };
  recognition.start();
}

// ── Emoji ─────────────────────────────────────────────────
const EMOJIS = ['😊','😄','😍','🤔','😢','😰','🎉','💪','🌟','❤️','✨','🔥','💯','🙏','😎','🥺'];
function insertEmoji() {
  const emoji = EMOJIS[Math.floor(Math.random() * EMOJIS.length)];
  const s = inputEl.selectionStart;
  const e = inputEl.selectionEnd;
  inputEl.value = inputEl.value.slice(0, s) + emoji + inputEl.value.slice(e);
  inputEl.selectionStart = inputEl.selectionEnd = s + emoji.length;
  inputEl.focus();
}
