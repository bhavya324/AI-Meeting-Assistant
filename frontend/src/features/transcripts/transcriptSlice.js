/**
 * Transcript Redux slice for real-time transcript state.
 */
import { createSlice } from '@reduxjs/toolkit';
import { apiSlice } from '../../services/api';

export const transcriptsApi = apiSlice.injectEndpoints({
  endpoints: (builder) => ({
    getTranscript: builder.query({
      query: (meetingId) => `/meetings/${meetingId}/transcripts`,
    }),
    searchTranscript: builder.query({
      query: ({ meetingId, query }) => `/meetings/${meetingId}/transcripts/search?q=${encodeURIComponent(query)}`,
    }),
  }),
});

export const { useGetTranscriptQuery, useLazySearchTranscriptQuery } = transcriptsApi;

function normalizeLiveText(text = '') {
  return text.trim().toLowerCase().replace(/\s+/g, ' ');
}

function isDuplicateLiveUtterance(existing, incoming) {
  const incomingText = normalizeLiveText(incoming?.text);
  if (!incomingText) return true;

  const incomingSpeaker = incoming?.speaker;
  return existing.slice(-12).some((previous) => {
    if (previous?.speaker !== incomingSpeaker) return false;
    const previousText = normalizeLiveText(previous?.text);
    if (!previousText) return false;
    if (previousText === incomingText) return true;

    const shorter = previousText.length <= incomingText.length ? previousText : incomingText;
    const longer = previousText.length > incomingText.length ? previousText : incomingText;
    return shorter.length >= 20 && longer.includes(shorter);
  });
}

const transcriptSlice = createSlice({
  name: 'transcripts',
  initialState: { liveUtterances: [], searchQuery: '' },
  reducers: {
    addLiveUtterance(state, action) {
      if (!isDuplicateLiveUtterance(state.liveUtterances, action.payload)) {
        state.liveUtterances.push(action.payload);
      }
    },
    clearLiveUtterances(state) { state.liveUtterances = []; },
    setSearchQuery(state, action) { state.searchQuery = action.payload; },
  },
});

export const { addLiveUtterance, clearLiveUtterances, setSearchQuery } = transcriptSlice.actions;
export default transcriptSlice.reducer;
