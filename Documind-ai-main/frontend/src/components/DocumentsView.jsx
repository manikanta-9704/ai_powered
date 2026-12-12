import React, { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  GitCompareArrows,
  MessageSquare,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import UploadZone from "./UploadZone";

function formatFileSize(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function DocumentsView({
  documents,
  onUpload,
  isUploading,
  uploadProgress,
  ragConfig,
  maxFileSizeMb,
  onDeleteDoc,
  onSummarizeDoc,
  onReindexDoc,
  onChatWithDoc,
  onOpenCompare,
  onSearchDocuments,
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResult, setSearchResult] = useState(null);
  const [isSearching, setIsSearching] = useState(false);
  const [reindexingId, setReindexingId] = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    const q = searchQuery.trim();
    if (!q) {
      setSearchResult(null);
      return;
    }
    setIsSearching(true);
    try {
      const res = await onSearchDocuments(q);
      setSearchResult(res);
    } finally {
      setIsSearching(false);
    }
  };

  const handleClearSearch = () => {
    setSearchQuery("");
    setSearchResult(null);
  };

  const handleReindex = async (docId) => {
    setReindexingId(docId);
    try {
      await onReindexDoc(docId, {
        chunk_size: ragConfig.chunkSize,
        chunk_overlap: ragConfig.chunkOverlap,
        extraction_engine: ragConfig.extractionEngine,
      });
    } finally {
      setReindexingId(null);
    }
  };

  const completedCount = documents.filter((d) => d.status === "completed").length;

  return (
    <div className="flex-1 overflow-y-auto bg-slate-50/70 p-4 sm:p-6">
      <div className="mx-auto max-w-5xl space-y-6">
        <UploadZone
          onUpload={onUpload}
          isUploading={isUploading}
          uploadProgress={uploadProgress}
          maxFileSizeMb={maxFileSizeMb}
          chunkSize={ragConfig.chunkSize}
          chunkOverlap={ragConfig.chunkOverlap}
        />

        {/* Semantic & Keyword Document Search */}
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Search Across Indexed Documents
              </h2>
              <p className="text-xs text-slate-500">
                Runs local FAISS semantic search + keyword matching across all PDF pages
              </p>
            </div>
            {completedCount >= 2 && (
              <button
                type="button"
                onClick={onOpenCompare}
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 border border-indigo-200 transition self-start"
              >
                <GitCompareArrows className="h-4 w-4" />
                Compare Multiple Documents
              </button>
            )}
          </div>

          <form onSubmit={handleSearch} className="flex gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search filenames, topics, clauses, or metrics inside PDFs..."
                className="w-full rounded-xl border border-slate-200 bg-slate-50 pl-9 pr-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:bg-white focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={isSearching || !searchQuery.trim()}
              className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50 transition"
            >
              {isSearching ? "Searching..." : "Search"}
            </button>
            {searchResult && (
              <button
                type="button"
                onClick={handleClearSearch}
                className="rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
              >
                Reset
              </button>
            )}
          </form>

          {searchResult && (
            <div className="space-y-3 pt-2 border-t border-slate-100">
              <p className="text-xs font-semibold text-slate-700">
                Found {searchResult.chunk_hits.length} matching passage(s) for "{searchResult.query}"
              </p>
              {searchResult.chunk_hits.length === 0 ? (
                <p className="text-xs text-slate-500">No matching passages found.</p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {searchResult.chunk_hits.map((hit, idx) => (
                    <div
                      key={`${hit.document_id}-${hit.chunk_index}-${idx}`}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-slate-900 truncate">
                          {hit.document_name}
                        </span>
                        <span className="shrink-0 rounded-md bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-700 border border-indigo-100">
                          p.{hit.page_number} • {hit.match_type} ({Math.round(hit.score * 100)}%)
                        </span>
                      </div>
                      <p className="text-[11px] leading-relaxed text-slate-600">{hit.snippet}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Document Library Grid */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">
              Uploaded Document Library ({documents.length})
            </h2>
            <span className="text-xs text-slate-500">
              Active re-index preset: {ragConfig.chunkSize} chars / {ragConfig.chunkOverlap} overlap
            </span>
          </div>

          {documents.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              No PDF documents uploaded yet. Drag and drop PDFs above to index them.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {documents.map((doc) => {
                const isReady = doc.status === "completed";
                return (
                  <div
                    key={doc.id}
                    className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm flex flex-col justify-between gap-3"
                  >
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-start gap-2.5 min-w-0">
                          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                            <FileText className="h-4 w-4" />
                          </div>
                          <div className="min-w-0">
                            <h3
                              className="truncate text-sm font-semibold text-slate-900"
                              title={doc.original_filename}
                            >
                              {doc.original_filename}
                            </h3>
                            <p className="text-[11px] text-slate-500">
                              {formatFileSize(doc.file_size_bytes)} • {doc.extraction_engine}
                            </p>
                          </div>
                        </div>

                        {isReady ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 border border-emerald-200 shrink-0">
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            Completed
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2.5 py-0.5 text-[11px] font-semibold text-red-700 border border-red-200 shrink-0">
                            <AlertCircle className="h-3.5 w-3.5" />
                            {doc.status}
                          </span>
                        )}
                      </div>

                      {isReady ? (
                        <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-2.5 text-center border border-slate-100">
                          <div>
                            <p className="text-xs font-bold text-slate-900">{doc.page_count}</p>
                            <p className="text-[10px] text-slate-500">Pages</p>
                          </div>
                          <div>
                            <p className="text-xs font-bold text-slate-900">{doc.chunk_count}</p>
                            <p className="text-[10px] text-slate-500">Chunks</p>
                          </div>
                          <div>
                            <p className="text-xs font-bold text-slate-900">
                              {doc.chunk_size}/{doc.chunk_overlap}
                            </p>
                            <p className="text-[10px] text-slate-500">Chunking</p>
                          </div>
                        </div>
                      ) : (
                        doc.error_message && (
                          <p className="rounded-xl bg-red-50 p-2.5 text-xs text-red-700 border border-red-100">
                            {doc.error_message}
                          </p>
                        )
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100">
                      {isReady && (
                        <>
                          <button
                            type="button"
                            onClick={() => onChatWithDoc(doc)}
                            className="inline-flex items-center gap-1 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 transition"
                          >
                            <MessageSquare className="h-3.5 w-3.5" />
                            Chat
                          </button>
                          <button
                            type="button"
                            onClick={() => onSummarizeDoc(doc)}
                            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition"
                          >
                            <Sparkles className="h-3.5 w-3.5 text-amber-500" />
                            Summarize
                          </button>
                          <button
                            type="button"
                            disabled={reindexingId === doc.id}
                            onClick={() => handleReindex(doc.id)}
                            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 transition"
                            title={`Re-chunk with ${ragConfig.chunkSize}/${ragConfig.chunkOverlap}`}
                          >
                            <RefreshCw
                              className={`h-3.5 w-3.5 ${
                                reindexingId === doc.id ? "animate-spin text-indigo-600" : ""
                              }`}
                            />
                            Re-index
                          </button>
                        </>
                      )}
                      <button
                        type="button"
                        onClick={() => onDeleteDoc(doc)}
                        className="ml-auto inline-flex items-center gap-1 rounded-xl border border-red-200 bg-red-50/70 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-100 transition"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Delete
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
