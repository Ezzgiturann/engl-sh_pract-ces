let authFormMode = 'login';

function showAuthGate() {
    const gate = document.getElementById('authGate');
    const app = document.querySelector('.app');
    if (gate) gate.classList.add('visible');
    if (app) app.style.display = 'none';
}

function hideAuthGate() {
    const gate = document.getElementById('authGate');
    const app = document.querySelector('.app');
    if (gate) gate.classList.remove('visible');
    if (app) app.style.display = 'flex';
}

function toggleAuthForm(mode) {
    authFormMode = mode;
    document.getElementById('loginTab').classList.toggle('active', mode === 'login');
    document.getElementById('registerTab').classList.toggle('active', mode === 'register');
    document.getElementById('authSubmitBtn').textContent = mode === 'login' ? 'Login' : 'Create account';
    document.getElementById('authError').textContent = '';
}

async function handleAuthSubmit(event) {
    event.preventDefault();

    const email = document.getElementById('authEmail').value.trim();
    const password = document.getElementById('authPassword').value;
    const errorEl = document.getElementById('authError');
    const submitBtn = document.getElementById('authSubmitBtn');

    errorEl.textContent = '';
    submitBtn.disabled = true;

    try {
        const data = authFormMode === 'login'
            ? await apiLogin(email, password)
            : await apiRegister(email, password);

        localStorage.setItem('epc_token', data.token);
        currentUser = data.user;
        currentLevel = data.user.current_level || currentLevel;
        localStorage.setItem('epc_level', currentLevel);

        document.getElementById('levelSelect').value = currentLevel;
        document.getElementById('levelBadge').textContent = currentLevel;

        hideAuthGate();
        switchMode('grammar');
    } catch (error) {
        errorEl.textContent = error.message || 'Authentication failed';
    } finally {
        submitBtn.disabled = false;
    }
}

async function handleLogout() {
    try {
        await apiLogout();
    } catch (error) {
        console.warn(error);
    }

    localStorage.removeItem('epc_token');
    currentUser = null;
    currentMode = 'grammar';
    showAuthGate();
}
