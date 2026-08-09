/**
 * Empty state component for lists with no data.
 */
import React from 'react';
import { Inbox } from 'lucide-react';

export default function EmptyState({ icon: Icon = Inbox, title = 'No data', description = '', action }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 px-4">
      <div className="w-16 h-16 rounded-2xl bg-dark-800 flex items-center justify-center mb-4">
        <Icon className="w-8 h-8 text-dark-500" />
      </div>
      <h3 className="text-lg font-medium text-dark-300 mb-1">{title}</h3>
      {description && <p className="text-sm text-dark-500 text-center max-w-sm mb-4">{description}</p>}
      {action}
    </div>
  );
}
