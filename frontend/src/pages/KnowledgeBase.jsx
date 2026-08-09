/**
 * Knowledge base page with document upload and RAG query.
 */
import React, { useRef, useState } from 'react';
import { useGetKnowledgeDocsQuery, useUploadDocumentMutation, useDeleteDocumentMutation, useQueryKnowledgeMutation } from '../features/knowledge/knowledgeBaseSlice';
import { BookOpen, Upload, Trash2, Search, FileText } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import LoadingSpinner from '../components/LoadingSpinner';
import EmptyState from '../components/EmptyState';
import toast from 'react-hot-toast';

export default function KnowledgeBase() {
  const { data, isLoading } = useGetKnowledgeDocsQuery({});
  const [upload, { isLoading: uploading }] = useUploadDocumentMutation();
  const [deleteMut] = useDeleteDocumentMutation();
  const [queryKb, { data: queryResults, isLoading: querying }] = useQueryKnowledgeMutation();
  const fileRef = useRef();
  const [title, setTitle] = useState('');
  const [query, setQuery] = useState('');

  const handleUpload = async () => {
    const file = fileRef.current?.files[0];
    if (!file || !title) return;
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', title);
    await upload(formData);
    setTitle('');
    fileRef.current.value = '';
    toast.success('Document uploaded & indexing started');
  };

  const handleQuery = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    await queryKb({ query, collection: 'knowledge_base', top_k: 5 });
  };

  if (isLoading) return <LoadingSpinner />;
  const docs = data?.items || [];

  return (
    <div className="space-y-6 animate-fade-in">
      <h2 className="text-2xl font-bold text-dark-100">Knowledge Base</h2>

      {/* Upload Section */}
      <div className="glass-card p-5">
        <h3 className="text-sm font-semibold text-dark-200 mb-3">Upload Document</h3>
        <div className="flex gap-3">
          <input type="text" placeholder="Document title" value={title} onChange={e => setTitle(e.target.value)} className="input-field flex-1" />
          <input type="file" ref={fileRef} accept=".pdf,.docx,.pptx,.txt,.md,.csv" className="hidden" />
          <button onClick={() => fileRef.current?.click()} className="btn-secondary"><Upload className="w-4 h-4" /></button>
          <button onClick={handleUpload} disabled={uploading} className="btn-primary">{uploading ? 'Uploading...' : 'Upload'}</button>
        </div>
      </div>

      {/* Search Section */}
      <form onSubmit={handleQuery} className="glass-card p-5">
        <h3 className="text-sm font-semibold text-dark-200 mb-3">Ask Knowledge Base</h3>
        <div className="flex gap-3">
          <input type="text" placeholder="Ask a question..." value={query} onChange={e => setQuery(e.target.value)} className="input-field flex-1" />
          <button type="submit" disabled={querying} className="btn-primary">{querying ? 'Searching...' : 'Search'}</button>
        </div>
        {queryResults?.results?.length > 0 && (
          <div className="mt-4 space-y-2">
            {queryResults.results.map((r, i) => (
              <div key={i} className="p-3 bg-dark-800/60 rounded-xl">
                <p className="text-sm text-dark-200">{r.content}</p>
                <p className="text-xs text-dark-500 mt-1">Source: {r.source} · Score: {r.relevance_score.toFixed(3)}</p>
              </div>
            ))}
          </div>
        )}
      </form>

      {/* Documents List */}
      {docs.length === 0 ? (
        <EmptyState icon={BookOpen} title="No documents" description="Upload documents to build your knowledge base" />
      ) : (
        <div className="space-y-2">
          {docs.map(doc => (
            <div key={doc.id} className="glass-card p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <FileText className="w-5 h-5 text-saar-400" />
                <div>
                  <p className="text-sm font-medium text-dark-200">{doc.title}</p>
                  <p className="text-xs text-dark-500">{doc.filename} · {doc.chunk_count || 0} chunks</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <StatusBadge status={doc.status} />
                <button onClick={() => deleteMut(doc.id)} className="p-1.5 rounded-lg hover:bg-accent-rose/10 text-dark-500 hover:text-accent-rose transition-colors">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
