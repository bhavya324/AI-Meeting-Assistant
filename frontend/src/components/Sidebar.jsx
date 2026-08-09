/**
 * Sidebar navigation component.
 * Collapsible sidebar with navigation links, meeting status, and user info.
 */
import React from 'react';
import { NavLink } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';
import { toggleSidebar } from '../features/settings/settingsSlice';
import {
  LayoutDashboard, Video, CheckSquare, BookOpen,
  Settings, ChevronLeft, ChevronRight, Sparkles,
  LogOut, ListTodo,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

const navItems = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/meetings', label: 'Meetings', icon: Video },
  { path: '/tasks', label: 'Tasks', icon: ListTodo },
  { path: '/knowledge', label: 'Knowledge Base', icon: BookOpen },
  { path: '/settings', label: 'Settings', icon: Settings },
];

export default function Sidebar() {
  const dispatch = useDispatch();
  const { sidebarCollapsed } = useSelector(s => s.settings);
  const { user, logout } = useAuth();

  return (
    <aside className={`fixed left-0 top-0 h-screen bg-dark-900/80 backdrop-blur-xl border-r border-dark-700/50 flex flex-col transition-all duration-300 z-40 ${sidebarCollapsed ? 'w-20' : 'w-64'}`}>
      {/* Logo */}
      <div className="p-4 flex items-center gap-3 border-b border-dark-700/50">
        <div className="w-10 h-10 bg-gradient-to-br from-saar-500 to-accent-cyan rounded-xl flex items-center justify-center flex-shrink-0">
          <Sparkles className="w-5 h-5 text-white" />
        </div>
        {!sidebarCollapsed && <span className="text-xl font-bold gradient-text">Saar</span>}
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-4 px-3 space-y-1">
        {navItems.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) => isActive ? 'sidebar-item-active' : 'sidebar-item'}
          >
            <Icon className="w-5 h-5 flex-shrink-0" />
            {!sidebarCollapsed && <span>{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* User Info */}
      <div className="p-3 border-t border-dark-700/50">
        {!sidebarCollapsed && user && (
          <div className="flex items-center gap-3 px-3 py-2 mb-2">
            <div className="w-8 h-8 rounded-full bg-saar-600/20 flex items-center justify-center text-saar-400 text-sm font-medium">
              {user.full_name?.[0] || 'U'}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-dark-200 truncate">{user.full_name}</p>
              <p className="text-xs text-dark-500 truncate">{user.role}</p>
            </div>
          </div>
        )}
        <button onClick={logout} className="sidebar-item w-full text-accent-rose/70 hover:text-accent-rose">
          <LogOut className="w-5 h-5 flex-shrink-0" />
          {!sidebarCollapsed && <span>Logout</span>}
        </button>
      </div>

      {/* Collapse Toggle */}
      <button
        onClick={() => dispatch(toggleSidebar())}
        className="absolute -right-3 top-20 w-6 h-6 bg-dark-800 border border-dark-600 rounded-full flex items-center justify-center text-dark-400 hover:text-dark-200 transition-colors"
      >
        {sidebarCollapsed ? <ChevronRight className="w-3 h-3" /> : <ChevronLeft className="w-3 h-3" />}
      </button>
    </aside>
  );
}
