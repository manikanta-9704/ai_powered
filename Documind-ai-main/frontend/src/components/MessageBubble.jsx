import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Bot, FileText, Search, User } from "lucide-react";

export default function MessageBubble({ message, onInspectSources, isSourcesActive }) {
  const isUser = message.role === "user";

  return (
    <div className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-sm mt-0.5">
          <Bot className="h-4 w-4" />
        </div>
      )}

      <div
        className={`max-w-[88%] sm:max-w-[78%] rounded-2xl px-4 py-3 shadow-sm ${
          isUser
            ? "bg-indigo-600 text-white"
            : "bg-white border border-slate-200 text-slate-800"
        }`}
      >
        {isUser ? (
          <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.content}</p>
        ) : (
          <div className="space-y-3">
            {message.standalone_query &&
              message.standalone_query.toLowerCase() !== message.content.toLowerCase() && (
                <div className="inline-flex items-center gap-1.5 rounded-lg bg-slate-50 px-2.5 py-1 text-[11px] text-slate-500 border border-slate-200/80">
                  <Search className="h-3 w-3 text-indigo-500 shrink-0" />
                  <span className="truncate max-w-md">
                    Retrieval query: <span className="font-medium text-slate-700">{message.standalone_query}</span>
                  </span>
                </div>
              )}

            <div className="documind-prose">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
            </div>

            {message.sources && message.sources.length > 0 && (
              <div className="pt-2 border-t border-slate-100">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
                    Sources ({message.sources.length})
                  </span>
                  <button
                    type="button"
                    onClick={() => onInspectSources(message)}
                    className={`text-[11px] font-medium transition ${
                      isSourcesActive
                        ? "text-indigo-700 underline"
                        : "text-indigo-600 hover:text-indigo-800"
                    }`}
                  >
                    Inspect chunks in panel →
                  </button>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {message.sources.map((src, index) => (
                    <button
                      key={`${src.document_id}-${src.chunk_index}-${index}`}
                      type="button"
                      onClick={() => onInspectSources(message)}
                      className="inline-flex items-center gap-1 rounded-lg bg-indigo-50/80 hover:bg-indigo-100 px-2 py-1 text-[11px] font-medium text-indigo-700 border border-indigo-100 transition"
                      title={src.snippet}
                    >
                      <FileText className="h-3 w-3 shrink-0" />
                      <span className="max-w-[140px] truncate">{src.document_name}</span>
                      <span className="text-indigo-500">p.{src.page_number}</span>
                      <span className="font-mono text-[10px] text-indigo-600/90">
                        {Math.round((src.score || 0) * 100)}%
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-700 mt-0.5">
          <User className="h-4 w-4" />
        </div>
      )}
    </div>
  );
}
