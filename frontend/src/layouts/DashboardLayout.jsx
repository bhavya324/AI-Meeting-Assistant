/**
 * Dashboard layout with sidebar navigation and header.
 * Main layout for all authenticated pages.
 */
import React from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import Header from '../components/Header';
import { useSelector } from 'react-redux';

export default function DashboardLayout() {
  const { sidebarCollapsed } = useSelector(s => s.settings);

  return (
    <div className="min-h-screen bg-dark-950 flex">
      <Sidebar />
      <div className={`flex-1 flex flex-col transition-all duration-300 ${sidebarCollapsed ? 'ml-20' : 'ml-64'}`}>
        <Header />
        <main className="flex-1 p-6 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
