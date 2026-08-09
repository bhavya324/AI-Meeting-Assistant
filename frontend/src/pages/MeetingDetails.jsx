/**
 * Meeting details page with transcript, inline summary, and action items.
 */
import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { useGetMeetingQuery } from '../features/meetings/meetingSlice';
import { useGetSummaryQuery, useGenerateSummaryMutation } from '../features/summaries/summarySlice';
import { Mic, FileText, ListChecks, ArrowLeft, RefreshCw } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import LoadingSpinner from '../components/LoadingSpinner';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

export default function MeetingDetails() {
  const { id } = useParams();
  const { data: meeting, isLoading } = useGetMeetingQuery(id);
  const {
    data: summary,
    isLoading: isSummaryLoading,
    isFetching: isSummaryFetching,
  } = useGetSummaryQuery(id, {
    skip: isLoading || meeting?.status !== 'completed',
    pollingInterval: meeting?.status === 'completed' ? 3000 : 0,
    refetchOnFocus: true,
  });
  const [generateSummary, { isLoading: isGeneratingSummary }] = useGenerateSummaryMutation();

  if (isLoading) return <LoadingSpinner />;
  if (!meeting) return <div className="text-dark-400 text-center py-16">Meeting not found</div>;

  const handleRegenerateSummary = async () => {
    try {
      await generateSummary({ meetingId: id, summary_type: 'executive', force_regenerate: true }).unwrap();
      toast.success('Summary regeneration queued');
    } catch (error) {
      toast.error(error?.data?.detail || 'Could not regenerate the summary');
    }
  };

  const actions = [
    { to: `/meetings/${id}/record`, icon: Mic, label: 'Record', color: 'from-accent-rose/20 to-accent-rose/5 text-accent-rose', show: meeting.status === 'scheduled' },
    { to: `/meetings/${id}/transcript`, icon: FileText, label: 'Transcript', color: 'from-saar-600/20 to-saar-500/5 text-saar-400', show: meeting.status === 'completed' },
    { to: `/meetings/${id}/action-items`, icon: ListChecks, label: 'Action Items', color: 'from-accent-amber/20 to-accent-amber/5 text-accent-amber', show: meeting.status === 'completed' },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <Link to="/meetings" className="inline-flex items-center gap-2 text-dark-400 hover:text-dark-200 transition-colors text-sm">
        <ArrowLeft className="w-4 h-4" /> Back to Meetings
      </Link>

      <div className="glass-card p-6">
        <div className="flex items-start justify-between">
          <div className="min-w-0 flex-1 pr-6">
            <h2 className="text-2xl font-bold text-dark-100">{meeting.title}</h2>
            <p className="text-dark-400 mt-1 capitalize">{meeting.platform?.replace('_', ' ')}</p>
            {meeting.status === 'completed' && (
              <div className="mt-4 max-w-4xl">
                {isSummaryLoading ? (
                  <p className="text-sm text-dark-500">Loading summary...</p>
                ) : summary?.content ? (
                  <div>
                    <p className="text-sm text-dark-200 leading-relaxed whitespace-pre-wrap">{summary.content}</p>
                    {isSummaryFetching && (
                      <p className="mt-2 text-xs text-dark-500">Checking for an updated summary...</p>
                    )}
                  </div>
                ) : (
                  <p className="text-sm text-dark-500">No summary generated yet.</p>
                )}
              </div>
            )}
            {meeting.description && <p className="text-dark-300 mt-3 text-sm">{meeting.description}</p>}
          </div>
          <div className="flex flex-col items-end gap-3">
            <StatusBadge status={meeting.status} />
            {meeting.status === 'completed' && (
              <button
                type="button"
                onClick={handleRegenerateSummary}
                disabled={isGeneratingSummary}
                className="btn-secondary inline-flex items-center gap-2 disabled:opacity-60 disabled:cursor-not-allowed"
              >
                <RefreshCw className={`w-4 h-4 ${isGeneratingSummary ? 'animate-spin' : ''}`} />
                {isGeneratingSummary ? 'Regenerating...' : 'Regenerate'}
              </button>
            )}
          </div>
        </div>

        <div className="flex gap-6 mt-4 text-sm text-dark-400">
          {meeting.started_at && <span>Started: {format(new Date(meeting.started_at), 'MMM d, yyyy h:mm a')}</span>}
          {meeting.duration_seconds && <span>Duration: {Math.round(meeting.duration_seconds / 60)} min</span>}
          {meeting.participant_count && <span>Participants: {meeting.participant_count}</span>}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {actions.filter(a => a.show !== false).map(({ to, icon: Icon, label, color }) => (
          <Link key={label} to={to} className="glass-card-hover p-5 flex flex-col items-center gap-3 text-center">
            <div className={`w-14 h-14 rounded-2xl bg-gradient-to-br ${color} flex items-center justify-center`}>
              <Icon className="w-7 h-7" />
            </div>
            <span className="text-sm font-medium text-dark-200">{label}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}
