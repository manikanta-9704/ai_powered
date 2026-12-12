import React, { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Check, GitCompareArrows, Loader2, X } from "lucide-react";

export default function CompareModal({ isOpen, onClose, documents, onRunCompare }) {
  const completedDocs = documents.filter((d) => d.status === "completed");
  const [selectedIds, setSelectedIds] = useState([]);
  const [question, setQuestion] = useState(
    "Compare the key findings, terms, metrics, and differences across these documents."
  );
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (isOpen) {
      setSelectedIds(completedDocs.slice(0, 2).map((d) => d.id));
      setResult(null);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const toggleDoc = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleCompare = async (e) => {
    e.preventDefault();
    if (selectedIds.length < 2) return;
    setIsLoading(true);
    try {
      const data = await onRunCompare({
        document_ids: selectedIds,
        question: question.trim() || undefined,
      });
      setResult(data);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2">
            <GitCompareArrows className="h-5 w-5 text-indigo-600" />
            <div>
              <h2 className="text-sm font-bold text-slate-900">Multiple Document Comparison</h2>
              <p className="text-xs text-slate-500">
                Balanced FAISS retrieval across 2+ selected PDFs with cited comparison matrix
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          <form onSubmit={handleCompare} className="space-y-4">
            <div className="space-y-2">
              <label className="text-xs font-semibold text-slate-700">
                Select Documents to Compare (minimum 2)
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {completedDocs.map((doc) => {
                  const active = selectedIds.includes(doc.id);
                  return (
                    <button
                      key={doc.id}
                      type="button"
                      onClick={() => toggleDoc(doc.id)}
                      className={`flex items-center justify-between rounded-xl border px-3 py-2 text-left text-xs transition ${
                        active
                          ? "border-indigo-500 bg-indigo-50 text-indigo-900 font-medium"
                          : "border-slate-200 bg-white text-slate-700 hover:border-slate-300"
                      }`}
                    >
                      <span className="truncate pr-2">{doc.original_filename}</span>
                      {active && <Check className="h-4 w-4 text-indigo-600 shrink-0" />}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">
                Comparison Focus / Question
              </label>
              <textarea
                rows={2}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                className="w-full rounded-xl border border-slate-200 p-3 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                placeholder="E.g. Compare pricing, SLA guarantees, and termination terms..."
              />
            </div>

            <button
              type="submit"
              disabled={selectedIds.length < 2 || isLoading}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50 transition"
            >
              {isLoading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Comparing documents...
                </>
              ) : (
                <>
                  <GitCompareArrows className="h-4 w-4" />
                  Run Comparison ({selectedIds.length} docs)
                </>
              )}
            </button>
          </form>

          {result && (
            <div className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4 space-y-3">
              <div className="flex flex-wrap items-center gap-1.5">
                {result.document_names.map((name) => (
                  <span
                    key={name}
                    className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-700 border border-slate-200"
                  >
                    {name}
                  </span>
                ))}
              </div>
              <div className="documind-prose bg-white rounded-xl p-4 border border-slate-200">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{result.comparison}</ReactMarkdown>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
