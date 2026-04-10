const grammarLessonState = {
    topic: localStorage.getItem('epc_grammar_topic') || 'present_simple',
    category: localStorage.getItem('epc_grammar_category') || 'Tenses'
};

const GRAMMAR_TOPICS = [
    {
        id: 'present_simple',
        category: 'Tenses',
        title: 'Present Simple',
        subtitle: 'habits, routines, facts',
        overview: 'Use the present simple for habits, routines, schedules, and general truths.',
        form: 'Subject + base verb (+ s/es for he/she/it)',
        usage: 'Daily habits, timetables, opinions, permanent situations.',
        examples: [
            'I work every day.',
            'She studies English after dinner.',
            'The Earth moves around the Sun.'
        ],
        mistakes: [
            'He go to school every day.',
            'She study English on weekdays.',
            'They is happy.'
        ],
        notes: [
            'Use do/does in questions and negatives.',
            'Add -s or -es with he, she, and it.',
            'Time words: always, usually, often, every day.'
        ]
    },
    {
        id: 'present_continuous',
        category: 'Tenses',
        title: 'Present Continuous',
        subtitle: 'actions happening now',
        overview: 'Use the present continuous for actions happening right now or temporary situations.',
        form: 'am/is/are + verb-ing',
        usage: 'Now, temporary actions, changing situations, arranged future plans.',
        examples: [
            'I am studying now.',
            'They are watching a movie.',
            'She is working from home this week.'
        ],
        mistakes: [
            'I study now.',
            'He working at the moment.',
            'They are watch TV.'
        ],
        notes: [
            'Use am/is/are before the verb.',
            'Often used with now, right now, at the moment.',
            'Temporary actions are a common use.'
        ]
    },
    {
        id: 'past_simple',
        category: 'Tenses',
        title: 'Past Simple',
        subtitle: 'finished actions in the past',
        overview: 'Use the past simple for completed actions at a specific time in the past.',
        form: 'Subject + past verb',
        usage: 'Finished actions, past routines, stories with clear past time markers.',
        examples: [
            'I went to school yesterday.',
            'She visited her grandmother last week.',
            'We watched a film two days ago.'
        ],
        mistakes: [
            'I go to school yesterday.',
            'She visits her grandmother last week.',
            'We were watched a film.'
        ],
        notes: [
            'Use irregular forms like went, saw, ate, had.',
            'Use did / didn\'t in questions and negatives.',
            'Time words: yesterday, last night, ago, in 2020.'
        ]
    },
    {
        id: 'present_perfect',
        category: 'Tenses',
        title: 'Present Perfect',
        subtitle: 'experience and recent results',
        overview: 'Use the present perfect when the exact time is not important or the action is connected to the present.',
        form: 'have/has + past participle',
        usage: 'Life experience, unfinished time periods, recent actions, and present results.',
        examples: [
            'I have finished my homework.',
            'She has visited Paris three times.',
            'They have just arrived.'
        ],
        mistakes: [
            'I have went to London.',
            'She has visit Paris.',
            'I have finished it yesterday.'
        ],
        notes: [
            'Common words: just, already, yet, ever, never, since, for.',
            'Use has with he/she/it and have with I/you/we/they.',
            'Avoid finished time expressions like yesterday.'
        ]
    },
    {
        id: 'past_continuous',
        category: 'Tenses',
        title: 'Past Continuous',
        subtitle: 'actions in progress in the past',
        overview: 'Use the past continuous for actions that were in progress at a specific moment in the past.',
        form: 'was/were + verb-ing',
        usage: 'Background actions, interrupted actions, parallel actions in the past.',
        examples: [
            'I was reading when she called.',
            'They were playing football at 5 p.m.',
            'We were talking while the teacher entered.'
        ],
        mistakes: [
            'I read when she called.',
            'They was playing football.',
            'We were talk while the teacher entered.'
        ],
        notes: [
            'was with I/he/she/it, were with you/we/they.',
            'Often used with when and while.',
            'It describes the background action.'
        ]
    },
    {
        id: 'future_will',
        category: 'Tenses',
        title: 'Future with Will',
        subtitle: 'predictions, promises, quick decisions',
        overview: 'Use will for spontaneous decisions, promises, predictions, and offers.',
        form: 'will + base verb',
        usage: 'Decisions made now, predictions, offers, promises.',
        examples: [
            'I will help you.',
            'It will rain tomorrow.',
            'I think she will pass the exam.'
        ],
        mistakes: [
            'I will to help you.',
            'She will goes to the store.',
            'I will help tomorrow already.'
        ],
        notes: [
            'Will is common in spoken English.',
            'Use not after will for negatives.',
            'Time words: tomorrow, next week, soon.'
        ]
    },
    {
        id: 'going_to',
        category: 'Tenses',
        title: 'Be Going To',
        subtitle: 'plans and evidence-based predictions',
        overview: 'Use be going to for plans and predictions based on present evidence.',
        form: 'am/is/are + going to + verb',
        usage: 'Planned actions and predictions with visible evidence.',
        examples: [
            'I am going to study tonight.',
            'She is going to travel next month.',
            'Look at those clouds. It is going to rain.'
        ],
        mistakes: [
            'I going to study tonight.',
            'She is going travel next month.',
            'It going to rain.'
        ],
        notes: [
            'Great for intentions and plans.',
            'Very common in everyday English.',
            'Often used with tomorrow, next week, this weekend.'
        ]
    },
    {
        id: 'comparatives',
        category: 'Comparison',
        title: 'Comparatives',
        subtitle: 'comparing two things',
        overview: 'Use comparatives to compare two people, places, or things.',
        form: 'adjective + -er / more + adjective',
        usage: 'Comparing size, speed, quality, age, and more.',
        examples: [
            'This book is better than that one.',
            'My phone is newer than yours.',
            'This movie is more interesting than the last one.'
        ],
        mistakes: [
            'more taller',
            'She is taller of her brother.',
            'This is the more better choice.'
        ],
        notes: [
            'Short adjectives usually take -er.',
            'Longer adjectives usually take more.',
            'Always use than after a comparative.'
        ]
    },
    {
        id: 'superlatives',
        category: 'Comparison',
        title: 'Superlatives',
        subtitle: 'the highest degree',
        overview: 'Use superlatives to compare one thing with all others in a group.',
        form: 'the + adjective + -est / the most + adjective',
        usage: 'Biggest, fastest, most important, best, worst.',
        examples: [
            'She is the tallest student in the class.',
            'This is the most expensive phone.',
            'That was the best day of my life.'
        ],
        mistakes: [
            'She is tallest student in the class.',
            'This is more expensive phone.',
            'He is the most taller boy.'
        ],
        notes: [
            'Use the before superlatives.',
            'Short adjectives often take -est.',
            'Long adjectives often take the most.'
        ]
    },
    {
        id: 'modal_verbs',
        category: 'Modals',
        title: 'Modal Verbs',
        subtitle: 'ability, advice, obligation',
        overview: 'Use modal verbs to express ability, advice, permission, possibility, and obligation.',
        form: 'modal + base verb',
        usage: 'Can, could, should, must, may, might, would.',
        examples: [
            'You should study more.',
            'I can swim.',
            'You must wear a seatbelt.'
        ],
        mistakes: [
            'You should to study more.',
            'He cans swim.',
            'We musts leave now.'
        ],
        notes: [
            'Modal verbs do not take -s in the third person.',
            'Use the base verb after the modal.',
            'Can = ability, should = advice, must = obligation.'
        ]
    },
    {
        id: 'conditionals',
        category: 'Structures',
        title: 'Conditionals',
        subtitle: 'if clauses and results',
        overview: 'Use conditionals to talk about real or unreal situations and their results.',
        form: 'if + condition, result clause',
        usage: 'Possibilities, real conditions, hypothetical situations, advice.',
        examples: [
            'If it rains, we will stay home.',
            'If I had time, I would travel.',
            'If you heat water, it boils.'
        ],
        mistakes: [
            'If it will rain, we stay home.',
            'If I would have time, I travel.',
            'If you heat water, it will boils.'
        ],
        notes: [
            'Zero conditional: general truths.',
            'First conditional: real future possibility.',
            'Second conditional: hypothetical situation.'
        ]
    },
    {
        id: 'passive_voice',
        category: 'Structures',
        title: 'Passive Voice',
        subtitle: 'focus on the action/result',
        overview: 'Use passive voice when the action is more important than who did it.',
        form: 'be + past participle',
        usage: 'Reports, formal writing, unknown agent, or focus on the result.',
        examples: [
            'The letter was sent yesterday.',
            'The cake is made every morning.',
            'English is spoken in many countries.'
        ],
        mistakes: [
            'The letter were sent yesterday.',
            'The cake is make every morning.',
            'English spoken in many countries.'
        ],
        notes: [
            'Active: Someone wrote the report. Passive: The report was written.',
            'The object of the active sentence becomes the subject.',
            'Often used in academic and formal English.'
        ]
    }
];

function getGrammarCategories() {
    return [...new Set(GRAMMAR_TOPICS.map(topic => topic.category))];
}

function getTopicsByCategory(category) {
    return GRAMMAR_TOPICS.filter(topic => topic.category === category);
}

function getTopicById(id) {
    return GRAMMAR_TOPICS.find(topic => topic.id === id) || GRAMMAR_TOPICS[0];
}

function setGrammarCategory(category) {
    grammarLessonState.category = category;
    localStorage.setItem('epc_grammar_category', category);

    const firstTopic = getTopicsByCategory(category)[0];
    if (firstTopic) {
        grammarLessonState.topic = firstTopic.id;
        localStorage.setItem('epc_grammar_topic', firstTopic.id);
    }

    if (currentUser) apiTrackEvent('lesson_view', { category, topic: grammarLessonState.topic }).catch(() => {});

    renderGrammarLessonMode(document.getElementById('contentBody'));
}

function setGrammarTopic(topicId) {
    grammarLessonState.topic = topicId;
    localStorage.setItem('epc_grammar_topic', topicId);

    const topic = getTopicById(topicId);
    grammarLessonState.category = topic.category;
    localStorage.setItem('epc_grammar_category', topic.category);

    if (currentUser) apiTrackEvent('lesson_view', { category: topic.category, topic: topicId }).catch(() => {});

    renderGrammarLessonMode(document.getElementById('contentBody'));
}

function renderTopicCard(topic) {
    return `
        <button class="lesson-topic-card ${topic.id === grammarLessonState.topic ? 'active' : ''}" onclick="setGrammarTopic('${topic.id}')">
            <div class="lesson-topic-card-title">${topic.title}</div>
            <div class="lesson-topic-card-subtitle">${topic.subtitle}</div>
        </button>
    `;
}

function renderGrammarLessonMode(container) {
    const categories = getGrammarCategories();
    const activeCategory = categories.includes(grammarLessonState.category) ? grammarLessonState.category : categories[0];
    const topics = getTopicsByCategory(activeCategory);
    const selected = getTopicById(grammarLessonState.topic);
    const categoryTopics = topics.length ? topics : getTopicsByCategory(categories[0]);

    container.innerHTML = `
        <div class="lesson-page">
            <div class="lesson-page-header">
                <div>
                    <h2>Grammar Lesson</h2>
                    <p>Organized English grammar notes by topic group.</p>
                </div>
                <div class="lesson-count">${GRAMMAR_TOPICS.length} topics</div>
            </div>

            <div class="lesson-categories">
                ${categories.map(category => `
                    <button class="lesson-category ${category === activeCategory ? 'active' : ''}" onclick="setGrammarCategory('${category}')">
                        ${category}
                    </button>
                `).join('')}
            </div>

            <div class="lesson-layout">
                <aside class="lesson-sidebar">
                    <div class="lesson-sidebar-title">Topics</div>
                    <div class="lesson-topic-list">
                        ${categoryTopics.map(renderTopicCard).join('')}
                    </div>
                </aside>

                <section class="lesson-content">
                    <div class="lesson-main-card">
                        <div class="lesson-main-top">
                            <div>
                                <div class="lesson-main-title">${selected.title}</div>
                                <div class="lesson-main-subtitle">${selected.subtitle}</div>
                            </div>
                            <div class="lesson-badge">${selected.category}</div>
                        </div>

                        <div class="lesson-grid">
                            <div class="lesson-block">
                                <div class="lesson-label">Overview</div>
                                <div class="lesson-text">${selected.overview}</div>
                            </div>
                            <div class="lesson-block">
                                <div class="lesson-label">Form</div>
                                <div class="lesson-text">${selected.form}</div>
                            </div>
                            <div class="lesson-block full-width">
                                <div class="lesson-label">Usage</div>
                                <div class="lesson-text">${selected.usage}</div>
                            </div>
                            <div class="lesson-block">
                                <div class="lesson-label">Examples</div>
                                <ul class="lesson-list">
                                    ${selected.examples.map(example => `<li>${example}</li>`).join('')}
                                </ul>
                            </div>
                            <div class="lesson-block">
                                <div class="lesson-label">Common Mistakes</div>
                                <ul class="lesson-list">
                                    ${selected.mistakes.map(mistake => `<li>${mistake}</li>`).join('')}
                                </ul>
                            </div>
                            <div class="lesson-block full-width">
                                <div class="lesson-label">Notes</div>
                                <ul class="lesson-list">
                                    ${selected.notes.map(note => `<li>${note}</li>`).join('')}
                                </ul>
                            </div>
                        </div>
                    </div>
                </section>
            </div>
        </div>
    `;
}
