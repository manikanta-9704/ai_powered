import React, { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Copy, Check, Loader2, RefreshCw, Sparkles, X } from "lucide-react";

const STYLES = [
  { id: "executive", label: "Executive Summary" },
  { id: "bullet_points", label: "Bullet Points" },
  { id: "detailed", label: "Detailed Breakdown" },
];

export default function SummaryModal({ document, onClose, onGenerateSummary }) {
  const [style, setStyle] = useState("executive");
  const [summaryData, setSummaryData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  const loadSummary = async (selectedStyle, forceRefresh = false) => {
    if (!document) return;
    setIsLoading(true);
    try {
      const res = await onGenerateSummary(document.id, {
        style: selectedStyle,
        force_refresh: forceRefresh,
      });
      if (res) setSummaryData(res);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (document) {
      setSummaryData(null);
      loadSummary("executive", false);
    }
  }, [document?.id]);

  if (!document) return null;

  const handleCopy = async () => {
    if (!summaryData?.summary) return;
    await navigator.clipboard?.writeText(summaryData.summary);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
      <div className="flex max-h-[88vh] w-full max-w-2xl flex-col rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2 min-w-0">
            <Sparkles className="h-5 w-5 text-amber-500 shrink-0" />
            <div className="min-w-0">
              <h2 className="truncate text-sm font-bold text-slate-900">
                Document Summary: {document.original_filename}
              </h2>
              <p className="text-xs text-slate-500">{document.page_count} pages indexed</p>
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

        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 bg-slate-50 px-5 py-2.5">
          <div className="flex items-center gap-1.5">
            {STYLES.map((item) => (
              <button
                key={item.id}
                type="button"
                disabled={isLoading}
                onClick={() => {
                  setStyle(item.id);
                  loadSummary(item.id, false);
                }}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium transition ${
                  style === item.id
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-100"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={isLoading}
              onClick={() => loadSummary(style, true)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? "animate-spin" : ""}`} />
              Regenerate
            </button>
            {summaryData?.summary && (
              <button
                type="button"
                onClick={handleCopy}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? "Copied" : "Copy"}
              </button>
            )}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-12 text-center gap-3">
              <Loader2 className="h-7 w-7 animate-spin text-indigo-600" />
              <p className="text-xs text-slate-600">
                Synthesizing representative pages into a cited summary...
              </p>
            </div>
          ) : summaryData ? (
            <div className="space-y-3">
              {summaryData.cached && (
                <span className="inline-block rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-medium text-slate-500">
                  Loaded from cache
                </span>
              )}
              <div className="documind-prose">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{summaryData.summary}</ReactMarkdown>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              Unable to generate summary. Ensure OpenAI API key is configured in backend/.env.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
