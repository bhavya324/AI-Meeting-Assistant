/**
 * Task details page with subtasks and status management.
 */
import React from 'react';
import { useParams } from 'react-router-dom';
import { useGetTaskQuery, useUpdateTaskMutation, useToggleSubtaskMutation } from '../features/tasks/taskSlice';
import { CheckSquare, Square } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import LoadingSpinner from '../components/LoadingSpinner';

export default function TaskDetails() {
  const { id } = useParams();
  const { data: task, isLoading } = useGetTaskQuery(id);
  const [updateTask] = useUpdateTaskMutation();
  const [toggleSubtask] = useToggleSubtaskMutation();

  if (isLoading) return <LoadingSpinner />;
  if (!task) return <p className="text-dark-400 text-center py-16">Task not found</p>;

  const statuses = ['open', 'in_progress', 'review', 'completed'];

  return (
    <div className="space-y-6 animate-fade-in max-w-3xl">
      <div className="glass-card p-6">
        <h2 className="text-xl font-bold text-dark-100 mb-2">{task.title}</h2>
        {task.description && <p className="text-sm text-dark-300 mb-4">{task.description}</p>}
        <div className="flex gap-2 mb-4"><StatusBadge status={task.priority} /><StatusBadge status={task.status} /></div>

        <div className="flex gap-2">
          {statuses.map(s => (
            <button key={s} onClick={() => updateTask({ id: task.id, status: s })}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${task.status === s ? 'bg-saar-600 text-white' : 'bg-dark-800 text-dark-400 hover:text-dark-200'}`}>
              {s.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      {task.subtasks?.length > 0 && (
        <div className="glass-card p-6">
          <h3 className="text-lg font-semibold text-dark-100 mb-3">Subtasks</h3>
          <div className="space-y-2">
            {task.subtasks.map(sub => (
              <button key={sub.id} onClick={() => toggleSubtask({ taskId: task.id, subtaskId: sub.id })}
                className="flex items-center gap-3 w-full p-2 rounded-lg hover:bg-dark-800/60 transition-colors text-left">
                {sub.is_completed ? <CheckSquare className="w-5 h-5 text-accent-emerald" /> : <Square className="w-5 h-5 text-dark-500" />}
                <span className={`text-sm ${sub.is_completed ? 'text-dark-500 line-through' : 'text-dark-200'}`}>{sub.title}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
