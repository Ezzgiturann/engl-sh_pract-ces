let testState = {
    questions: [],
    answers: [],
    currentIndex: 0,
    submitted: false,
    results: null
};

async function renderPlacementTest(container) {
    if (!testState.submitted) {
        if (testState.questions.length === 0) {
            try {
                testState.questions = await apiGetTest();
            } catch (e) {
                container.innerHTML = '<p style="text-align:center;color:var(--error);">Failed to load test. Please refresh.</p>';
                return;
            }
        }
        renderTestQuestion(container);
    } else if (testState.results) {
        renderTestResults(container);
    }
}

function renderTestQuestion(container) {
    const q = testState.questions[testState.currentIndex];
    const total = testState.questions.length;
    const progress = ((testState.currentIndex) / total) * 100;
    const selectedAnswer = testState.answers[testState.currentIndex];

    container.innerHTML = `
        <div class="test-container">
            <h2 style="margin-bottom:8px;">📊 Seviye Belirleme Testi</h2>
            <p style="color:var(--text-muted);margin-bottom:16px;">Seviyenizi belirlemek için ${total} soruluk testi tamamlayın.</p>
            <div class="test-progress"><div class="test-progress-bar" style="width:${progress}%"></div></div>
            <p style="color:var(--text-muted);margin-bottom:16px;">Question ${testState.currentIndex + 1} of ${total}</p>
            <div class="test-question">
                <div class="level-tag">${q.level}</div>
                <div class="question-text">${q.question}</div>
                <div class="test-options">
                    ${q.options.map((opt, i) => `
                        <button class="test-option ${selectedAnswer === i ? 'selected' : ''}"
                                onclick="selectTestAnswer(${i})">
                            ${opt}
                        </button>
                    `).join('')}
                </div>
            </div>
            <div style="display:flex;justify-content:space-between;margin-top:16px;">
                <button class="btn btn-secondary" ${testState.currentIndex === 0 ? 'disabled' : ''} onclick="prevTestQuestion()">← Previous</button>
                ${testState.currentIndex === total - 1
                    ? `<button class="btn" onclick="submitTest()">Submit Test</button>`
                    : `<button class="btn" onclick="nextTestQuestion()">Next →</button>`
                }
            </div>
        </div>
    `;
}

function selectTestAnswer(index) {
    testState.answers[testState.currentIndex] = index;
    renderTestQuestion(document.getElementById('contentBody'));
}

function nextTestQuestion() {
    if (testState.currentIndex < testState.questions.length - 1) {
        testState.currentIndex++;
        renderTestQuestion(document.getElementById('contentBody'));
    }
}

function prevTestQuestion() {
    if (testState.currentIndex > 0) {
        testState.currentIndex--;
        renderTestQuestion(document.getElementById('contentBody'));
    }
}

async function submitTest() {
    const unanswered = testState.questions.filter((_, i) => testState.answers[i] === undefined);
    if (unanswered.length > 0) {
        alert(`Please answer all questions. ${unanswered.length} remaining.`);
        return;
    }

    try {
        testState.results = await apiSubmitTest(testState.answers);
        testState.submitted = true;

        localStorage.setItem('epc_level', testState.results.recommended_level);
        currentLevel = testState.results.recommended_level;
        document.getElementById('levelSelect').value = currentLevel;
        document.getElementById('levelBadge').textContent = currentLevel;

        renderTestResults(document.getElementById('contentBody'));
    } catch (e) {
        alert('Failed to submit test. Please try again.');
    }
}

function renderTestResults(container) {
    const r = testState.results;

    container.innerHTML = `
        <div class="test-container">
            <div class="test-result">
                <div class="score">${r.score}%</div>
                <div class="level-recommended">Recommended Level: ${r.recommended_level}</div>
                <p style="color:var(--text-muted);margin-bottom:24px;">
                    ${r.correct} out of ${r.total} correct
                </p>
                <div class="level-breakdown">
                    ${Object.keys(r.level_scores).map(level => `
                        <div class="level-row">
                            <span>${level}</span>
                            <span>${r.level_scores[level]}/${r.level_totals[level]}</span>
                        </div>
                    `).join('')}
                </div>
                <div style="margin-top:24px;display:flex;gap:8px;justify-content:center;">
                    <button class="btn" onclick="startConversationFromTest()">Start Practicing</button>
                    <button class="btn btn-secondary" onclick="retakeTest()">Retake Test</button>
                </div>
            </div>
        </div>
    `;
}

function retakeTest() {
    testState = {
        questions: [],
        answers: [],
        currentIndex: 0,
        submitted: false,
        results: null
    };
    renderPlacementTest(document.getElementById('contentBody'));
}

function startConversationFromTest() {
    switchMode('conversation');
}

function renderSettings(container) {
    container.innerHTML = `
        <div class="settings-container">
            <div class="settings-section">
                <h3>🎯 Seviye Ayarları</h3>
                <div class="settings-row">
                    <label>Mevcut Seviye</label>
                    <select onchange="changeLevel(this.value)">
                        <option value="A1" ${currentLevel==='A1'?'selected':''}>A1 - Beginner</option>
                        <option value="A2" ${currentLevel==='A2'?'selected':''}>A2 - Elementary</option>
                        <option value="B1" ${currentLevel==='B1'?'selected':''}>B1 - Intermediate</option>
                        <option value="B2" ${currentLevel==='B2'?'selected':''}>B2 - Upper-Intermediate</option>
                        <option value="C1" ${currentLevel==='C1'?'selected':''}>C1 - Advanced</option>
                    </select>
                </div>
                <div class="settings-row">
                    <label>Seviye Testi</label>
                    <button class="btn" onclick="switchMode('placement-test')">Teste Başla</button>
                </div>
            </div>

            <div class="settings-section">
                <h3>🌐 Dil Ayarları</h3>
                <div class="settings-row">
                    <label>Arayüz Dili</label>
                    <select id="settingsLanguageSelect" onchange="changeLanguage(this.value)">
                        <option value="tr" ${currentLanguage==='tr'?'selected':''}>Türkçe</option>
                        <option value="en" ${currentLanguage==='en'?'selected':''}>English</option>
                    </select>
                </div>
                <p style="color:var(--text-muted);font-size:13px;margin-top:8px;">Grammar açıklamaları ve grammar lesson bu dile göre üretilecek.</p>
            </div>

            <div class="settings-section">
                <h3>👤 Account</h3>
                <div class="settings-row">
                    <label>Signed In As</label>
                    <span style="color:var(--text-muted);font-size:13px;">${currentUser ? currentUser.email : 'Not loaded'}</span>
                </div>
                <div class="settings-row">
                    <label>Logout</label>
                    <button class="btn btn-secondary" onclick="handleLogout()">Sign Out</button>
                </div>
            </div>

            <div class="settings-section">
                <h3>💬 Sohbet Ayarları</h3>
                <div class="settings-row">
                    <label>Sohbet Geçmişini Temizle</label>
                    <button class="btn btn-secondary" onclick="clearHistory()">Temizle</button>
                </div>
            </div>

            <div class="settings-section">
                <h3>ℹ️ Hakkında</h3>
                <div class="settings-row">
                    <label>Model</label>
                    <span style="color:var(--text-muted);font-size:13px;">Qwen2.5-0.5B-Instruct + LoRA</span>
                </div>
                <div class="settings-row">
                    <label>Framework</label>
                    <span style="color:var(--text-muted);font-size:13px;">PyTorch + Hugging Face</span>
                </div>
                <div class="settings-row">
                    <label>Donanım</label>
                    <span style="color:var(--text-muted);font-size:13px;">Apple Silicon M4, 16GB RAM</span>
                </div>
                <div class="settings-row">
                    <label>Veri Seti</label>
                    <span style="color:var(--text-muted);font-size:13px;">grammarly/coedit + TutorChat</span>
                </div>
                <div class="settings-row">
                    <label>Fine-Tuning</label>
                    <span style="color:var(--text-muted);font-size:13px;">LoRA (540K params, 0.11%)</span>
                </div>
            </div>
        </div>
    `;
}

function clearHistory() {
    conversationHistory = { grammar: [], vocabulary: [], conversation: [] };
    if (typeof conversationSummaries !== 'undefined') {
        conversationSummaries = { grammar: '', vocabulary: '', conversation: '' };
        if (typeof saveConversationSummaries === 'function') saveConversationSummaries();
    }
    switchMode(currentMode);
}
