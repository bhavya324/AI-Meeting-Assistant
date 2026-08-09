/**
 * Settings Redux slice.
 */
import { createSlice } from '@reduxjs/toolkit';
import { apiSlice } from '../../services/api';

export const settingsApi = apiSlice.injectEndpoints({
  endpoints: (builder) => ({
    getUserSettings: builder.query({ query: () => '/settings/user' }),
    updateUserSettings: builder.mutation({
      query: (data) => ({ url: '/settings/user', method: 'PUT', body: data }),
    }),
    getOrgSettings: builder.query({ query: () => '/settings/organization' }),
    updateOrgSettings: builder.mutation({
      query: (data) => ({ url: '/settings/organization', method: 'PUT', body: data }),
    }),
  }),
});

export const {
  useGetUserSettingsQuery, useUpdateUserSettingsMutation,
  useGetOrgSettingsQuery, useUpdateOrgSettingsMutation,
} = settingsApi;

const settingsSlice = createSlice({
  name: 'settings',
  initialState: { sidebarCollapsed: false },
  reducers: {
    toggleSidebar(state) { state.sidebarCollapsed = !state.sidebarCollapsed; },
  },
});

export const { toggleSidebar } = settingsSlice.actions;
export default settingsSlice.reducer;
