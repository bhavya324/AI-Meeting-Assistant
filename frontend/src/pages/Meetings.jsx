/**
 * Meetings list page with create, filter, and search.
 */
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useGetMeetingsQuery, useCreateMeetingMutation } from '../features/meetings/meetingSlice';
import { Video, Plus, Clock, Users, Mic } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import LoadingSpinner from '../components/LoadingSpinner';
import EmptyState from '../components/EmptyState';
import Modal from '../components/Modal';
import { format } from 'date-fns';

export default function Meetings() {
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [newMeeting, setNewMeeting] = useState({ title: '', platform: 'google_meet', description: '' });
  const { data, isLoading } = useGetMeetingsQuery({ page, status: statusFilter });
  const [createMeeting, { isLoading: creating }] = useCreateMeetingMutation();

  const handleCreate = async (e) => {
    e.preventDefault();
    await createMeeting(newMeeting);
    setShowCreate(false);
    setNewMeeting({ title: '', platform: 'google_meet', description: '' });
  };

  if (isLoading) return <LoadingSpinner />;

  const meetings = data?.items || [];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-dark-100">Meetings</h2>
          <p className="text-dark-400 text-sm mt-1">{data?.total || 0} total meetings</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" /> New Meeting
        </button>
      </div>

      {/* Filters */}
      <div className="flex gap-2">
        {[null, 'scheduled', 'recording', 'completed', 'processing'].map(s => (
          <button key={s || 'all'} onClick={() => { setStatusFilter(s); setPage(1); }}
            className={`px-4 py-2 rounded-xl text-sm font-medium transition-colors ${statusFilter === s ? 'bg-saar-600/20 text-saar-400 border border-saar-600/30' : 'bg-dark-800 text-dark-400 border border-dark-700 hover:text-dark-200'}`}>
            {s ? s.charAt(0).toUpperCase() + s.slice(1) : 'All'}
          </button>
        ))}
      </div>

      {/* Meeting List */}
      {meetings.length === 0 ? (
        <EmptyState icon={Video} title="No meetings found" description="Create your first meeting to get started"
          action={<button onClick={() => setShowCreate(true)} className="btn-primary">Create Meeting</button>} />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {meetings.map(meeting => (
            <Link key={meeting.id} to={`/meetings/${meeting.id}`} className="glass-card-hover p-5 block">
              <div className="flex items-start justify-between mb-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-saar-600/20 to-saar-500/5 flex items-center justify-center">
                  <Video className="w-5 h-5 text-saar-400" />
                </div>
                <StatusBadge status={meeting.status} />
              </div>
              <h3 className="text-base font-semibold text-dark-100 mb-1 line-clamp-2">{meeting.title}</h3>
              <p className="text-xs text-dark-500 capitalize mb-3">{meeting.platform?.replace('_', ' ')}</p>
              <div className="flex items-center gap-4 text-xs text-dark-400">
                <span className="flex items-center gap-1"><Clock className="w-3 h-3" />
                  {meeting.started_at ? format(new Date(meeting.started_at), 'MMM d, h:mm a') : 'Not started'}
                </span>
                {meeting.duration_seconds && (
                  <span className="flex items-center gap-1"><Mic className="w-3 h-3" /> {Math.round(meeting.duration_seconds / 60)}min</span>
                )}
              </div>
            </Link>
          ))}
        </div>
      )}

      {/* Pagination */}
      {data?.total_pages > 1 && (
        <div className="flex justify-center gap-2">
          {Array.from({ length: data.total_pages }, (_, i) => (
            <button key={i+1} onClick={() => setPage(i+1)}
              className={`w-10 h-10 rounded-xl text-sm font-medium ${page === i+1 ? 'bg-saar-600 text-white' : 'bg-dark-800 text-dark-400 hover:text-dark-200'}`}>
              {i + 1}
            </button>
          ))}
        </div>
      )}

      {/* Create Modal */}
      <Modal isOpen={showCreate} onClose={() => setShowCreate(false)} title="New Meeting">
        <form onSubmit={handleCreate} className="space-y-4">
          <input type="text" placeholder="Meeting title" required value={newMeeting.title}
            onChange={e => setNewMeeting({ ...newMeeting, title: e.target.value })} className="input-field" />
          <select value={newMeeting.platform} onChange={e => setNewMeeting({ ...newMeeting, platform: e.target.value })}
            className="input-field">
            <option value="google_meet">Google Meet</option>
            <option value="teams">Microsoft Teams</option>
            <option value="zoom">Zoom</option>
          </select>
          <textarea placeholder="Description (optional)" rows={3} value={newMeeting.description}
            onChange={e => setNewMeeting({ ...newMeeting, description: e.target.value })} className="input-field" />
          <div className="flex gap-3 justify-end">
            <button type="button" onClick={() => setShowCreate(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={creating} className="btn-primary">{creating ? 'Creating...' : 'Create Meeting'}</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
