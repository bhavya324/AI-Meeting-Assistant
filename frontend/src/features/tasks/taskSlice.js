/**
 * Tasks Redux slice with RTK Query endpoints.
 */
import { apiSlice } from '../../services/api';
import { createSlice } from '@reduxjs/toolkit';

export const tasksApi = apiSlice.injectEndpoints({
  endpoints: (builder) => ({
    getTasks: builder.query({
      query: ({ page = 1, pageSize = 20, status, assigneeId } = {}) => ({
        url: '/tasks',
        params: { page, page_size: pageSize, ...(status && { status }), ...(assigneeId && { assignee_id: assigneeId }) },
      }),
      providesTags: ['Tasks'],
    }),
    getTask: builder.query({
      query: (id) => `/tasks/${id}`,
      providesTags: (result, error, id) => [{ type: 'Tasks', id }],
    }),
    createTask: builder.mutation({
      query: (data) => ({ url: '/tasks', method: 'POST', body: data }),
      invalidatesTags: ['Tasks'],
    }),
    updateTask: builder.mutation({
      query: ({ id, ...data }) => ({ url: `/tasks/${id}`, method: 'PUT', body: data }),
      invalidatesTags: (result, error, { id }) => [{ type: 'Tasks', id }, 'Tasks'],
    }),
    deleteTask: builder.mutation({
      query: (id) => ({ url: `/tasks/${id}`, method: 'DELETE' }),
      invalidatesTags: ['Tasks'],
    }),
    toggleSubtask: builder.mutation({
      query: ({ taskId, subtaskId }) => ({ url: `/tasks/${taskId}/subtasks/${subtaskId}/toggle`, method: 'POST' }),
      invalidatesTags: (result, error, { taskId }) => [{ type: 'Tasks', id: taskId }],
    }),
  }),
});

export const {
  useGetTasksQuery, useGetTaskQuery, useCreateTaskMutation,
  useUpdateTaskMutation, useDeleteTaskMutation, useToggleSubtaskMutation,
} = tasksApi;

const taskSlice = createSlice({
  name: 'tasks',
  initialState: { filter: { status: null, assigneeId: null } },
  reducers: {
    setTaskFilter(state, action) { Object.assign(state.filter, action.payload); },
  },
});

export const { setTaskFilter } = taskSlice.actions;
export default taskSlice.reducer;
