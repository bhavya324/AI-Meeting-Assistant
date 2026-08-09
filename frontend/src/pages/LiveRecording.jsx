/**
 * Live recording page with audio capture and real-time transcript.
 */
import React from 'react';
import { useParams } from 'react-router-dom';
import { useSelector } from 'react-redux';
import useMeeting from '../hooks/useMeeting';
import { Mic, MicOff, PhoneOff, Radio } from 'lucide-react';

export default function LiveRecording() {
  const { id } = useParams();
  const { isCapturing, startRecording, stopRecording } = useMeeting(id);
  const { liveUtterances } = useSelector(s => s.transcripts);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-8 text-center">
        <div className="mb-6">
          {isCapturing ? (
            <div className="inline-flex items-center gap-3 text-accent-rose">
              <span className="recording-dot" /><span className="text-lg font-semibold">Recording</span>
            </div>
          ) : (
            <p className="text-dark-400">Click to start capturing audio</p>
          )}
        </div>
        <div className="flex flex-col items-center gap-4">
          <button onClick={isCapturing ? stopRecording : startRecording}
            aria-label={isCapturing ? 'Stop recording' : 'Start recording'}
            className={`w-20 h-20 rounded-full flex items-center justify-center transition-all duration-300 ${isCapturing ? 'bg-accent-rose/20 border-2 border-accent-rose text-accent-rose animate-glow' : 'bg-saar-600/20 border-2 border-saar-500 text-saar-400'}`}>
            {isCapturing ? <MicOff className="w-8 h-8" /> : <Mic className="w-8 h-8" />}
          </button>

          {isCapturing && (
            <button type="button" onClick={stopRecording} className="btn-danger inline-flex items-center gap-2">
              <PhoneOff className="w-4 h-4" />
              End Meeting
            </button>
          )}
        </div>
      </div>

      <div className="glass-card p-5">
        <h3 className="text-lg font-semibold text-dark-100 mb-4 flex items-center gap-2">
          <Radio className="w-5 h-5 text-accent-emerald" /> Live Transcript
        </h3>
        <div className="space-y-3 max-h-[60vh] overflow-y-auto">
          {liveUtterances.map((utt, i) => (
            <div key={i} className="flex gap-3 animate-slide-up">
              <span className="text-xs font-mono text-saar-400 min-w-[90px]">{utt.speaker}</span>
              <p className="text-sm text-dark-200">{utt.text}</p>
            </div>
          ))}
          {liveUtterances.length === 0 && (
            <p className="text-dark-500 text-sm text-center py-8">
              {isCapturing ? 'Waiting for speech...' : 'Start recording to see live transcript'}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
