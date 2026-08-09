/**
 * Meetings Redux slice with RTK Query endpoints.
 */
import { apiSlice } from '../../services/api';
import { createSlice } from '@reduxjs/toolkit';

export const meetingsApi = apiSlice.injectEndpoints({
  endpoints: (builder) => ({
    getMeetings: builder.query({
      query: ({ page = 1, pageSize = 20, status } = {}) => ({
        url: '/meetings',
        params: { page, page_size: pageSize, ...(status && { status }) },
      }),
      providesTags: ['Meetings'],
    }),
    getMeeting: builder.query({
      query: (id) => `/meetings/${id}`,
      providesTags: (result, error, id) => [{ type: 'Meetings', id }],
    }),
    createMeeting: builder.mutation({
      query: (data) => ({ url: '/meetings', method: 'POST', body: data }),
      invalidatesTags: ['Meetings'],
    }),
    updateMeeting: builder.mutation({
      query: ({ id, ...data }) => ({ url: `/meetings/${id}`, method: 'PUT', body: data }),
      invalidatesTags: (result, error, { id }) => [{ type: 'Meetings', id }, 'Meetings'],
    }),
    updateMeetingStatus: builder.mutation({
      query: ({ id, status }) => ({ url: `/meetings/${id}/status`, method: 'PUT', body: { status } }),
      invalidatesTags: (result, error, { id }) => [{ type: 'Meetings', id }],
    }),
    deleteMeeting: builder.mutation({
      query: (id) => ({ url: `/meetings/${id}`, method: 'DELETE' }),
      invalidatesTags: ['Meetings'],
    }),
  }),
});

export const {
  useGetMeetingsQuery, useGetMeetingQuery, useCreateMeetingMutation,
  useUpdateMeetingMutation, useUpdateMeetingStatusMutation, useDeleteMeetingMutation,
} = meetingsApi;

const meetingSlice = createSlice({
  name: 'meetings',
  initialState: { activeMeetingId: null, recordingStatus: 'idle' },
  reducers: {
    setActiveMeeting(state, action) { state.activeMeetingId = action.payload; },
    setRecordingStatus(state, action) { state.recordingStatus = action.payload; },
  },
});

export const { setActiveMeeting, setRecordingStatus } = meetingSlice.actions;
export default meetingSlice.reducer;
