/**
 * Task dashboard page.
 */
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useGetTasksQuery } from '../features/tasks/taskSlice';
import { ListTodo, Plus } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import LoadingSpinner from '../components/LoadingSpinner';
import EmptyState from '../components/EmptyState';

export default function TaskDashboard() {
  const [filter, setFilter] = useState(null);
  const { data, isLoading } = useGetTasksQuery({ status: filter });

  if (isLoading) return <LoadingSpinner />;
  const tasks = data?.items || [];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-dark-100">Tasks</h2>
        <Link to="/tasks/new" className="btn-primary flex items-center gap-2"><Plus className="w-4 h-4" /> New Task</Link>
      </div>

      <div className="flex gap-2 flex-wrap">
        {[null, 'open', 'in_progress', 'review', 'completed'].map(s => (
          <button key={s || 'all'} onClick={() => setFilter(s)}
            className={`px-4 py-2 rounded-xl text-sm font-medium transition-colors ${filter === s ? 'bg-saar-600/20 text-saar-400 border border-saar-600/30' : 'bg-dark-800 text-dark-400 border border-dark-700'}`}>
            {s ? s.replace('_', ' ') : 'All'}
          </button>
        ))}
      </div>

      {tasks.length === 0 ? (
        <EmptyState icon={ListTodo} title="No tasks" description="Tasks will appear here when you approve action items" />
      ) : (
        <div className="space-y-3">
          {tasks.map(task => (
            <Link key={task.id} to={`/tasks/${task.id}`} className="glass-card-hover p-4 flex items-center justify-between block">
              <div>
                <h3 className="text-sm font-medium text-dark-200">{task.title}</h3>
                <div className="flex gap-2 mt-1"><StatusBadge status={task.priority} /><StatusBadge status={task.status} /></div>
              </div>
              {task.due_date && <span className="text-xs text-dark-400">{new Date(task.due_date).toLocaleDateString()}</span>}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
