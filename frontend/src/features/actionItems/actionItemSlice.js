/**
 * Action items Redux slice with RTK Query endpoints.
 */
import { apiSlice } from '../../services/api';
import { createSlice } from '@reduxjs/toolkit';

export const actionItemsApi = apiSlice.injectEndpoints({
  endpoints: (builder) => ({
    getActionItems: builder.query({
      query: (meetingId) => `/meetings/${meetingId}/action-items`,
      providesTags: ['ActionItems'],
    }),
    extractActionItems: builder.mutation({
      query: (meetingId) => ({
        url: `/meetings/${meetingId}/action-items/extract`,
        method: 'POST',
      }),
      invalidatesTags: ['ActionItems'],
    }),
    approveActionItem: builder.mutation({
      query: ({ itemId, ...data }) => ({
        url: `/meetings/action-items/${itemId}/approve`,
        method: 'POST', body: data,
      }),
      invalidatesTags: ['ActionItems', 'Tasks'],
    }),
    updateActionItem: builder.mutation({
      query: ({ itemId, ...data }) => ({
        url: `/meetings/action-items/${itemId}`,
        method: 'PUT', body: data,
      }),
      invalidatesTags: ['ActionItems'],
    }),
    bulkApprove: builder.mutation({
      query: (data) => ({ url: '/meetings/action-items/bulk-approve', method: 'POST', body: data }),
      invalidatesTags: ['ActionItems', 'Tasks'],
    }),
  }),
});

export const {
  useGetActionItemsQuery, useApproveActionItemMutation,
  useUpdateActionItemMutation, useBulkApproveMutation,
  useExtractActionItemsMutation,
} = actionItemsApi;

const actionItemSlice = createSlice({
  name: 'actionItems',
  initialState: { selectedItems: [] },
  reducers: {
    toggleSelectItem(state, action) {
      const idx = state.selectedItems.indexOf(action.payload);
      if (idx >= 0) state.selectedItems.splice(idx, 1);
      else state.selectedItems.push(action.payload);
    },
    clearSelection(state) { state.selectedItems = []; },
  },
});

export const { toggleSelectItem, clearSelection } = actionItemSlice.actions;
export default actionItemSlice.reducer;
