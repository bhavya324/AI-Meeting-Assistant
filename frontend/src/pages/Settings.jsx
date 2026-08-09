/**
 * Settings page with user preferences and organization config.
 */
import React from 'react';
import { useGetUserSettingsQuery, useUpdateUserSettingsMutation } from '../features/settings/settingsSlice';
import { Settings as SettingsIcon, Moon, Globe, Bell } from 'lucide-react';
import LoadingSpinner from '../components/LoadingSpinner';
import toast from 'react-hot-toast';

export default function Settings() {
  const { data: settings, isLoading } = useGetUserSettingsQuery();
  const [updateSettings] = useUpdateUserSettingsMutation();

  const handleToggle = async (key, value) => {
    await updateSettings({ [key]: value });
    toast.success('Settings updated');
  };

  if (isLoading) return <LoadingSpinner />;

  return (
    <div className="max-w-2xl space-y-6 animate-fade-in">
      <h2 className="text-2xl font-bold text-dark-100">Settings</h2>

      <div className="glass-card p-6 space-y-5">
        <h3 className="text-lg font-semibold text-dark-100 flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-saar-400" /> Preferences
        </h3>

        <div className="flex items-center justify-between py-3 border-b border-dark-800">
          <div className="flex items-center gap-3">
            <Moon className="w-5 h-5 text-dark-400" />
            <div><p className="text-sm text-dark-200">Dark Theme</p><p className="text-xs text-dark-500">Always on for Saar</p></div>
          </div>
          <div className="w-10 h-6 bg-saar-600 rounded-full relative"><div className="absolute right-0.5 top-0.5 w-5 h-5 bg-white rounded-full" /></div>
        </div>

        <div className="flex items-center justify-between py-3 border-b border-dark-800">
          <div className="flex items-center gap-3">
            <Bell className="w-5 h-5 text-dark-400" />
            <div><p className="text-sm text-dark-200">Notifications</p><p className="text-xs text-dark-500">Receive task and meeting alerts</p></div>
          </div>
          <button onClick={() => handleToggle('notifications_enabled', !settings?.notifications_enabled)}
            className={`w-10 h-6 rounded-full relative transition-colors ${settings?.notifications_enabled ? 'bg-saar-600' : 'bg-dark-600'}`}>
            <div className={`absolute top-0.5 w-5 h-5 bg-white rounded-full transition-transform ${settings?.notifications_enabled ? 'right-0.5' : 'left-0.5'}`} />
          </button>
        </div>

        <div className="flex items-center justify-between py-3">
          <div className="flex items-center gap-3">
            <Globe className="w-5 h-5 text-dark-400" />
            <div><p className="text-sm text-dark-200">Default Platform</p><p className="text-xs text-dark-500">For new meetings</p></div>
          </div>
          <select value={settings?.default_platform || 'google_meet'}
            onChange={e => handleToggle('default_platform', e.target.value)}
            className="bg-dark-800 border border-dark-600 rounded-lg px-3 py-1.5 text-sm text-dark-200">
            <option value="google_meet">Google Meet</option>
            <option value="teams">Teams</option>
            <option value="zoom">Zoom</option>
          </select>
        </div>
      </div>
    </div>
  );
}
