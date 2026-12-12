import React from "react";
import {
  FileText,
  History,
  MessageSquarePlus,
  MessagesSquare,
  Settings,
  Trash2,
  X,
} from "lucide-react";
import Logo from "./Logo";

export default function Sidebar({
  activeView,
  onSelectView,
  sessions,
  activeSessionId,
  onSelectSession,
  onNewConversation,
  onDeleteSession,
  documentsCount,
  onOpenSettings,
  llmConfigured,
  isOpenMobile,
  onCloseMobile,
}) {
  return (
    <>
      {isOpenMobile && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/50 backdrop-blur-sm lg:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-slate-950 text-slate-200 border-r border-slate-800/80 transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpenMobile ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand Header */}
        <div className="flex items-center justify-between px-4 py-4 border-b border-slate-800/80">
          <Logo />
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* New Conversation CTA */}
        <div className="p-3.5">
          <button
            type="button"
            onClick={() => {
              onNewConversation();
              onSelectView("chat");
              onCloseMobile();
            }}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-3.5 py-2.5 text-xs font-semibold text-white shadow-md shadow-indigo-950/50 hover:bg-indigo-500 transition"
          >
            <MessageSquarePlus className="h-4 w-4" />
            <span>New Conversation</span>
          </button>
        </div>

        {/* Primary Navigation */}
        <nav className="px-3 space-y-1">
          <button
            type="button"
            onClick={() => {
              onSelectView("chat");
              onCloseMobile();
            }}
            className={`flex w-full items-center justify-between rounded-xl px-3 py-2 text-xs font-medium transition ${
              activeView === "chat"
                ? "bg-slate-800/90 text-white"
                : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
            }`}
          >
            <span className="flex items-center gap-2.5">
              <MessagesSquare className="h-4 w-4 text-indigo-400" />
              Chat Workspace
            </span>
          </button>

          <button
            type="button"
            onClick={() => {
              onSelectView("documents");
              onCloseMobile();
            }}
            className={`flex w-full items-center justify-between rounded-xl px-3 py-2 text-xs font-medium transition ${
              activeView === "documents"
                ? "bg-slate-800/90 text-white"
                : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
            }`}
          >
            <span className="flex items-center gap-2.5">
              <FileText className="h-4 w-4 text-emerald-400" />
              Documents
            </span>
            <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-slate-300">
              {documentsCount}
            </span>
          </button>
        </nav>

        {/* Chat History List */}
        <div className="mt-5 flex-1 flex flex-col min-h-0 px-3">
          <div className="flex items-center justify-between px-2 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            <span className="flex items-center gap-1.5">
              <History className="h-3.5 w-3.5" />
              Chat History
            </span>
            <span>{sessions.length}</span>
          </div>

          <div className="flex-1 overflow-y-auto space-y-1 pr-1">
            {sessions.length === 0 ? (
              <p className="px-2 py-3 text-xs text-slate-500 italic">
                No previous conversations yet. Ask a question to start one.
              </p>
            ) : (
              sessions.map((session) => {
                const isActive = session.id === activeSessionId && activeView === "chat";
                return (
                  <div
                    key={session.id}
                    className={`group flex items-center gap-2 rounded-xl px-2.5 py-2 text-xs transition cursor-pointer ${
                      isActive
                        ? "bg-indigo-600/20 text-white border border-indigo-500/30"
                        : "text-slate-400 hover:bg-slate-900 hover:text-slate-200 border border-transparent"
                    }`}
                    onClick={() => {
                      onSelectSession(session.id);
                      onSelectView("chat");
                      onCloseMobile();
                    }}
                  >
                    <div className="flex-1 min-w-0">
                      <p className="truncate font-medium">{session.title}</p>
                      <p className="text-[10px] text-slate-500 mt-0.5">
                        {session.message_count} messages
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteSession(session.id);
                      }}
                      className="opacity-0 group-hover:opacity-100 rounded-md p-1 text-slate-500 hover:bg-slate-800 hover:text-red-400 transition"
                      title="Delete conversation"
                      aria-label="Delete conversation"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Footer: LLM status & Settings */}
        <div className="border-t border-slate-800/80 p-3 space-y-2">
          <div className="flex items-center justify-between rounded-xl bg-slate-900/90 px-3 py-2 border border-slate-800">
            <span className="text-[11px] text-slate-400">OpenAI Status</span>
            <span
              className={`inline-flex items-center gap-1.5 text-[11px] font-medium ${
                llmConfigured ? "text-emerald-400" : "text-amber-400"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  llmConfigured ? "bg-emerald-400" : "bg-amber-400"
                }`}
              />
              {llmConfigured ? "Connected" : "Key Needed"}
            </span>
          </div>

          <button
            type="button"
            onClick={() => {
              onOpenSettings();
              onCloseMobile();
            }}
            className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium text-slate-300 hover:bg-slate-900 hover:text-white transition"
          >
            <Settings className="h-4 w-4 text-slate-400" />
            <span>Settings</span>
          </button>
        </div>
      </aside>
    </>
  );
}
