/**
 * Dashboard page with stats overview and recent activity.
 */
import React from 'react';
import { Link } from 'react-router-dom';
import { useGetMeetingsQuery } from '../features/meetings/meetingSlice';
import { useGetTasksQuery } from '../features/tasks/taskSlice';
import { Video, ListTodo, CheckCircle, Clock, Plus, ArrowRight, TrendingUp, Mic } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import LoadingSpinner from '../components/LoadingSpinner';

function StatCard({ icon: Icon, label, value, trend, color }) {
  const colorClasses = {
    blue: 'from-saar-600/20 to-saar-500/5 text-saar-400',
    green: 'from-accent-emerald/20 to-accent-emerald/5 text-accent-emerald',
    amber: 'from-accent-amber/20 to-accent-amber/5 text-accent-amber',
    purple: 'from-accent-violet/20 to-accent-violet/5 text-accent-violet',
  };

  return (
    <div className="glass-card p-5">
      <div className="flex items-start justify-between">
        <div className={`w-11 h-11 rounded-xl bg-gradient-to-br ${colorClasses[color]} flex items-center justify-center`}>
          <Icon className="w-5 h-5" />
        </div>
        {trend && <span className="text-xs text-accent-emerald flex items-center gap-1"><TrendingUp className="w-3 h-3" /> {trend}</span>}
      </div>
      <p className="text-2xl font-bold text-dark-100 mt-3">{value}</p>
      <p className="text-sm text-dark-400 mt-1">{label}</p>
    </div>
  );
}

export default function Dashboard() {
  const { data: meetingsData, isLoading: meetingsLoading } = useGetMeetingsQuery({ page: 1, pageSize: 5 });
  const { data: tasksData, isLoading: tasksLoading } = useGetTasksQuery({ page: 1, pageSize: 5 });

  if (meetingsLoading || tasksLoading) return <LoadingSpinner />;

  const meetings = meetingsData?.items || [];
  const tasks = tasksData?.items || [];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Welcome Banner */}
      <div className="glass-card p-6 bg-gradient-to-r from-saar-600/10 via-dark-900/60 to-accent-cyan/10">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-dark-100">Welcome to Saar</h2>
            <p className="text-dark-400 mt-1">Your AI-powered meeting intelligence at a glance</p>
          </div>
          <Link to="/meetings" className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> New Meeting
          </Link>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Video} label="Total Meetings" value={meetingsData?.total || 0} color="blue" trend="+12%" />
        <StatCard icon={ListTodo} label="Open Tasks" value={tasksData?.total || 0} color="amber" />
        <StatCard icon={CheckCircle} label="Completed" value={tasks.filter(t => t.status === 'completed').length} color="green" />
        <StatCard icon={Mic} label="Recording" value={meetings.filter(m => m.status === 'recording').length} color="purple" />
      </div>

      {/* Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Meetings */}
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-dark-100">Recent Meetings</h3>
            <Link to="/meetings" className="text-sm text-saar-400 hover:text-saar-300 flex items-center gap-1">
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          <div className="space-y-3">
            {meetings.map(meeting => (
              <Link key={meeting.id} to={`/meetings/${meeting.id}`}
                className="flex items-center justify-between p-3 rounded-xl hover:bg-dark-800/60 transition-colors">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-lg bg-saar-600/10 flex items-center justify-center">
                    <Video className="w-4 h-4 text-saar-400" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-dark-200">{meeting.title}</p>
                    <p className="text-xs text-dark-500">{meeting.platform}</p>
                  </div>
                </div>
                <StatusBadge status={meeting.status} />
              </Link>
            ))}
            {meetings.length === 0 && <p className="text-sm text-dark-500 text-center py-4">No meetings yet</p>}
          </div>
        </div>

        {/* Recent Tasks */}
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-dark-100">Recent Tasks</h3>
            <Link to="/tasks" className="text-sm text-saar-400 hover:text-saar-300 flex items-center gap-1">
              View all <ArrowRight className="w-3 h-3" />
            </Link>
          </div>
          <div className="space-y-3">
            {tasks.map(task => (
              <Link key={task.id} to={`/tasks/${task.id}`}
                className="flex items-center justify-between p-3 rounded-xl hover:bg-dark-800/60 transition-colors">
                <div>
                  <p className="text-sm font-medium text-dark-200">{task.title}</p>
                  <p className="text-xs text-dark-500">Priority: {task.priority}</p>
                </div>
                <StatusBadge status={task.status} />
              </Link>
            ))}
            {tasks.length === 0 && <p className="text-sm text-dark-500 text-center py-4">No tasks yet</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
