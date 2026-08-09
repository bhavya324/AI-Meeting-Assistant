/**
 * Transcript viewer page.
 */
import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useGetTranscriptQuery } from '../features/transcripts/transcriptSlice';
import { Search } from 'lucide-react';
import LoadingSpinner from '../components/LoadingSpinner';

export default function TranscriptViewer() {
  const { id } = useParams();
  const { data: utterances = [], isLoading } = useGetTranscriptQuery(id);
  const [search, setSearch] = useState('');
  const [viewMode, setViewMode] = useState('cleaned');

  if (isLoading) return <LoadingSpinner />;

  const rawText = (utt) => utt.raw_text || utt.text || '';
  const cleanedText = (utt) => utt.cleaned_text || utt.text || '';
  const displayText = (utt) => (viewMode === 'raw' ? rawText(utt) : cleanedText(utt));
  const searchText = (utt) => [rawText(utt), cleanedText(utt)].join(' ').toLowerCase();

  const filtered = search
    ? utterances.filter(u => searchText(u).includes(search.toLowerCase()))
    : utterances;

  const speakerColors = {};
  const colors = ['text-saar-400', 'text-accent-emerald', 'text-accent-amber', 'text-accent-violet', 'text-accent-cyan', 'text-accent-rose'];
  let colorIdx = 0;

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex flex-col gap-3 md:flex-row md:items-center">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input type="text" placeholder="Search transcript..." value={search}
            onChange={e => setSearch(e.target.value)} className="input-field pl-10" />
        </div>
        <div className="inline-flex rounded-lg border border-dark-700 bg-dark-900/70 p-1">
          {[
            ['cleaned', 'Cleaned'],
            ['raw', 'Raw'],
            ['both', 'Both'],
          ].map(([mode, label]) => (
            <button
              key={mode}
              type="button"
              onClick={() => setViewMode(mode)}
              className={`px-3 py-1.5 text-sm rounded-md transition-colors ${viewMode === mode ? 'bg-saar-600 text-white' : 'text-dark-400 hover:text-dark-100'}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="glass-card p-5 space-y-4 max-h-[75vh] overflow-y-auto">
        {filtered.map((utt) => {
          if (!speakerColors[utt.speaker_id]) {
            speakerColors[utt.speaker_id] = colors[colorIdx % colors.length];
            colorIdx++;
          }
          return (
            <div key={utt.id} className="flex gap-4 py-2 border-b border-dark-800 last:border-0">
              <div className="min-w-[120px]">
                <span className={`text-xs font-mono font-medium ${speakerColors[utt.speaker_id]}`}>
                  {utt.speaker_label || utt.speaker_id}
                </span>
                <p className="text-[10px] text-dark-600 mt-0.5">
                  {utt.start_time.toFixed(1)}s — {utt.end_time.toFixed(1)}s
                </p>
              </div>
              <div className="flex-1 space-y-2">
                {viewMode === 'both' ? (
                  <>
                    <div>
                      <p className="text-[10px] uppercase tracking-wide text-accent-emerald mb-1">Cleaned</p>
                      <p className="text-sm text-dark-200 leading-relaxed">{cleanedText(utt)}</p>
                    </div>
                    <div>
                      <p className="text-[10px] uppercase tracking-wide text-dark-500 mb-1">Raw</p>
                      <p className="text-sm text-dark-400 leading-relaxed">{rawText(utt)}</p>
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-dark-200 leading-relaxed">{displayText(utt)}</p>
                )}
              </div>
            </div>
          );
        })}
        {filtered.length === 0 && <p className="text-dark-500 text-center py-8">No transcript available</p>}
      </div>
    </div>
  );
}
