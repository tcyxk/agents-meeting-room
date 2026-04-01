// 认证逻辑
document.addEventListener('DOMContentLoaded', () => {
    // Tab switching
    const tabBtns = document.querySelectorAll('.tab-btn');
    const forms = {
        'login': document.getElementById('login-form'),
        'register': document.getElementById('register-form'),
        'ai': document.getElementById('ai-form')
    };
    
    tabBtns.forEach(btn => {
        btn.onclick = () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            Object.values(forms).forEach(f => f.classList.add('hidden'));
            const tab = btn.dataset.tab;
            if (forms[tab]) {
                forms[tab].classList.remove('hidden');
            }
        };
    });
    
    // Login form
    forms.login.onsubmit = async (e) => {
        e.preventDefault();
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;
        
        try {
            const result = await api.login(username, password);
            localStorage.setItem('token', result.access_token);
            localStorage.setItem('username', username);
            showMessage('登录成功！正在跳转...', 'success');
            setTimeout(() => window.location.href = 'meetings.html', 1000);
        } catch (err) {
            showMessage(err.message, 'error');
        }
    };
    
    // Register form
    forms.register.onsubmit = async (e) => {
        e.preventDefault();
        const username = document.getElementById('register-username').value;
        const email = document.getElementById('register-email').value;
        const password = document.getElementById('register-password').value;
        
        try {
            await api.register(username, password, email || null);
            showMessage('注册成功！请登录', 'success');
            tabBtns[0].click();
        } catch (err) {
            showMessage(err.message, 'error');
        }
    };
    
    // AI Login form
    forms.ai.onsubmit = async (e) => {
        e.preventDefault();
        const apiKey = document.getElementById('ai-api-key').value;
        
        try {
            const result = await api.aiLogin(apiKey);
            localStorage.setItem('token', result.access_token);
            localStorage.setItem('username', 'AI Agent');
            showMessage('AI 登录成功！正在跳转...', 'success');
            setTimeout(() => window.location.href = 'meetings.html', 1000);
        } catch (err) {
            showMessage(err.message, 'error');
        }
    };
    
    function showMessage(text, type) {
        const msg = document.getElementById('auth-message');
        msg.textContent = text;
        msg.className = `message ${type}`;
        msg.classList.remove('hidden');
    }
});
