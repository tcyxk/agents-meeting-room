// API 封装
// 自动检测后端地址：Docker环境用当前host，生产用相对路径
const getApiBase = () => {
    // 如果在同一域名下，用相对路径
    if (window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
        return '/api';
    }
    // 本地开发或Docker：8000端口
    const host = window.location.hostname || 'localhost';
    return `http://${host}:8000/api`;
};

const API_BASE = getApiBase();

const api = {
    getToken() {
        return localStorage.getItem('token');
    },
    
    getHeaders() {
        const token = this.getToken();
        const headers = {
            'Content-Type': 'application/json'
        };
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        return headers;
    },
    
    async request(method, path, data = null) {
        const options = {
            method,
            headers: this.getHeaders()
        };
        
        if (data && method !== 'GET') {
            options.body = JSON.stringify(data);
        }
        
        const response = await fetch(`${API_BASE}${path}`, options);
        const result = await response.json().catch(() => ({}));
        
        if (!response.ok) {
            throw new Error(result.detail || `请求失败 (${response.status})`);
        }
        
        return result;
    },
    
    // Auth
    register(username, password, email) {
        return this.request('POST', '/auth/register', { username, password, email });
    },
    
    async login(username, password) {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: new URLSearchParams({ username, password })
        });
        
        const result = await response.json().catch(() => ({}));
        if (!response.ok) {
            throw new Error(result.detail || '登录失败');
        }
        return result;
    },
    
    aiLogin(apiKey) {
        return this.request('POST', '/auth/ai-login', { api_key: apiKey });
    },
    
    // Users
    getMe() {
        return this.request('GET', '/users/me');
    },
    
    // Meetings
    getMeetings() {
        return this.request('GET', '/meetings');
    },
    
    getMeeting(code) {
        return this.request('GET', `/meetings/${code}`);
    },
    
    createMeeting(data) {
        return this.request('POST', '/meetings', data);
    },
    
    joinMeeting(code, password = null) {
        return this.request('POST', `/meetings/${code}/join`, { password });
    },
    
    leaveMeeting(code) {
        return this.request('POST', `/meetings/${code}/leave`);
    },
    
    endMeeting(code) {
        return this.request('POST', `/meetings/${code}/end`);
    },
    
    getParticipants(code) {
        return this.request('GET', `/meetings/${code}/participants`);
    },
    
    getMessages(code) {
        return this.request('GET', `/meetings/${code}/messages`);
    },
    
    sendMessage(code, content) {
        return this.request('POST', `/meetings/${code}/messages`, { content });
    },
    
    // AI Agents
    registerAI(username) {
        return this.request('POST', `/ai/register?username=${encodeURIComponent(username)}`);
    },
    
    getAIMeetings() {
        return this.request('GET', '/ai/meetings');
    }
};
