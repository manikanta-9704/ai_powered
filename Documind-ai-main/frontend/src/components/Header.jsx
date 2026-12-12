import React from "react";
import {
  Eraser,
  GitCompareArrows,
  Menu,
  PanelRight,
  SlidersHorizontal,
} from "lucide-react";

export default function Header({
  activeView,
  sessionTitle,
  selectedDocIds,
  documents,
  onClearScope,
  onOpenCompare,
  onClearChat,
  hasMessages,
  onToggleLeftSidebar,
  onToggleRightPanel,
  onOpenSettings,
}) {
  const completedDocs = documents.filter((d) => d.status === "completed");
  const scopedNames = completedDocs
    .filter((d) => selectedDocIds.includes(d.id))
    .map((d) => d.original_filename);

  return (
    <header className="flex items-center justify-between gap-3 border-b border-slate-200 bg-white/95 backdrop-blur px-4 py-3">
      <div className="flex items-center gap-2.5 min-w-0">
        <button
          type="button"
          onClick={onToggleLeftSidebar}
          className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="min-w-0">
          <h1 className="truncate text-sm font-semibold text-slate-900">
            {activeView === "documents" ? "Document Library & Search" : sessionTitle || "New Conversation"}
          </h1>
          <div className="flex items-center gap-2 mt-0.5 flex-wrap">
            {selectedDocIds.length === 0 ? (
              <span className="text-[11px] text-slate-500">
                Scope: All indexed documents ({completedDocs.length})
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700 border border-indigo-200">
                Scoped to {scopedNames.length} doc{scopedNames.length > 1 ? "s" : ""}
                <button
                  type="button"
                  onClick={onClearScope}
                  className="hover:text-indigo-900 font-bold"
                  title="Reset to all documents"
                >
                  ×
                </button>
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        {completedDocs.length >= 2 && (
          <button
            type="button"
            onClick={onOpenCompare}
            className="hidden sm:inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 hover:border-indigo-300 transition"
          >
            <GitCompareArrows className="h-3.5 w-3.5 text-indigo-600" />
            <span>Compare Docs</span>
          </button>
        )}

        <button
          type="button"
          onClick={onOpenSettings}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition"
          title="Configure chunk size, overlap & top-K"
        >
          <SlidersHorizontal className="h-3.5 w-3.5 text-slate-500" />
          <span className="hidden md:inline">Tune RAG</span>
        </button>

        {activeView === "chat" && hasMessages && (
          <button
            type="button"
            onClick={onClearChat}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-red-50 hover:text-red-700 hover:border-red-200 transition"
            title="Clear current conversation"
          >
            <Eraser className="h-3.5 w-3.5" />
            <span className="hidden md:inline">Clear</span>
          </button>
        )}

        <button
          type="button"
          onClick={onToggleRightPanel}
          className="rounded-xl border border-slate-200 bg-white p-1.5 text-slate-600 hover:bg-slate-50 xl:hidden"
          title="Toggle sources & document panel"
          aria-label="Toggle right panel"
        >
          <PanelRight className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}
