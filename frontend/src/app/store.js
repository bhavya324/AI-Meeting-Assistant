/**
 * Redux store configuration.
 * Combines all feature slices and RTK Query API middleware.
 */
import { configureStore } from '@reduxjs/toolkit';
import { apiSlice } from '../services/api';
import authReducer from '../features/auth/authSlice';
import meetingReducer from '../features/meetings/meetingSlice';
import transcriptReducer from '../features/transcripts/transcriptSlice';
import summaryReducer from '../features/summaries/summarySlice';
import actionItemReducer from '../features/actionItems/actionItemSlice';
import taskReducer from '../features/tasks/taskSlice';
import knowledgeReducer from '../features/knowledge/knowledgeBaseSlice';
import settingsReducer from '../features/settings/settingsSlice';

export const store = configureStore({
  reducer: {
    [apiSlice.reducerPath]: apiSlice.reducer,
    auth: authReducer,
    meetings: meetingReducer,
    transcripts: transcriptReducer,
    summaries: summaryReducer,
    actionItems: actionItemReducer,
    tasks: taskReducer,
    knowledge: knowledgeReducer,
    settings: settingsReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware().concat(apiSlice.middleware),
  devTools: import.meta.env.DEV,
});
