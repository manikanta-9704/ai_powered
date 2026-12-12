import React, { useEffect, useRef, useState } from "react";
import { AlertTriangle, Loader2, Paperclip, SendHorizontal } from "lucide-react";
import MessageBubble from "./MessageBubble";
import WelcomeScreen from "./WelcomeScreen";

export default function ChatInterface({
  messages,
  documents,
  selectedDocIds,
  onClearDocScope,
  onSendMessage,
  isSending,
  onUpload,
  isUploading,
  uploadProgress,
  ragConfig,
  maxFileSizeMb,
  llmConfigured,
  onInspectSources,
  activeSourcesMessageId,
}) {
  const [input, setInput] = useState("");
  const bottomRef = useRef(null);
  const attachInputRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isSending]);

  const handleSubmit = (e) => {
    e?.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isSending) return;
    setInput("");
    onSendMessage(trimmed);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const scopedDocs = documents.filter((d) => selectedDocIds.includes(d.id));

  return (
    <div className="flex flex-1 flex-col min-h-0 bg-slate-50/70">
      {llmConfigured === false && (
        <div className="mx-4 mt-3 flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
          <div>
            <span className="font-semibold">OpenAI API Key Not Configured:</span> Set{" "}
            <code className="rounded bg-amber-100 px-1 py-0.5 font-mono text-[11px]">
              OPENAI_API_KEY
            </code>{" "}
            in <code className="rounded bg-amber-100 px-1 py-0.5 font-mono text-[11px]">backend/.env</code>{" "}
            and restart the backend to enable LLM chat, comparison, and summarization. PDF uploads and semantic search work offline right now.
          </div>
        </div>
      )}

      <div className="flex-1 overflow-y-auto px-4 py-4">
        {messages.length === 0 ? (
          <WelcomeScreen
            documents={documents}
            onUpload={onUpload}
            isUploading={isUploading}
            uploadProgress={uploadProgress}
            ragConfig={ragConfig}
            maxFileSizeMb={maxFileSizeMb}
            onSelectSuggestedPrompt={(prompt) => setInput(prompt)}
          />
        ) : (
          <div className="mx-auto max-w-3xl space-y-4 pb-2">
            {messages.map((msg) => (
              <MessageBubble
                key={msg.id}
                message={msg}
                onInspectSources={onInspectSources}
                isSourcesActive={activeSourcesMessageId === msg.id}
              />
            ))}

            {isSending && (
              <div className="flex items-center gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
                  <Loader2 className="h-4 w-4 animate-spin" />
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600 shadow-sm flex items-center gap-2">
                  <span className="inline-flex gap-1">
                    <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-bounce" />
                    <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-bounce [animation-delay:120ms]" />
                    <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-bounce [animation-delay:240ms]" />
                  </span>
                  <span>Searching FAISS chunks & generating cited answer...</span>
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      <div className="border-t border-slate-200 bg-white px-4 py-3">
        <div className="mx-auto max-w-3xl space-y-2">
          {scopedDocs.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] font-medium text-slate-500">Chatting with:</span>
              {scopedDocs.map((doc) => (
                <span
                  key={doc.id}
                  className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-medium text-indigo-700 border border-indigo-200"
                >
                  {doc.original_filename}
                </span>
              ))}
              <button
                type="button"
                onClick={onClearDocScope}
                className="text-[11px] text-slate-500 hover:text-slate-800 underline ml-1"
              >
                Reset to all
              </button>
            </div>
          )}

          <form
            onSubmit={handleSubmit}
            className="flex items-end gap-2 rounded-2xl border border-slate-300 bg-slate-50/70 p-2 focus-within:border-indigo-500 focus-within:bg-white focus-within:ring-2 focus-within:ring-indigo-500/15 transition"
          >
            <input
              ref={attachInputRef}
              type="file"
              multiple
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => {
                const files = Array.from(e.target.files || []);
                if (files.length) onUpload(files);
                e.target.value = "";
              }}
            />
            <button
              type="button"
              disabled={isUploading}
              onClick={() => attachInputRef.current?.click()}
              className="rounded-xl p-2 text-slate-500 hover:bg-slate-200/70 hover:text-indigo-600 disabled:opacity-50 transition"
              title="Upload PDF documents"
              aria-label="Upload PDF documents"
            >
              {isUploading ? (
                <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              ) : (
                <Paperclip className="h-4 w-4" />
              )}
            </button>

            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your uploaded PDFs (Enter to send, Shift+Enter for newline)..."
              className="flex-1 resize-none bg-transparent py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none max-h-36"
            />

            <button
              type="submit"
              disabled={!input.trim() || isSending}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition"
            >
              <SendHorizontal className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>

          <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
            <span>Top-K: {ragConfig.topK} chunks • Chunk: {ragConfig.chunkSize}/{ragConfig.chunkOverlap}</span>
            <span>Answers strictly grounded in retrieved PDF context</span>
          </div>
        </div>
      </div>
    </div>
  );
}
