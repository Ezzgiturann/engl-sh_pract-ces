function getSessionToken() {
    return localStorage.getItem('epc_token') || '';
}

function authHeaders(extra = {}) {
    const token = getSessionToken();
    return token ? { ...extra, 'X-Session-Token': token } : extra;
}

async function apiGrammarCheck(message, language = 'tr') {
    const res = await fetch('/api/grammar_correct', {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ message, mode: 'grammar', level: 'B1', history: [], language })
    });
    if (!res.ok) throw new Error('Grammar check failed');
    return res.json();
}

async function apiChat(message, mode, level, history, summary = '') {
    const res = await fetch('/api/chat', {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ message, mode, level, history, summary })
    });
    if (!res.ok) throw new Error('Chat request failed');
    return res.json();
}

async function apiGetTest() {
    const res = await fetch('/api/test', { headers: authHeaders() });
    if (!res.ok) throw new Error('Failed to get test');
    return res.json();
}

async function apiSubmitTest(answers) {
    const res = await fetch('/api/test/submit', {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ answers })
    });
    if (!res.ok) throw new Error('Failed to submit test');
    return res.json();
}

async function apiGenerateVocabulary() {
    const res = await fetch('/api/generate_vocabulary', {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: '{}'
    });
    if (!res.ok) throw new Error('Failed to generate vocabulary');
    return res.json();
}

async function apiRegister(email, password) {
    const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
    });
    if (!res.ok) throw new Error((await res.json()).detail || 'Registration failed');
    return res.json();
}

async function apiLogin(email, password) {
    const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
    });
    if (!res.ok) throw new Error((await res.json()).detail || 'Login failed');
    return res.json();
}

async function apiMe() {
    const res = await fetch('/api/auth/me', { headers: authHeaders() });
    if (!res.ok) throw new Error('Not authenticated');
    return res.json();
}

async function apiLogout() {
    const res = await fetch('/api/auth/logout', {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' })
    });
    if (!res.ok) throw new Error('Logout failed');
    return res.json();
}

async function apiProgress() {
    const res = await fetch('/api/progress', { headers: authHeaders() });
    if (!res.ok) throw new Error('Failed to load progress');
    return res.json();
}

async function apiTrackEvent(eventType, payload = {}) {
    const res = await fetch('/api/progress/event', {
        method: 'POST',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ event_type: eventType, payload })
    });
    if (!res.ok) throw new Error('Failed to track event');
    return res.json();
}
