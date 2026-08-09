/**
 * Status badge component.
 */
import React from 'react';
import clsx from 'clsx';

const statusStyles = {
  scheduled: 'badge-info', recording: 'badge-danger', processing: 'badge-warning',
  completed: 'badge-success', failed: 'badge-danger',
  open: 'badge-info', in_progress: 'badge-warning', review: 'badge-warning',
  cancelled: 'badge-neutral',
  extracted: 'badge-info', approved: 'badge-success', rejected: 'badge-danger',
  task_created: 'badge-success', reviewed: 'badge-warning',
  low: 'badge-neutral', medium: 'badge-info', high: 'badge-warning', critical: 'badge-danger',
  uploaded: 'badge-info', indexed: 'badge-success',
};

export default function StatusBadge({ status, className = '' }) {
  const style = statusStyles[status] || 'badge-neutral';
  return (
    <span className={clsx('badge', style, className)}>
      {status?.replace(/_/g, ' ')}
    </span>
  );
}
