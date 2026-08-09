/**
 * Summary Redux slice with RTK Query endpoints.
 */
import { apiSlice } from '../../services/api';
import { createSlice } from '@reduxjs/toolkit';

export const summariesApi = apiSlice.injectEndpoints({
  endpoints: (builder) => ({
    getSummary: builder.query({
      query: (meetingId) => `/meetings/${meetingId}/summary`,
      providesTags: ['Summaries'],
    }),
    getSummaries: builder.query({
      query: (meetingId) => `/meetings/${meetingId}/summaries`,
      providesTags: ['Summaries'],
    }),
    generateSummary: builder.mutation({
      query: ({ meetingId, ...data }) => ({
        url: `/meetings/${meetingId}/summaries/generate`,
        method: 'POST', body: data,
      }),
      invalidatesTags: ['Summaries'],
    }),
  }),
});

export const { useGetSummaryQuery, useGetSummariesQuery, useGenerateSummaryMutation } = summariesApi;

const summarySlice = createSlice({
  name: 'summaries',
  initialState: {},
  reducers: {},
});

export default summarySlice.reducer;
