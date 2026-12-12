import React from "react";
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Database,
  FileText,
  Layers,
  Loader2,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";

function StatusBadge({ status, errorMessage }) {
  if (status === "completed") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 border border-emerald-200">
        <CheckCircle2 className="h-3 w-3" />
        Indexed
      </span>
    );
  }
  if (status === "processing" || status === "pending") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-700 border border-indigo-200">
        <Loader2 className="h-3 w-3 animate-spin" />
        Processing
      </span>
    );
  }
  return (
    <span
      className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2 py-0.5 text-[10px] font-semibold text-red-700 border border-red-200"
      title={errorMessage || "Extraction failed"}
    >
      <AlertCircle className="h-3 w-3" />
      Failed
    </span>
  );
}

export default function RightPanel({
  documents,
  selectedDocIds,
  onToggleDocScope,
  onSummarizeDoc,
  onDeleteDoc,
  activeSources,
  totalVectors,
  isOpenMobile,
  onCloseMobile,
}) {
  const completedDocs = documents.filter((d) => d.status === "completed");
  const totalPages = completedDocs.reduce((acc, d) => acc + (d.page_count || 0), 0);

  return (
    <>
      {isOpenMobile && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/40 backdrop-blur-sm xl:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        className={`fixed inset-y-0 right-0 z-40 flex w-80 flex-col border-l border-slate-200 bg-white transition-transform duration-200 xl:static xl:translate-x-0 ${
          isOpenMobile ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3.5">
          <div>
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-800">
              Document & Retrieval Inspector
            </h2>
            <p className="text-[11px] text-slate-500">FAISS index & cited passages</p>
          </div>
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 xl:hidden"
            aria-label="Close right panel"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-5">
          {/* Index Metrics */}
          <div className="grid grid-cols-3 gap-2">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-2.5 text-center">
              <p className="text-lg font-bold text-slate-900">{completedDocs.length}</p>
              <p className="text-[10px] font-medium text-slate-500">Indexed Docs</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-2.5 text-center">
              <p className="text-lg font-bold text-slate-900">{totalPages}</p>
              <p className="text-[10px] font-medium text-slate-500">Pages</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-2.5 text-center">
              <p className="text-lg font-bold text-indigo-600">{totalVectors}</p>
              <p className="text-[10px] font-medium text-slate-500">FAISS Vectors</p>
            </div>
          </div>

          {/* Uploaded Documents Status List */}
          <section className="space-y-2.5">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
                <Database className="h-3.5 w-3.5 text-indigo-600" />
                Uploaded Documents
              </h3>
              <span className="text-[11px] text-slate-400">Check to filter chat</span>
            </div>

            {documents.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
                No PDFs uploaded yet.
              </div>
            ) : (
              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {documents.map((doc) => {
                  const isScoped = selectedDocIds.includes(doc.id);
                  const canScope = doc.status === "completed";
                  return (
                    <div
                      key={doc.id}
                      className={`rounded-xl border p-2.5 transition ${
                        isScoped
                          ? "border-indigo-300 bg-indigo-50/50"
                          : "border-slate-200 bg-white hover:border-slate-300"
                      }`}
                    >
                      <div className="flex items-start gap-2">
                        <input
                          type="checkbox"
                          disabled={!canScope}
                          checked={isScoped}
                          onChange={() => onToggleDocScope(doc.id)}
                          className="mt-1 h-3.5 w-3.5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 disabled:opacity-40"
                          title="Filter chat retrieval to this document"
                        />
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between gap-1.5">
                            <p
                              className="truncate text-xs font-semibold text-slate-800"
                              title={doc.original_filename}
                            >
                              {doc.original_filename}
                            </p>
                            <StatusBadge status={doc.status} errorMessage={doc.error_message} />
                          </div>

                          {doc.status === "completed" ? (
                            <p className="mt-1 text-[11px] text-slate-500">
                              {doc.page_count} pg • {doc.chunk_count} chunks • {doc.chunk_size}/{doc.chunk_overlap}
                            </p>
                          ) : (
                            doc.error_message && (
                              <p className="mt-1 text-[11px] text-red-600 line-clamp-2">
                                {doc.error_message}
                              </p>
                            )
                          )}

                          <div className="mt-2 flex items-center gap-2">
                            {doc.status === "completed" && (
                              <button
                                type="button"
                                onClick={() => onSummarizeDoc(doc)}
                                className="inline-flex items-center gap-1 rounded-lg bg-slate-100 hover:bg-indigo-100 px-2 py-1 text-[10px] font-medium text-slate-700 hover:text-indigo-700 transition"
                              >
                                <Sparkles className="h-3 w-3" />
                                Summarize
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => onDeleteDoc(doc)}
                              className="inline-flex items-center gap-1 rounded-lg bg-slate-100 hover:bg-red-100 px-2 py-1 text-[10px] font-medium text-slate-600 hover:text-red-700 transition"
                            >
                              <Trash2 className="h-3 w-3" />
                              Delete
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* Retrieval Source Information */}
          <section className="space-y-2.5">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
                <Layers className="h-3.5 w-3.5 text-violet-600" />
                Retrieval Source Chunks
              </h3>
              {activeSources.length > 0 && (
                <span className="rounded-full bg-violet-50 px-2 py-0.5 text-[10px] font-semibold text-violet-700 border border-violet-200">
                  Top-{activeSources.length}
                </span>
              )}
            </div>

            {activeSources.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 p-4 text-center space-y-1">
                <BookOpen className="h-5 w-5 text-slate-300 mx-auto" />
                <p className="text-xs text-slate-500">
                  Ask a question or click any citation badge to inspect the retrieved FAISS passages and similarity scores.
                </p>
              </div>
            ) : (
              <div className="space-y-2.5">
                {activeSources.map((src, idx) => {
                  const pct = Math.round((src.score || 0) * 100);
                  return (
                    <div
                      key={`${src.document_id}-${src.chunk_index}-${idx}`}
                      className="rounded-xl border border-slate-200 bg-slate-50/60 p-3 space-y-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-800 truncate">
                          <FileText className="h-3.5 w-3.5 text-indigo-500 shrink-0" />
                          <span className="truncate">{src.document_name}</span>
                        </span>
                        <span className="shrink-0 rounded-md bg-white px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700 border border-slate-200">
                          p.{src.page_number}
                        </span>
                      </div>

                      <div className="space-y-1">
                        <div className="flex items-center justify-between text-[10px] text-slate-500">
                          <span>Chunk #{src.chunk_index}</span>
                          <span className="font-mono font-medium text-indigo-700">{pct}% match</span>
                        </div>
                        <div className="h-1.5 w-full rounded-full bg-slate-200 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-emerald-500"
                            style={{ width: `${Math.max(8, Math.min(100, pct))}%` }}
                          />
                        </div>
                      </div>

                      <p className="text-[11px] leading-relaxed text-slate-600 bg-white rounded-lg p-2 border border-slate-200/80">
                        {src.snippet}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </div>
      </aside>
    </>
  );
}
