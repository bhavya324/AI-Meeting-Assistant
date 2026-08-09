/**
 * Audio capture service using navigator.mediaDevices.getUserMedia().
 * Captures microphone audio for meeting recording.
 */
class AudioCaptureService {
  constructor() {
    this.stream = null;
    this.audioContext = null;
    this.sourceNode = null;
    this.processorNode = null;
    this.muteNode = null;
    this.onChunk = null;
  }

  async startCapture(onChunk) {
    this.onChunk = onChunk;

    try {
      if (!window.isSecureContext) {
        throw new Error('Microphone access requires localhost, 127.0.0.1, or HTTPS.');
      }

      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error('Microphone capture is unavailable. Use Chrome/Edge on localhost or HTTPS.');
      }

      // Use getUserMedia for microphone access. getDisplayMedia requires video
      // and is blocked by Chrome when video:false is set.
      const supported = navigator.mediaDevices.getSupportedConstraints();
      const audioConstraints = {
        channelCount: { ideal: 1 },
        sampleRate: { ideal: 48000 },
        sampleSize: { ideal: 16 },
        ...(supported.echoCancellation && { echoCancellation: true }),
        ...(supported.noiseSuppression && { noiseSuppression: true }),
        ...(supported.autoGainControl && { autoGainControl: true }),
        ...(supported.voiceIsolation && { voiceIsolation: { ideal: true } }),
      };

      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: audioConstraints,
        video: false,
      });

      const [audioTrack] = this.stream.getAudioTracks();
      if (audioTrack?.applyConstraints) {
        await audioTrack.applyConstraints(audioConstraints);
      }
      console.info('Microphone settings:', audioTrack?.getSettings?.());

      this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
        sampleRate: 16000,
      });

      this.sourceNode = this.audioContext.createMediaStreamSource(this.stream);
      this.processorNode = this.audioContext.createScriptProcessor(4096, 1, 1);
      this.muteNode = this.audioContext.createGain();
      this.muteNode.gain.value = 0;

      this.processorNode.onaudioprocess = (e) => {
        const inputData = e.inputBuffer.getChannelData(0);
        const pcmData = new Float32Array(inputData);

        const wavBlob = this._float32ToWav(pcmData, 16000);
        if (this.onChunk) this.onChunk(wavBlob);
      };

      this.sourceNode.connect(this.processorNode);
      this.processorNode.connect(this.muteNode);
      this.muteNode.connect(this.audioContext.destination);

      this.stream.getAudioTracks()[0].onended = () => this.stopCapture();

      return true;
    } catch (err) {
      console.error('Audio capture failed:', err);
      return false;
    }
  }

  stopCapture() {
    if (this.processorNode) {
      this.processorNode.onaudioprocess = null;
      this.processorNode.disconnect();
      this.processorNode = null;
    }
    if (this.sourceNode) {
      this.sourceNode.disconnect();
      this.sourceNode = null;
    }
    if (this.muteNode) {
      this.muteNode.disconnect();
      this.muteNode = null;
    }
    if (this.stream) {
      this.stream.getTracks().forEach(track => track.stop());
      this.stream = null;
    }
    if (this.audioContext) {
      this.audioContext.close();
      this.audioContext = null;
    }
    this.onChunk = null;
  }

  isCapturing() {
    return this.stream !== null && this.stream.active;
  }

  _float32ToWav(samples, sampleRate) {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(buffer);

    const writeString = (offset, str) => {
      for (let i = 0; i < str.length; i++) view.setUint8(offset + i, str.charCodeAt(i));
    };

    writeString(0, 'RIFF');
    view.setUint32(4, 36 + samples.length * 2, true);
    writeString(8, 'WAVE');
    writeString(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeString(36, 'data');
    view.setUint32(40, samples.length * 2, true);

    for (let i = 0; i < samples.length; i++) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      view.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
    }

    return new Blob([buffer], { type: 'audio/wav' });
  }
}

export const audioCaptureService = new AudioCaptureService();
export default audioCaptureService;
