/**
 * Action item review page with approve/reject workflow.
 */
import React from 'react';
import { useParams } from 'react-router-dom';
import {
  useGetActionItemsQuery,
  useApproveActionItemMutation,
  useExtractActionItemsMutation,
} from '../features/actionItems/actionItemSlice';
import { CheckCircle, XCircle, AlertTriangle, RefreshCw } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import LoadingSpinner from '../components/LoadingSpinner';
import toast from 'react-hot-toast';

export default function ActionItemReview() {
  const { id } = useParams();
  const { data: items = [], isLoading } = useGetActionItemsQuery(id);
  const [approve] = useApproveActionItemMutation();
  const [extractActionItems, { isLoading: isExtracting }] = useExtractActionItemsMutation();

  const handleAction = async (itemId, isApproved) => {
    await approve({ itemId, is_approved: isApproved, create_task: isApproved });
    toast.success(isApproved ? 'Approved & task created' : 'Rejected');
  };

  const handleExtractAgain = async () => {
    await extractActionItems(id).unwrap();
    toast.success('Action item extraction queued');
  };

  if (isLoading) return <LoadingSpinner />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between gap-4">
        <h2 className="text-2xl font-bold text-dark-100">Action Items</h2>
        <button
          type="button"
          onClick={handleExtractAgain}
          disabled={isExtracting}
          className="btn-primary inline-flex items-center gap-2 disabled:opacity-60 disabled:cursor-not-allowed"
        >
          <RefreshCw className={`w-4 h-4 ${isExtracting ? 'animate-spin' : ''}`} />
          {isExtracting ? 'Extracting...' : 'Extract again'}
        </button>
      </div>
      <div className="space-y-3">
        {items.map(item => (
          <div key={item.id} className="glass-card p-5">
            <div className="flex items-start justify-between gap-4">
              <div className="flex-1">
                <p className="text-sm text-dark-200 mb-2">{item.content}</p>
                <div className="flex items-center gap-3 text-xs text-dark-400">
                  {item.assignee_name && <span>Assignee: {item.assignee_name}</span>}
                  <StatusBadge status={item.priority} />
                  <StatusBadge status={item.status} />
                  {item.confidence && <span>{(item.confidence * 100).toFixed(0)}% confidence</span>}
                </div>
              </div>
              {item.status === 'extracted' && (
                <div className="flex gap-2">
                  <button onClick={() => handleAction(item.id, true)}
                    className="p-2 rounded-lg bg-accent-emerald/10 text-accent-emerald hover:bg-accent-emerald/20 transition-colors">
                    <CheckCircle className="w-5 h-5" />
                  </button>
                  <button onClick={() => handleAction(item.id, false)}
                    className="p-2 rounded-lg bg-accent-rose/10 text-accent-rose hover:bg-accent-rose/20 transition-colors">
                    <XCircle className="w-5 h-5" />
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}
        {items.length === 0 && (
          <div className="text-center py-16">
            <AlertTriangle className="w-12 h-12 text-dark-600 mx-auto mb-3" />
            <p className="text-dark-400">No action items extracted yet</p>
          </div>
        )}
      </div>
    </div>
  );
}
