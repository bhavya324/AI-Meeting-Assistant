/**
 * Header component with search and user actions.
 */
import React from 'react';
import { useLocation } from 'react-router-dom';
import { Search, Bell, Plus } from 'lucide-react';

const pageTitles = {
  '/dashboard': 'Dashboard',
  '/meetings': 'Meetings',
  '/tasks': 'Tasks',
  '/knowledge': 'Knowledge Base',
  '/settings': 'Settings',
};

export default function Header() {
  const location = useLocation();
  const basePath = '/' + location.pathname.split('/')[1];
  const title = pageTitles[basePath] || 'Saar';

  return (
    <header className="h-16 bg-dark-900/40 backdrop-blur-lg border-b border-dark-700/50 flex items-center justify-between px-6 sticky top-0 z-30">
      <h1 className="text-xl font-semibold text-dark-100">{title}</h1>

      <div className="flex items-center gap-4">
        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-500" />
          <input
            type="text"
            placeholder="Search meetings, tasks..."
            className="w-64 pl-10 pr-4 py-2 bg-dark-800/60 border border-dark-700 rounded-xl text-sm text-dark-200 placeholder-dark-500 focus:border-saar-500 focus:outline-none transition-colors"
          />
        </div>

        {/* Notifications */}
        <button className="relative p-2 rounded-xl hover:bg-dark-800 text-dark-400 hover:text-dark-200 transition-colors">
          <Bell className="w-5 h-5" />
          <span className="absolute top-1 right-1 w-2 h-2 bg-accent-rose rounded-full" />
        </button>
      </div>
    </header>
  );
}
