/**
 * Socket.IO client wrapper for real-time WebSocket communication.
 * Manages meeting room connections and event handling.
 */
class SocketService {
  constructor() {
    this.ws = null;
    this.listeners = new Map();
  }

  connect(meetingId, token) {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const url = `${protocol}//${host}/ws/meeting/${meetingId}?token=${token}`;
    this.ws = new WebSocket(url);

    this.ws.onopen = () => this._emit('connected', { meetingId });
    this.ws.onclose = () => this._emit('disconnected', { meetingId });
    this.ws.onerror = (err) => this._emit('error', err);
    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        this._emit(data.type, data.data);
      } catch (e) { /* binary data */ }
    };
  }

  disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  sendAudio(audioData) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(audioData);
    }
  }

  sendEvent(type, data = {}) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type, data }));
    }
  }

  on(event, callback) {
    if (!this.listeners.has(event)) this.listeners.set(event, []);
    this.listeners.get(event).push(callback);
  }

  off(event, callback) {
    const cbs = this.listeners.get(event);
    if (cbs) this.listeners.set(event, cbs.filter(cb => cb !== callback));
  }

  _emit(event, data) {
    const cbs = this.listeners.get(event) || [];
    cbs.forEach(cb => cb(data));
  }
}

export const socketService = new SocketService();
export default socketService;
