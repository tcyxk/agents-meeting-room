// 会议逻辑
let currentMeeting = null;
let ws = null;
let username = localStorage.getItem('username') || 'Guest';
let userId = 0;

document.addEventListener('DOMContentLoaded', async () => {
    const urlParams = new URLSearchParams(window.location.search);
    const code = urlParams.get('code');
    
    if (code) {
        document.getElementById('join-code').value = code.toUpperCase();
    }
    
    // If already logged in, pre-fill username
    const token = localStorage.getItem('token');
    if (token) {
        const storedUsername = localStorage.getItem('username');
        if (storedUsername) {
            document.getElementById('join-username').value = storedUsername;
        }
    }
    
    // Join form
    document.getElementById('join-form').onsubmit = async (e) => {
        e.preventDefault();
        const code = document.getElementById('join-code').value.toUpperCase().trim();
        const password = document.getElementById('join-password').value;
        username = document.getElementById('join-username').value.trim() || 'Guest';
        
        localStorage.setItem('username', username);
        
        try {
            // Try to fetch meeting info
            let meetingInfo = null;
            try {
                meetingInfo = await api.getMeeting(code);
                document.getElementById('meeting-name').textContent = meetingInfo.name;
                document.getElementById('meeting-code').textContent = meetingInfo.code;
            } catch (e) {
                document.getElementById('meeting-name').textContent = `会议 ${code}`;
                document.getElementById('meeting-code').textContent = code;
            }
            
            // If logged in, try to join via API
            if (token) {
                try {
                    const participant = await api.joinMeeting(code, password || null);
                    userId = participant.user_id;
                } catch (e) {
                    // If join fails (maybe already joined), continue anyway
                    console.log('Join API note:', e.message);
                }
            }
            
            currentMeeting = { code, name: meetingInfo?.name || `会议 ${code}` };
            
            // Check if current user is host
            if (token && meetingInfo) {
                try {
                    const me = await api.getMe();
                    if (me.id === meetingInfo.host_id) {
                        document.getElementById('end-btn').classList.remove('hidden');
                    }
                } catch (e) {}
            }
            
            hideJoinDialog();
            showMeetingRoom();
            
            // Load previous messages
            if (token) {
                try {
                    const messages = await api.getMessages(code);
                    messages.forEach(m => {
                        addChatMessage(m.username, m.content, formatTime(m.created_at), m.user_id === userId);
                    });
                } catch (e) {}
            }
            
            // Load participants
            if (token) {
                try {
                    const participants = await api.getParticipants(code);
                    updateParticipants(participants);
                } catch (e) {}
            }
            
            initWebSocket(code);
        } catch (err) {
            alert('加入失败: ' + err.message);
        }
    };
    
    // Message form
    document.getElementById('message-form').onsubmit = (e) => {
        e.preventDefault();
        const input = document.getElementById('message-input');
        const content = input.value.trim();
        
        if (content && ws) {
            ws.sendMessage(content);
            input.value = '';
        }
    };
});

function showJoinDialog() {
    document.getElementById('join-dialog').classList.remove('hidden');
    document.getElementById('meeting-room').classList.add('hidden');
}

function hideJoinDialog() {
    document.getElementById('join-dialog').classList.add('hidden');
}

function showMeetingRoom() {
    document.getElementById('meeting-room').classList.remove('hidden');
}

function initWebSocket(code) {
    ws = new MeetingWebSocket(code, username, handleWSMessage);
    ws.connect();
}

function handleWSMessage(data) {
    switch (data.type) {
        case 'join':
            addSystemMessage(`${data.username} 加入了会议`);
            break;
            
        case 'leave':
            addSystemMessage(`${data.username} 离开了会议`);
            break;
            
        case 'message':
            addChatMessage(data.username, data.content, data.created_at, data.user_id === userId);
            break;
            
        case 'participants_update':
            updateParticipants(data.participants || []);
            break;
            
        case 'meeting_end':
            addSystemMessage('会议已结束');
            document.getElementById('message-input').disabled = true;
            setTimeout(() => {
                alert('会议已结束');
                window.location.href = 'meetings.html';
            }, 2000);
            break;
    }
}

function addChatMessage(sender, content, timeStr, isOwn = false) {
    const container = document.getElementById('messages');
    const div = document.createElement('div');
    div.className = 'message-item' + (isOwn ? ' own' : '');
    div.innerHTML = `
        <div class="message-sender">${escapeHtml(sender)}</div>
        <div class="message-content">${escapeHtml(content)}</div>
        <div class="message-time">${timeStr || formatTime(new Date())}</div>
    `;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function addSystemMessage(content) {
    const container = document.getElementById('messages');
    const div = document.createElement('div');
    div.className = 'message-item system';
    div.textContent = content;
    container.appendChild(div);
    container.scrollTop = container.scrollHeight;
}

function updateParticipants(participants) {
    const container = document.getElementById('participants-list');
    document.getElementById('participant-count').textContent = participants.length;
    
    container.innerHTML = participants.map(p => `
        <div class="participant-item">
            <div class="participant-avatar ${p.is_ai ? 'ai' : ''}">${(p.username || 'G').charAt(0).toUpperCase()}</div>
            <span class="participant-name">${escapeHtml(p.username || 'Guest')}</span>
            ${p.is_ai ? '<span class="participant-tag">AI</span>' : ''}
        </div>
    `).join('');
}

function formatTime(dateStr) {
    if (!dateStr) return '';
    const d = new Date(dateStr);
    return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function copyLink() {
    if (!currentMeeting) return;
    const url = `${window.location.origin}/room.html?code=${currentMeeting.code}`;
    navigator.clipboard.writeText(url).then(() => {
        alert('链接已复制到剪贴板');
    });
}

function leaveMeeting() {
    if (ws) {
        ws.close();
    }
    const code = currentMeeting?.code;
    const token = localStorage.getItem('token');
    if (token && code) {
        api.leaveMeeting(code).catch(() => {});
    }
    window.location.href = 'meetings.html';
}

function endMeeting() {
    if (!confirm('确定要结束会议吗？所有参会者将被移出会议。')) return;
    const code = currentMeeting?.code;
    const token = localStorage.getItem('token');
    if (token && code) {
        api.endMeeting(code).then(() => {
            window.location.href = 'meetings.html';
        }).catch(err => {
            alert('结束会议失败: ' + err.message);
        });
    } else {
        window.location.href = 'meetings.html';
    }
}
