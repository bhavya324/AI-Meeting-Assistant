/**
 * Knowledge base Redux slice with RTK Query endpoints.
 */
import { apiSlice } from '../../services/api';
import { createSlice } from '@reduxjs/toolkit';

export const knowledgeApi = apiSlice.injectEndpoints({
  endpoints: (builder) => ({
    getKnowledgeDocs: builder.query({
      query: ({ page = 1, pageSize = 20 } = {}) => ({
        url: '/knowledge', params: { page, page_size: pageSize },
      }),
      providesTags: ['Knowledge'],
    }),
    uploadDocument: builder.mutation({
      query: (formData) => ({ url: '/knowledge/upload', method: 'POST', body: formData }),
      invalidatesTags: ['Knowledge'],
    }),
    deleteDocument: builder.mutation({
      query: (id) => ({ url: `/knowledge/${id}`, method: 'DELETE' }),
      invalidatesTags: ['Knowledge'],
    }),
    queryKnowledge: builder.mutation({
      query: (data) => ({ url: '/knowledge/query', method: 'POST', body: data }),
    }),
  }),
});

export const {
  useGetKnowledgeDocsQuery, useUploadDocumentMutation,
  useDeleteDocumentMutation, useQueryKnowledgeMutation,
} = knowledgeApi;

const knowledgeBaseSlice = createSlice({
  name: 'knowledge',
  initialState: { queryResults: null },
  reducers: {
    setQueryResults(state, action) { state.queryResults = action.payload; },
    clearQueryResults(state) { state.queryResults = null; },
  },
});

export const { setQueryResults, clearQueryResults } = knowledgeBaseSlice.actions;
export default knowledgeBaseSlice.reducer;
