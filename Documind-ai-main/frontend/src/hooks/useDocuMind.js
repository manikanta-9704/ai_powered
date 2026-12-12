import { useCallback, useEffect, useState } from "react";
import {
  compareDocuments,
  deleteChatHistory,
  deleteDocument,
  extractErrorMessage,
  fetchHealth,
  fetchSettings,
  getChatHistory,
  listChatSessions,
  listDocuments,
  reindexDocument,
  searchDocuments,
  sendChatMessage,
  summarizeDocument,
  uploadDocuments,
} from "../services/api";

export function useDocuMind() {
  const [health, setHealth] = useState(null);
  const [serverSettings, setServerSettings] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [sessionTitle, setSessionTitle] = useState("New Conversation");
  const [messages, setMessages] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [activeSources, setActiveSources] = useState([]);
  const [activeSourcesMessageId, setActiveSourcesMessageId] = useState(null);

  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isSending, setIsSending] = useState(false);
  const [toasts, setToasts] = useState([]);

  const [ragConfig, setRagConfig] = useState({
    chunkSize: 800,
    chunkOverlap: 150,
    topK: 4,
    temperature: 0.2,
    extractionEngine: "auto",
  });

  const pushToast = useCallback((type, message, title = "") => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev, { id, type, message, title }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 5500);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const refreshSystemState = useCallback(async () => {
    try {
      const [healthData, docsData, sessionsData] = await Promise.all([
        fetchHealth(),
        listDocuments(),
        listChatSessions(),
      ]);
      setHealth(healthData);
      setDocuments(docsData);
      setSessions(sessionsData);
    } catch (err) {
      pushToast("error", extractErrorMessage(err, "Unable to reach DocuMind backend."), "Connection Error");
    }
  }, [pushToast]);

  useEffect(() => {
    const bootstrap = async () => {
      try {
        const [healthData, settingsData, docsData, sessionsData] = await Promise.all([
          fetchHealth(),
          fetchSettings(),
          listDocuments(),
          listChatSessions(),
        ]);
        setHealth(healthData);
        setServerSettings(settingsData);
        setDocuments(docsData);
        setSessions(sessionsData);
        setRagConfig((prev) => ({
          ...prev,
          chunkSize: settingsData.default_chunk_size || prev.chunkSize,
          chunkOverlap: settingsData.default_chunk_overlap ?? prev.chunkOverlap,
          topK: settingsData.default_top_k || prev.topK,
          temperature: settingsData.openai_temperature ?? prev.temperature,
          extractionEngine: settingsData.default_extraction_engine || prev.extractionEngine,
        }));
      } catch (err) {
        pushToast(
          "error",
          extractErrorMessage(err, "Backend API is offline. Start FastAPI on port 8000."),
          "Backend Unavailable"
        );
      }
    };
    bootstrap();
  }, [pushToast]);

  const handleUpload = useCallback(
    async (files) => {
      const maxMb = serverSettings?.max_file_size_mb || 25;
      for (const file of files) {
        if (!file.name.toLowerCase().endsWith(".pdf")) {
          pushToast("error", `'${file.name}' is not a PDF file.`, "Invalid File Type");
          return;
        }
        if (file.size > maxMb * 1024 * 1024) {
          pushToast("error", `'${file.name}' exceeds the ${maxMb} MB size limit.`, "File Too Large");
          return;
        }
      }

      setIsUploading(true);
      setUploadProgress(0);
      try {
        const res = await uploadDocuments(files, {
          chunkSize: ragConfig.chunkSize,
          chunkOverlap: ragConfig.chunkOverlap,
          extractionEngine: ragConfig.extractionEngine,
          onUploadProgress: setUploadProgress,
        });

        await refreshSystemState();

        if (res.indexed_count > 0) {
          pushToast(
            "success",
            `Indexed ${res.indexed_count} PDF document(s) into FAISS.`,
            "Upload Complete"
          );
        }
        if (res.failed_count > 0) {
          const firstErr = res.documents.find((d) => d.status === "failed")?.error_message;
          pushToast(
            "error",
            firstErr || `${res.failed_count} file(s) could not be extracted.`,
            "PDF Extraction Warning"
          );
        }
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Upload failed."), "Upload Failed");
      } finally {
        setIsUploading(false);
        setUploadProgress(0);
      }
    },
    [ragConfig, serverSettings, refreshSystemState, pushToast]
  );

  const handleDeleteDoc = useCallback(
    async (doc) => {
      try {
        await deleteDocument(doc.id);
        setSelectedDocIds((prev) => prev.filter((id) => id !== doc.id));
        await refreshSystemState();
        pushToast("info", `Removed '${doc.original_filename}' from SQLite and FAISS.`, "Document Deleted");
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Could not delete document."), "Delete Error");
      }
    },
    [refreshSystemState, pushToast]
  );

  const handleReindexDoc = useCallback(
    async (docId, payload) => {
      try {
        const updated = await reindexDocument(docId, payload);
        await refreshSystemState();
        if (updated.status === "completed") {
          pushToast(
            "success",
            `Re-indexed '${updated.original_filename}' (${updated.chunk_count} chunks).`,
            "Re-index Complete"
          );
        } else {
          pushToast("error", updated.error_message || "Re-index failed.", "Re-index Error");
        }
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Failed to re-index document."), "Re-index Error");
      }
    },
    [refreshSystemState, pushToast]
  );

  const handleSummarizeDoc = useCallback(
    async (docId, payload) => {
      try {
        return await summarizeDocument(docId, payload);
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Summarization failed."), "Summary Error");
        return null;
      }
    },
    [pushToast]
  );

  const handleCompareDocs = useCallback(
    async (payload) => {
      try {
        const res = await compareDocuments(payload);
        if (res.sources?.length) {
          setActiveSources(res.sources);
          setActiveSourcesMessageId(null);
        }
        return res;
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Document comparison failed."), "Compare Error");
        return null;
      }
    },
    [pushToast]
  );

  const handleSearchDocuments = useCallback(
    async (query) => {
      try {
        return await searchDocuments(query, 8);
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Search failed."), "Search Error");
        return null;
      }
    },
    [pushToast]
  );

  const handleSelectSession = useCallback(
    async (sessionId) => {
      try {
        const history = await getChatHistory(sessionId);
        setActiveSessionId(history.session_id);
        setSessionTitle(history.title);
        setMessages(history.messages || []);
        setSelectedDocIds(history.document_ids || []);
        const lastAssistant = [...(history.messages || [])]
          .reverse()
          .find((m) => m.role === "assistant" && m.sources?.length);
        setActiveSources(lastAssistant?.sources || []);
        setActiveSourcesMessageId(lastAssistant?.id || null);
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Failed to load conversation."), "History Error");
      }
    },
    [pushToast]
  );

  const handleNewConversation = useCallback(() => {
    setActiveSessionId(null);
    setSessionTitle("New Conversation");
    setMessages([]);
    setActiveSources([]);
    setActiveSourcesMessageId(null);
  }, []);

  const handleDeleteSession = useCallback(
    async (sessionId) => {
      try {
        await deleteChatHistory(sessionId);
        if (activeSessionId === sessionId) {
          handleNewConversation();
        }
        await refreshSystemState();
        pushToast("info", "Conversation history cleared.", "History Cleared");
      } catch (err) {
        pushToast("error", extractErrorMessage(err, "Failed to clear conversation."), "Clear Error");
      }
    },
    [activeSessionId, handleNewConversation, refreshSystemState, pushToast]
  );

  const handleSendMessage = useCallback(
    async (text) => {
      const optimisticUserMsg = {
        id: `temp-${Date.now()}`,
        role: "user",
        content: text,
        sources: [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimisticUserMsg]);
      setIsSending(true);

      try {
        const response = await sendChatMessage({
          session_id: activeSessionId,
          message: text,
          document_ids: selectedDocIds.length ? selectedDocIds : null,
          top_k: ragConfig.topK,
          temperature: ragConfig.temperature,
        });

        setActiveSessionId(response.session_id);
        setSessionTitle(response.session_title);
        setMessages((prev) => [
          ...prev.filter((m) => m.id !== optimisticUserMsg.id),
          { ...optimisticUserMsg, id: `user-${response.message.id}` },
          response.message,
        ]);
        setActiveSources(response.sources || []);
        setActiveSourcesMessageId(response.message.id);
        await refreshSystemState();
      } catch (err) {
        setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
        pushToast("error", extractErrorMessage(err, "Failed to generate answer."), "Chat Error");
      } finally {
        setIsSending(false);
      }
    },
    [activeSessionId, selectedDocIds, ragConfig, refreshSystemState, pushToast]
  );

  const toggleDocScope = useCallback((docId) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  }, []);

  const inspectMessageSources = useCallback((message) => {
    setActiveSources(message.sources || []);
    setActiveSourcesMessageId(message.id);
  }, []);

  return {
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
  };
}
