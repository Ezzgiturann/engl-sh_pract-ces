let vocabState = {
    filter: '',
    search: '',
    showAddForm: false,
    showAddCategoryForm: false
};

function getAllWords() {
    const userWords = JSON.parse(localStorage.getItem('epc_words') || '[]');
    return [...BUILT_IN_WORDS, ...userWords];
}

function getUserWords() {
    return JSON.parse(localStorage.getItem('epc_words') || '[]');
}

function addUserWord(word) {
    const userWords = getUserWords();
    word.id = 'u' + Date.now();
    userWords.push(word);
    localStorage.setItem('epc_words', JSON.stringify(userWords));
}

function deleteUserWord(id) {
    let userWords = getUserWords();
    userWords = userWords.filter(w => w.id !== id);
    localStorage.setItem('epc_words', JSON.stringify(userWords));
    renderVocabularyMode(document.getElementById('contentBody'));
}

function getAllCategories() {
    const userWords = getUserWords();
    const userCats = JSON.parse(localStorage.getItem('epc_categories') || '[]');
    const builtInCats = [...BUILT_IN_CATEGORIES];
    const wordCats = [...new Set(userWords.map(w => w.category).filter(Boolean))];
    return [...new Set([...builtInCats, ...userCats, ...wordCats])];
}

function addCategory(name) {
    const cats = JSON.parse(localStorage.getItem('epc_categories') || '[]');
    if (!cats.includes(name)) {
        cats.push(name);
        localStorage.setItem('epc_categories', JSON.stringify(cats));
    }
}

function deleteCategory(name) {
    if (BUILT_IN_CATEGORIES.includes(name)) return;
    let cats = JSON.parse(localStorage.getItem('epc_categories') || '[]');
    cats = cats.filter(c => c !== name);
    localStorage.setItem('epc_categories', JSON.stringify(cats));
    if (vocabState.filter === name) vocabState.filter = 'All';
    renderVocabularyMode(document.getElementById('contentBody'));
}

function renderVocabularyMode(container) {
    const allWords = getAllWords();
    const userWords = getUserWords();
    const categories = getAllCategories();

    const filtered = allWords.filter(w => {
        const matchCat = !vocabState.filter || w.category === vocabState.filter;
        const matchSearch = !vocabState.search || w.word.toLowerCase().includes(vocabState.search.toLowerCase());
        return matchCat && matchSearch;
    });

    const catCount = vocabState.filter ? filtered.length : 0;
    const catLabel = vocabState.filter ? ` — ${vocabState.filter} (${catCount} words)` : '';

    container.innerHTML = `
        <div class="vocab-toolbar">
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
                <button class="cat-btn ${!vocabState.filter?'active-cat':''}" onclick="vocabState.filter='';renderVocabularyMode(document.getElementById('contentBody'))">All</button>
                ${categories.map(c => `<button class="cat-btn ${vocabState.filter===c?'active-cat':''}" onclick="vocabState.filter='${c}';renderVocabularyMode(document.getElementById('contentBody'))">${c}</button>`).join('')}
            </div>
        </div>

        <div class="vocab-toolbar" style="margin-top:8px;">
            <input type="text" placeholder="Search words..." value="${vocabState.search}" oninput="vocabState.search=this.value;renderVocabularyMode(document.getElementById('contentBody'))" style="flex:1;">
            <button class="btn" onclick="toggleAddWordForm()">+ Add Word</button>
            <button class="btn btn-secondary" onclick="toggleAddCategoryForm()">+ Add Category</button>
        </div>

        ${catLabel ? `<p style="color:var(--text-muted);font-size:13px;margin-top:4px;">Showing:${catLabel}</p>` : ''}

        <div class="add-word-form ${vocabState.showAddForm ? 'visible' : ''}" id="addWordForm">
            <h3>Add New Word</h3>
            <div class="form-group">
                <label>Word</label>
                <input type="text" id="newWord" placeholder="e.g. ubiquitous">
            </div>
            <div class="form-group">
                <label>Definition (English)</label>
                <input type="text" id="newDef" placeholder="e.g. found everywhere">
            </div>
            <div class="form-group">
                <label>Turkish Meaning</label>
                <input type="text" id="newTurkish" placeholder="e.g. her yerde bulunan">
            </div>
            <div class="form-group">
                <label>Example Sentence</label>
                <input type="text" id="newExample" placeholder="e.g. Smartphones are ubiquitous.">
            </div>
            <div class="form-group">
                <label>Category</label>
                <select id="newCategory">
                    ${categories.map(c => `<option value="${c}" ${vocabState.filter===c?'selected':''}>${c}</option>`).join('')}
                </select>
            </div>
            <div class="form-actions">
                <button class="btn" onclick="saveNewWord()">Save</button>
                <button class="btn btn-secondary" onclick="toggleAddWordForm()">Cancel</button>
            </div>
        </div>

        <div class="add-word-form ${vocabState.showAddCategoryForm ? 'visible' : ''}" id="addCategoryForm">
            <h3>Add New Category</h3>
            <div class="form-group">
                <label>Category Name</label>
                <input type="text" id="newCategoryName" placeholder="e.g. Sports, Music, Food...">
            </div>
            <div class="form-actions">
                <button class="btn" onclick="saveNewCategory()">Save</button>
                <button class="btn btn-secondary" onclick="toggleAddCategoryForm()">Cancel</button>
            </div>
        </div>

        ${!vocabState.filter ? `
            <div class="category-sections">
                ${categories.map(c => {
                    const catWords = allWords.filter(w => w.category === c && (!vocabState.search || w.word.toLowerCase().includes(vocabState.search.toLowerCase())));
                    if (catWords.length === 0) return '';
                    return `
                        <div class="category-section">
                            <div class="category-header" onclick="vocabState.filter='${c}';renderVocabularyMode(document.getElementById('contentBody'))">
                                <h3>${c} <span class="word-count">${catWords.length}</span></h3>
                                <span class="arrow">→</span>
                            </div>
                            <div class="flashcard-grid">
                                ${catWords.slice(0, 6).map(w => `
                                    <div class="flashcard" onclick="this.classList.toggle('flipped')">
                                        <div class="flashcard-inner">
                                            <div class="flashcard-front">
                                                <div class="word">${w.word}</div>
                                            </div>
                                            <div class="flashcard-back">
                                                <div class="definition">${w.definition}</div>
                                                <div class="turkish">${w.turkish}</div>
                                            </div>
                                        </div>
                                    </div>
                                `).join('')}
                                ${catWords.length > 6 ? `<div class="flashcard show-more" onclick="vocabState.filter='${c}';renderVocabularyMode(document.getElementById('contentBody'))"><div class="flashcard-inner"><div class="flashcard-front"><div class="word">+${catWords.length - 6} more</div></div></div></div>` : ''}
                            </div>
                        </div>
                    `;
                }).join('')}
            </div>
        ` : `
            <div class="flashcard-grid">
                ${filtered.map(w => `
                    <div class="flashcard" onclick="this.classList.toggle('flipped')">
                        <div class="flashcard-inner">
                            <div class="flashcard-front">
                                <div class="word">${w.word}</div>
                                <div class="category-tag">${w.category}</div>
                            </div>
                            <div class="flashcard-back">
                                <div class="definition">${w.definition}</div>
                                <div class="turkish">${w.turkish}</div>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        `}

        ${userWords.length > 0 ? `
            <h3 style="margin-top:24px;margin-bottom:12px;">Your Words (${userWords.length})</h3>
            <div class="word-list">
                ${userWords.map(w => `
                    <div class="word-item">
                        <div class="word-info">
                            <div class="word-name">${w.word}</div>
                            <div class="word-def">${w.turkish} — ${w.example}</div>
                        </div>
                        <div class="word-actions">
                            <button class="delete" onclick="deleteUserWord('${w.id}')" title="Delete">🗑️</button>
                        </div>
                    </div>
                `).join('')}
            </div>
        ` : ''}
    `;
}

function toggleAddWordForm() {
    vocabState.showAddForm = !vocabState.showAddForm;
    vocabState.showAddCategoryForm = false;
    renderVocabularyMode(document.getElementById('contentBody'));
}

function toggleAddCategoryForm() {
    vocabState.showAddCategoryForm = !vocabState.showAddCategoryForm;
    vocabState.showAddForm = false;
    renderVocabularyMode(document.getElementById('contentBody'));
}

function saveNewWord() {
    const word = document.getElementById('newWord').value.trim();
    const definition = document.getElementById('newDef').value.trim();
    const turkish = document.getElementById('newTurkish').value.trim();
    const example = document.getElementById('newExample').value.trim();
    const category = document.getElementById('newCategory').value;

    if (!word || !definition || !turkish) {
        alert('Please fill in at least word, definition, and Turkish meaning.');
        return;
    }

    addUserWord({ word, definition, turkish, example, category });
    if (currentUser) apiTrackEvent('vocab_word_add', { word, category }).catch(() => {});
    vocabState.showAddForm = false;
    renderVocabularyMode(document.getElementById('contentBody'));
}

function saveNewCategory() {
    const name = document.getElementById('newCategoryName').value.trim();
    if (!name) {
        alert('Please enter a category name.');
        return;
    }
    addCategory(name);
    vocabState.showAddCategoryForm = false;
    renderVocabularyMode(document.getElementById('contentBody'));
}
