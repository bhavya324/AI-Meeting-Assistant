/**
 * Application routes configuration.
 * Defines all page routes with auth/dashboard layout nesting.
 */
import React, { Suspense, lazy } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import AuthLayout from '../layouts/AuthLayout';
import DashboardLayout from '../layouts/DashboardLayout';
import ProtectedRoute from './ProtectedRoute';
import LoadingSpinner from '../components/LoadingSpinner';

const Login = lazy(() => import('../pages/Login'));
const Register = lazy(() => import('../pages/Register'));
const Dashboard = lazy(() => import('../pages/Dashboard'));
const Meetings = lazy(() => import('../pages/Meetings'));
const MeetingDetails = lazy(() => import('../pages/MeetingDetails'));
const LiveRecording = lazy(() => import('../pages/LiveRecording'));
const TranscriptViewer = lazy(() => import('../pages/TranscriptViewer'));
const ActionItemReview = lazy(() => import('../pages/ActionItemReview'));
const TaskDashboard = lazy(() => import('../pages/TaskDashboard'));
const TaskDetails = lazy(() => import('../pages/TaskDetails'));
const KnowledgeBase = lazy(() => import('../pages/KnowledgeBase'));
const Settings = lazy(() => import('../pages/Settings'));

export default function AppRoutes() {
  return (
    <Suspense fallback={<LoadingSpinner fullScreen />}>
      <Routes>
        {/* Auth Routes */}
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
        </Route>

        {/* Protected Dashboard Routes */}
        <Route element={<ProtectedRoute><DashboardLayout /></ProtectedRoute>}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/meetings" element={<Meetings />} />
          <Route path="/meetings/:id" element={<MeetingDetails />} />
          <Route path="/meetings/:id/record" element={<LiveRecording />} />
          <Route path="/meetings/:id/transcript" element={<TranscriptViewer />} />
          <Route path="/meetings/:id/action-items" element={<ActionItemReview />} />
          <Route path="/tasks" element={<TaskDashboard />} />
          <Route path="/tasks/:id" element={<TaskDetails />} />
          <Route path="/knowledge" element={<KnowledgeBase />} />
          <Route path="/settings" element={<Settings />} />
        </Route>

        {/* Default redirect */}
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Suspense>
  );
}
