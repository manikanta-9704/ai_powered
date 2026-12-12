import React, { useState } from "react";
import ChatInterface from "../components/ChatInterface";
import CompareModal from "../components/CompareModal";
import DocumentsView from "../components/DocumentsView";
import Header from "../components/Header";
import RightPanel from "../components/RightPanel";
import SettingsModal from "../components/SettingsModal";
import Sidebar from "../components/Sidebar";
import SummaryModal from "../components/SummaryModal";
import ToastContainer from "../components/ToastContainer";
import { useDocuMind } from "../hooks/useDocuMind";

export default function DashboardPage() {
  const {
    health,
    serverSettings,
    documents,
    sessions,
    activeSessionId,
    sessionTitle,
    messages,
    selectedDocIds,
    setSelectedDocIds,
    activeSources,
    activeSourcesMessageId,
    isUploading,
    uploadProgress,
    isSending,
    toasts,
    dismissToast,
    ragConfig,
    setRagConfig,
    handleUpload,
    handleDeleteDoc,
    handleReindexDoc,
    handleSummarizeDoc,
    handleCompareDocs,
    handleSearchDocuments,
    handleSelectSession,
    handleNewConversation,
    handleDeleteSession,
    handleSendMessage,
    toggleDocScope,
    inspectMessageSources,
  } = useDocuMind();

  const [activeView, setActiveView] = useState("chat");
  const [leftSidebarOpen, setLeftSidebarOpen] = useState(false);
  const [rightPanelOpen, setRightPanelOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [compareOpen, setCompareOpen] = useState(false);
  const [summaryDoc, setSummaryDoc] = useState(null);

  const maxFileSizeMb = serverSettings?.max_file_size_mb || 25;

  const handleChatWithDoc = (doc) => {
    setSelectedDocIds([doc.id]);
    handleNewConversation();
    setActiveView("chat");
  };

  return (
    <div className="flex h-screen w-full overflow-hidden bg-slate-100">
      <ToastContainer toasts={toasts} onDismiss={dismissToast} />

      <Sidebar
        activeView={activeView}
        onSelectView={setActiveView}
        sessions={sessions}
        activeSessionId={activeSessionId}
        onSelectSession={handleSelectSession}
        onNewConversation={handleNewConversation}
        onDeleteSession={handleDeleteSession}
        documentsCount={documents.length}
        onOpenSettings={() => setSettingsOpen(true)}
        llmConfigured={health?.llm_configured ?? true}
        isOpenMobile={leftSidebarOpen}
        onCloseMobile={() => setLeftSidebarOpen(false)}
      />

      <main className="flex flex-1 flex-col min-w-0">
        <Header
          activeView={activeView}
          sessionTitle={sessionTitle}
          selectedDocIds={selectedDocIds}
          documents={documents}
          onClearScope={() => setSelectedDocIds([])}
          onOpenCompare={() => setCompareOpen(true)}
          onClearChat={() =>
            activeSessionId ? handleDeleteSession(activeSessionId) : handleNewConversation()
          }
          hasMessages={messages.length > 0}
          onToggleLeftSidebar={() => setLeftSidebarOpen(true)}
          onToggleRightPanel={() => setRightPanelOpen((prev) => !prev)}
          onOpenSettings={() => setSettingsOpen(true)}
        />

        {activeView === "chat" ? (
          <ChatInterface
            messages={messages}
            documents={documents}
            selectedDocIds={selectedDocIds}
            onClearDocScope={() => setSelectedDocIds([])}
            onSendMessage={handleSendMessage}
            isSending={isSending}
            onUpload={handleUpload}
            isUploading={isUploading}
            uploadProgress={uploadProgress}
            ragConfig={ragConfig}
            maxFileSizeMb={maxFileSizeMb}
            llmConfigured={health?.llm_configured ?? true}
            onInspectSources={(msg) => {
              inspectMessageSources(msg);
              setRightPanelOpen(true);
            }}
            activeSourcesMessageId={activeSourcesMessageId}
          />
        ) : (
          <DocumentsView
            documents={documents}
            onUpload={handleUpload}
            isUploading={isUploading}
            uploadProgress={uploadProgress}
            ragConfig={ragConfig}
            maxFileSizeMb={maxFileSizeMb}
            onDeleteDoc={handleDeleteDoc}
            onSummarizeDoc={(doc) => setSummaryDoc(doc)}
            onReindexDoc={handleReindexDoc}
            onChatWithDoc={handleChatWithDoc}
            onOpenCompare={() => setCompareOpen(true)}
            onSearchDocuments={handleSearchDocuments}
          />
        )}
      </main>

      <RightPanel
        documents={documents}
        selectedDocIds={selectedDocIds}
        onToggleDocScope={toggleDocScope}
        onSummarizeDoc={(doc) => setSummaryDoc(doc)}
        onDeleteDoc={handleDeleteDoc}
        activeSources={activeSources}
        totalVectors={health?.total_vectors || 0}
        isOpenMobile={rightPanelOpen}
        onCloseMobile={() => setRightPanelOpen(false)}
      />

      <SettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        ragConfig={ragConfig}
        onSaveConfig={setRagConfig}
        serverSettings={serverSettings}
      />

      <CompareModal
        isOpen={compareOpen}
        onClose={() => setCompareOpen(false)}
        documents={documents}
        onRunCompare={handleCompareDocs}
      />

      <SummaryModal
        document={summaryDoc}
        onClose={() => setSummaryDoc(null)}
        onGenerateSummary={handleSummarizeDoc}
      />
    </div>
  );
}
