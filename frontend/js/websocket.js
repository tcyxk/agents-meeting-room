// WebSocket 封装
class MeetingWebSocket {
    constructor(code, username, onMessage) {
        this.code = code;
        this.username = username;
        this.onMessage = onMessage;
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.shouldReconnect = true;
    }
    
    connect() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.hostname || 'localhost';
        const port = '8000';
        
        const token = localStorage.getItem('token');
        let wsUrl = `${protocol}//${host}:${port}/ws/meeting/${this.code}`;
        if (token) {
            wsUrl += `?token=${encodeURIComponent(token)}`;
        }
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.reconnectAttempts = 0;
            // Send join message with local user info
            this.send({
                type: 'join',
                username: this.username
            });
        };
        
        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.onMessage(data);
            } catch (e) {
                console.error('Failed to parse message:', e);
            }
        };
        
        this.ws.onclose = (event) => {
            console.log('WebSocket disconnected', event.code, event.reason);
            if (this.shouldReconnect && this.reconnectAttempts < this.maxReconnectAttempts) {
                this.attemptReconnect();
            }
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    }
    
    attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Reconnecting... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
            setTimeout(() => {
                if (this.shouldReconnect) this.connect();
            }, 3000);
        }
    }
    
    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        }
    }
    
    sendMessage(content) {
        this.send({
            type: 'message',
            content: content
        });
    }
    
    close() {
        this.shouldReconnect = false;
        if (this.ws) {
            try {
                this.send({ type: 'leave' });
                this.ws.close();
            } catch (e) {}
        }
    }
}
