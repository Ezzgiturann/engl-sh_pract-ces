let currentMode = 'home';
let currentLevel = localStorage.getItem('epc_level') || 'B1';
let currentLanguage = localStorage.getItem('epc_language') || 'tr';
let currentUser = null;
let conversationHistory = { grammar: [], vocabulary: [], conversation: [] };
let conversationSummaries = JSON.parse(localStorage.getItem('epc_summaries') || '{"grammar":"","vocabulary":"","conversation":""}');
let isTyping = false;

const MODE_TITLES = {
    home: '🏠 Home',
    grammar: '📝 Grammar',
    'grammar-lesson': '📖 Grammar Lesson',
    vocabulary: '📚 Vocabulary',
    conversation: '💬 Chat with AI',
    'placement-test': '📊 Placement Test',
    settings: '⚙️ Settings'
};

const MODE_WELCOME = {
    home: {
        icon: '🏠',
        title: 'Welcome back',
        text: 'Choose a practice mode and keep your English study on track today.',
        suggestions: []
    },
    grammar: {
        icon: '📝',
        title: 'Grammar',
        text: 'Write an English sentence. We will correct it, explain the mistake, and suggest a more natural version.',
        suggestions: [
            'I goed to school yesterday',
            "She don't like coffee",
            'He is more taller than me',
            'We was waiting for the bus'
        ]
    },
    conversation: {
        icon: '💬',
        title: 'Chat with AI',
        text: 'Practice English conversation with level-appropriate replies.',
        suggestions: [
            "Let's talk about my weekend",
            'What is your favorite hobby?',
            'Tell me about your city',
            'I want to practice English'
        ]
    },
    vocabulary: {
        icon: '📚',
        title: 'Vocabulary',
        text: 'Learn words, practice with flashcards, and add new vocabulary.',
        suggestions: []
    },
    'grammar-lesson': {
        icon: '📖',
        title: 'Grammar Lesson',
        text: 'Study grammar rules with clear examples and notes.',
        suggestions: []
    },
};

async function init() {
    document.documentElement.lang = currentLanguage === 'tr' ? 'tr' : 'en';

    const messageInput = document.getElementById('messageInput');
    if (messageInput && !messageInput.dataset.bound) {
        messageInput.dataset.bound = 'true';
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !isTyping) sendMessage();
        });
    }

    const token = getSessionToken();
    if (!token) {
        showAuthGate();
        return;
    }

    try {
        const me = await apiMe();
        currentUser = me.user;
        currentLevel = me.user.current_level || currentLevel;
        document.getElementById('levelSelect').value = currentLevel;
        document.getElementById('levelBadge').textContent = currentLevel;
        document.getElementById('languageSelect').value = currentLanguage;
        hideAuthGate();
        switchMode('home');
    } catch (error) {
        localStorage.removeItem('epc_token');
        showAuthGate();
    }
}

function saveConversationSummaries() {
    localStorage.setItem('epc_summaries', JSON.stringify(conversationSummaries));
}

function shortenText(text, maxLength = 110) {
    const clean = (text || '').replace(/\s+/g, ' ').trim();
    if (clean.length <= maxLength) return clean;
    return clean.slice(0, maxLength - 1).trimEnd() + '…';
}

function appendSummary(existing, entry) {
    const next = existing ? `${existing}\n${entry}` : entry;
    const maxChars = 700;
    if (next.length <= maxChars) return next;
    return next.slice(next.length - maxChars);
}

function trimConversationMemory(mode) {
    const maxTurns = 6;
    if (!conversationHistory[mode]) conversationHistory[mode] = [];

    while (conversationHistory[mode].length > maxTurns) {
        const removed = conversationHistory[mode].shift();
        const summaryLine = `- User: ${shortenText(removed.user, 90)} | Assistant: ${shortenText(removed.bot, 110)}`;
        conversationSummaries[mode] = appendSummary(conversationSummaries[mode] || '', summaryLine);
    }

    saveConversationSummaries();
}

function switchMode(mode) {
    currentMode = mode;

    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.toggle('active', el.dataset.mode === mode);
    });

    document.getElementById('contentTitle').textContent = MODE_TITLES[mode] || mode;

    const levelSelector = document.getElementById('levelSelector');
    const inputArea = document.getElementById('inputArea');
    const contentBody = document.getElementById('contentBody');
    contentBody.classList.toggle('chat-view', !['home', 'placement-test', 'settings', 'vocabulary', 'grammar-lesson'].includes(mode));

    if (mode === 'home') {
        levelSelector.style.display = 'none';
        inputArea.style.display = 'none';
        renderHomeMode(contentBody);
    } else if (mode === 'placement-test') {
        levelSelector.style.display = 'none';
        inputArea.style.display = 'none';
        renderPlacementTest(contentBody);
    } else if (mode === 'settings') {
        levelSelector.style.display = 'none';
        inputArea.style.display = 'none';
        renderSettings(contentBody);
    } else if (mode === 'vocabulary') {
        levelSelector.style.display = 'none';
        inputArea.style.display = 'none';
        renderVocabularyMode(contentBody);
    } else if (mode === 'grammar-lesson') {
        levelSelector.style.display = 'none';
        inputArea.style.display = 'none';
        if (currentUser) apiTrackEvent('lesson_view', { topic: grammarLessonState.topic, category: grammarLessonState.category }).catch(() => {});
        renderGrammarLessonMode(contentBody);
    } else {
        levelSelector.style.display = 'block';
        inputArea.style.display = 'block';
        renderChatMode(contentBody, mode);
    }

    if (window.innerWidth <= 768) {
        document.getElementById('navbarNav').classList.remove('open');
    }
}

function renderHomeMode(container) {
    const displayName = currentUser ? 'Ezgi' : 'there';

    container.innerHTML = `
        <div class="home-page">
            <section class="home-hero">
                <div class="home-hero-copy home-hero-centered">
                    <div class="home-hero-main">
                        <div class="home-hero-copy-block">
                            <div class="home-kicker">English Tutor</div>
                            <h2>Welcome back, ${displayName}</h2>
                            <p>Pick up where you left off.</p>
                            <div class="home-actions">
                                <button class="btn" onclick="switchMode('grammar')">Start Learning</button>
                            </div>
                        </div>

                        <div class="home-hero-side">
                            <div class="home-side-label">Today</div>
                            <div class="home-side-value">Grammar</div>
                            <div class="home-side-note">Start with a correction or a lesson</div>
                            <div class="home-side-note">Then switch to conversation practice</div>
                        </div>
                    </div>
                    <div class="home-mini-stats">
                        <span class="home-mini-stat"><strong>Grammar</strong><small>focus</small></span>
                        <span class="home-mini-stat"><strong>Chat</strong><small>practice</small></span>
                        <span class="home-mini-stat"><strong>Words</strong><small>vocab</small></span>
                    </div>
                </div>
            </section>
        </div>
    `;
}

function renderChatMode(container, mode) {
    const welcome = MODE_WELCOME[mode] || MODE_WELCOME.grammar;
    const history = conversationHistory[mode] || [];

    if (history.length > 0) {
        container.innerHTML = '';
        if (mode === 'grammar') {
            history.forEach(msg => {
                addGrammarResult(container, msg.user, msg.bot);
            });
        } else {
            history.forEach(msg => {
                addMessageToContainer(container, 'user', msg.user);
                addMessageToContainer(container, 'bot', msg.bot);
            });
        }
    } else {
        container.innerHTML = `
            <div class="welcome-screen" id="welcomeScreen">
                <div class="welcome-icon">${welcome.icon}</div>
                <h2>${welcome.title}</h2>
                <p>${welcome.text}</p>
                <div class="suggestions">
                    ${welcome.suggestions.map(s => `<button class="suggestion" onclick="sendSuggestion(this)">${s}</button>`).join('')}
                </div>
            </div>
        `;
    }
}

function parseGrammarResponse(text) {
    const result = { yourSentence: '', correctSentence: '', explanation: '', betterVersion: '', grammarLesson: '' };
    const sectionMap = {
        'your sentence': 'yourSentence',
        'correct sentence': 'correctSentence',
        'explanation': 'explanation',
        'better version': 'betterVersion',
        'grammar lesson': 'grammarLesson',
        'topic': 'grammarLesson',
        'rule': 'grammarLesson',
        'examples': 'grammarLesson',
        'common mistake': 'grammarLesson',
        'turkish note': 'grammarLesson'
    };

    const lines = text.split('\n');
    let currentKey = '';

    for (const rawLine of lines) {
        const line = rawLine.trim();
        const headerMatch = line.match(/^([A-Za-z ][A-Za-z ]*):\s*(.*)$/);

        if (headerMatch) {
            const header = headerMatch[1].toLowerCase().trim();
            const mappedKey = sectionMap[header];
            if (mappedKey) {
                currentKey = mappedKey;
                const value = headerMatch[2].trim();
                if (value) {
                    result[currentKey] = result[currentKey]
                        ? `${result[currentKey]}\n${value}`
                        : value;
                }
                continue;
            }
        }

        if (currentKey && line) {
            result[currentKey] = result[currentKey]
                ? `${result[currentKey]}\n${line}`
                : line;
        }
    }

    if (!result.yourSentence && !result.correctSentence && !result.explanation && !result.betterVersion && !result.grammarLesson) {
        result.explanation = text.trim();
    }

    return result;
}

function addGrammarResult(container, userText, botResponse) {
    const welcome = document.getElementById('welcomeScreen');
    if (welcome) welcome.remove();

    const parsed = parseGrammarResponse(botResponse);

    const wrapper = document.createElement('div');
    wrapper.className = 'grammar-result';
    wrapper.style.animation = 'fadeIn 0.3s ease';

    const sections = [
        { label: 'Your sentence', value: parsed.yourSentence || userText, color: '' },
        { label: 'Correct sentence', value: parsed.correctSentence, color: 'var(--success)' },
        { label: 'Explanation', value: parsed.explanation, color: 'var(--primary-light)' },
        { label: 'Better version', value: parsed.betterVersion, color: 'var(--warning)' },
        { label: 'Grammar lesson', value: parsed.grammarLesson, color: 'var(--primary)' },
    ];

    sections.forEach(s => {
        if (!s.value) return;
        const div = document.createElement('div');
        div.className = 'grammar-section';
        const label = document.createElement('div');
        label.className = 'grammar-label';
        label.style.color = s.color;
        label.textContent = s.label;

        const text = document.createElement('div');
        text.className = 'grammar-text';
        text.textContent = s.value;

        div.appendChild(label);
        div.appendChild(text);
        wrapper.appendChild(div);
    });

    container.appendChild(wrapper);
    container.scrollTop = container.scrollHeight;
}

function addMessageToContainer(container, role, text) {
    const welcome = document.getElementById('welcomeScreen');
    if (welcome) welcome.remove();

    const msg = document.createElement('div');
    msg.className = `message ${role}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'user' ? '👤' : '🎓';

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = text;

    msg.appendChild(avatar);
    msg.appendChild(bubble);
    container.appendChild(msg);
    container.scrollTop = container.scrollHeight;
}

function addTypingIndicator(container) {
    const welcome = document.getElementById('welcomeScreen');
    if (welcome) welcome.remove();

    const msg = document.createElement('div');
    msg.className = 'message bot';
    msg.id = 'typingIndicator';

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = '🎓';

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.innerHTML = '<div class="typing"><span></span><span></span><span></span></div>';

    msg.appendChild(avatar);
    msg.appendChild(bubble);
    container.appendChild(msg);
    container.scrollTop = container.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.remove();
}

function sendSuggestion(el) {
    document.getElementById('messageInput').value = el.textContent;
    sendMessage();
}

async function sendMessage() {
    const input = document.getElementById('messageInput');
    const text = input.value.trim();
    if (!text || isTyping) return;

    isTyping = true;
    document.getElementById('sendBtn').disabled = true;
    input.value = '';

    const container = document.getElementById('contentBody');

    if (currentMode === 'grammar') {
        addMessageToContainer(container, 'user', text);
    } else {
        addMessageToContainer(container, 'user', text);
    }

    if (!conversationHistory[currentMode]) conversationHistory[currentMode] = [];
    conversationHistory[currentMode].push({ user: text, bot: '' });

    addTypingIndicator(container);

    try {
        let data;

        if (currentMode === 'grammar') {
            data = await apiGrammarCheck(text, currentLanguage);
        } else {
            const recentHistory = conversationHistory[currentMode].slice(0, -1).slice(-6);
            data = await apiChat(
                text,
                currentMode,
                currentLevel,
                recentHistory,
                conversationSummaries[currentMode] || ''
            );
        }
        try {
            removeTypingIndicator();

            const botResponse = currentMode === 'grammar' ? data.formatted_response : data.response;
            conversationHistory[currentMode][conversationHistory[currentMode].length - 1].bot = botResponse;

            if (currentMode === 'grammar') {
                addGrammarResult(container, text, botResponse);
            } else {
                addMessageToContainer(container, 'bot', botResponse);
                trimConversationMemory(currentMode);
            }
        } catch (renderError) {
            console.error('Render error:', renderError);
        }
    } catch (error) {
        removeTypingIndicator();
        console.error('Error:', error);
    }

    isTyping = false;
    document.getElementById('sendBtn').disabled = false;
    input.focus();
}

function changeLevel(level) {
    currentLevel = level;
    localStorage.setItem('epc_level', level);
    document.getElementById('levelBadge').textContent = level;
    if (currentUser) apiTrackEvent('level_changed', { level }).catch(() => {});
}

function changeLanguage(language) {
    currentLanguage = language;
    localStorage.setItem('epc_language', language);
    document.documentElement.lang = language === 'tr' ? 'tr' : 'en';

    const headerSelect = document.getElementById('languageSelect');
    if (headerSelect) headerSelect.value = language;

    const settingsSelect = document.getElementById('settingsLanguageSelect');
    if (settingsSelect) settingsSelect.value = language;

    if (currentMode === 'grammar-lesson') {
        renderGrammarLessonMode(document.getElementById('contentBody'));
    } else if (currentMode === 'grammar') {
        switchMode('grammar');
    } else if (currentMode === 'home') {
        renderHomeMode(document.getElementById('contentBody'));
    }
}

function clearHistory() {
    conversationHistory = { grammar: [], vocabulary: [], conversation: [] };
    conversationSummaries = { grammar: '', vocabulary: '', conversation: '' };
    saveConversationSummaries();
    switchMode(currentMode);
}

function toggleNavbarMenu() {
    document.getElementById('navbarNav').classList.toggle('open');
}

document.addEventListener('click', (e) => {
    const nav = document.getElementById('navbarNav');
    const toggle = document.querySelector('.navbar-toggle');
    if (window.innerWidth <= 768 && nav && nav.classList.contains('open') && toggle && !nav.contains(e.target) && !toggle.contains(e.target)) {
        nav.classList.remove('open');
    }
});

document.addEventListener('DOMContentLoaded', init);
