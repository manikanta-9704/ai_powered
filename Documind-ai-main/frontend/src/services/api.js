import axios from "axios";

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 120000,
});

export function extractErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  if (error?.response?.data?.detail) {
    return error.response.data.detail;
  }
  if (error?.message) {
    return error.message;
  }
  return fallback;
}

export function extractErrorCode(error) {
  return error?.response?.data?.code || null;
}

export async function fetchHealth() {
  const { data } = await apiClient.get("/health");
  return data;
}

export async function fetchSettings() {
  const { data } = await apiClient.get("/settings");
  return data;
}

export async function listDocuments(search = "") {
  const params = search.trim() ? { search: search.trim() } : {};
  const { data } = await apiClient.get("/documents", { params });
  return data;
}

export async function getDocumentDetail(documentId) {
  const { data } = await apiClient.get(`/documents/${documentId}`);
  return data;
}

export async function uploadDocuments(
  files,
  { chunkSize, chunkOverlap, extractionEngine, onUploadProgress } = {}
) {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append("files", file);
  });
  if (chunkSize) formData.append("chunk_size", String(chunkSize));
  if (chunkOverlap !== undefined && chunkOverlap !== null) {
    formData.append("chunk_overlap", String(chunkOverlap));
  }
  if (extractionEngine) formData.append("extraction_engine", extractionEngine);

  const { data } = await apiClient.post("/documents/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (progressEvent) => {
      if (!onUploadProgress || !progressEvent.total) return;
      const percent = Math.min(100, Math.round((progressEvent.loaded * 100) / progressEvent.total));
      onUploadProgress(percent);
    },
  });
  return data;
}

export async function deleteDocument(documentId) {
  const { data } = await apiClient.delete(`/documents/${documentId}`);
  return data;
}

export async function reindexDocument(documentId, payload) {
  const { data } = await apiClient.post(`/documents/${documentId}/reindex`, payload);
  return data;
}

export async function summarizeDocument(documentId, payload = { style: "executive", force_refresh: false }) {
  const { data } = await apiClient.post(`/documents/${documentId}/summarize`, payload);
  return data;
}

export async function compareDocuments(payload) {
  const { data } = await apiClient.post("/documents/compare", payload);
  return data;
}

export async function searchDocuments(query, topK = 6) {
  const { data } = await apiClient.get("/documents/search", {
    params: { q: query, top_k: topK },
  });
  return data;
}

export async function sendChatMessage(payload) {
  const { data } = await apiClient.post("/chat", payload);
  return data;
}

export async function listChatSessions() {
  const { data } = await apiClient.get("/chat/sessions");
  return data;
}

export async function getChatHistory(sessionId) {
  const { data } = await apiClient.get(`/chat/history/${sessionId}`);
  return data;
}

export async function deleteChatHistory(sessionId) {
  const { data } = await apiClient.delete(`/chat/history/${sessionId}`);
  return data;
}

export default apiClient;
