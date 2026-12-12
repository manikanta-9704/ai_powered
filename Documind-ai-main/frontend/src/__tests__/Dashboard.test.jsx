import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as api from "../services/api";

vi.mock("../services/api", () => ({
  extractErrorMessage: (err, fallback) => err?.message || fallback,
  fetchHealth: vi.fn(),
  fetchSettings: vi.fn(),
  listDocuments: vi.fn(),
  listChatSessions: vi.fn(),
  uploadDocuments: vi.fn(),
  deleteDocument: vi.fn(),
  reindexDocument: vi.fn(),
  summarizeDocument: vi.fn(),
  compareDocuments: vi.fn(),
  searchDocuments: vi.fn(),
  sendChatMessage: vi.fn(),
  getChatHistory: vi.fn(),
  deleteChatHistory: vi.fn(),
}));

const SAMPLE_DOCS = [
  {
    id: 1,
    original_filename: "architecture_spec.pdf",
    file_size_bytes: 204800,
    page_count: 5,
    chunk_count: 12,
    char_count: 8400,
    chunk_size: 800,
    chunk_overlap: 150,
    extraction_engine: "auto",
    status: "completed",
    error_message: null,
    has_summary: false,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  },
  {
    id: 2,
    original_filename: "security_audit.pdf",
    file_size_bytes: 102400,
    page_count: 3,
    chunk_count: 6,
    char_count: 4200,
    chunk_size: 800,
    chunk_overlap: 150,
    extraction_engine: "auto",
    status: "completed",
    error_message: null,
    has_summary: true,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  },
];

describe("DocuMind Dashboard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.fetchHealth.mockResolvedValue({
      status: "healthy",
      app_name: "DocuMind",
      database: "ok",
      vector_store_ready: true,
      indexed_documents: 2,
      total_vectors: 18,
      llm_configured: true,
      embedding_model: "sentence-transformers/all-MiniLM-L6-v2",
    });
    api.fetchSettings.mockResolvedValue({
      app_name: "DocuMind",
      openai_model: "gpt-4o-mini",
      openai_temperature: 0.2,
      llm_configured: true,
      embedding_model: "sentence-transformers/all-MiniLM-L6-v2",
      default_chunk_size: 800,
      default_chunk_overlap: 150,
      default_top_k: 4,
      default_extraction_engine: "auto",
      max_file_size_mb: 25,
      chunk_size_presets: [500, 800, 1000],
      chunk_overlap_presets: [100, 150, 200],
    });
    api.listDocuments.mockResolvedValue(SAMPLE_DOCS);
    api.listChatSessions.mockResolvedValue([]);
  });

  it("renders sidebar, welcome screen, upload dropzone, and right panel document stats", async () => {
    render(<App />);

    expect(await screen.findByText("DocuMind")).toBeInTheDocument();
    expect(screen.getByText("Ask anything about your PDF documents")).toBeInTheDocument();
    expect(screen.getByText("Drag and drop PDF documents here")).toBeInTheDocument();
    expect(await screen.findByText("architecture_spec.pdf")).toBeInTheDocument();
    expect(screen.getByText("security_audit.pdf")).toBeInTheDocument();
    expect(screen.getByText("18")).toBeInTheDocument();
  });

  it("submits a chat message and displays grounded response with source citations", async () => {
    api.sendChatMessage.mockResolvedValue({
      session_id: "sess-1",
      session_title: "What is the FAISS top-K?",
      answer: "DocuMind retrieves the top 4 chunks [architecture_spec.pdf, p. 2].",
      standalone_query: "What is the FAISS top-K?",
      sources: [
        {
          document_id: 1,
          document_name: "architecture_spec.pdf",
          page_number: 2,
          chunk_index: 3,
          score: 0.91,
          snippet: "FAISS retrieves the top 4 chunks by cosine similarity.",
        },
      ],
      message: {
        id: 101,
        session_id: "sess-1",
        role: "assistant",
        content: "DocuMind retrieves the top 4 chunks [architecture_spec.pdf, p. 2].",
        standalone_query: "What is the FAISS top-K?",
        sources: [
          {
            document_id: 1,
            document_name: "architecture_spec.pdf",
            page_number: 2,
            chunk_index: 3,
            score: 0.91,
            snippet: "FAISS retrieves the top 4 chunks by cosine similarity.",
          },
        ],
        created_at: new Date().toISOString(),
      },
    });

    render(<App />);
    await screen.findByText("architecture_spec.pdf");

    const input = screen.getByPlaceholderText(/Ask a question about your uploaded PDFs/i);
    fireEvent.change(input, { target: { value: "What is the FAISS top-K?" } });
    fireEvent.submit(input.closest("form"));

    await waitFor(() => {
      expect(screen.getByText(/DocuMind retrieves the top 4 chunks/i)).toBeInTheDocument();
    });
    expect(screen.getByText("91% match")).toBeInTheDocument();
  });

  it("validates non-PDF uploads client-side and shows an error toast", async () => {
    render(<App />);
    await screen.findByText("architecture_spec.pdf");

    const fileInput = document.querySelector('input[type="file"]');
    const txtFile = new File(["hello"], "notes.txt", { type: "text/plain" });
    fireEvent.change(fileInput, { target: { files: [txtFile] } });

    expect(await screen.findByText("Invalid File Type")).toBeInTheDocument();
    expect(api.uploadDocuments).not.toHaveBeenCalled();
  });

  it("navigates to Documents view and runs semantic document search", async () => {
    api.searchDocuments.mockResolvedValue({
      query: "encryption",
      matching_documents: [SAMPLE_DOCS[1]],
      chunk_hits: [
        {
          document_id: 2,
          document_name: "security_audit.pdf",
          page_number: 1,
          chunk_index: 0,
          score: 0.88,
          snippet: "All secrets use environment variables and TLS encryption.",
          match_type: "semantic",
        },
      ],
    });

    render(<App />);
    await screen.findByText("architecture_spec.pdf");

    fireEvent.click(screen.getByRole("button", { name: /^Documents/i }));
    expect(await screen.findByText("Search Across Indexed Documents")).toBeInTheDocument();

    const searchInput = screen.getByPlaceholderText(/Search filenames, topics, clauses/i);
    fireEvent.change(searchInput, { target: { value: "encryption" } });
    fireEvent.submit(searchInput.closest("form"));

    await waitFor(() => {
      expect(api.searchDocuments).toHaveBeenCalledWith("encryption", 8);
    });
    expect(
      await screen.findByText(/All secrets use environment variables and TLS encryption/i)
    ).toBeInTheDocument();
  });

  it("opens RAG settings modal and updates chunk size preset", async () => {
    render(<App />);
    await screen.findByText("architecture_spec.pdf");

    fireEvent.click(screen.getByRole("button", { name: /Settings/i }));
    expect(await screen.findByText("RAG & Retrieval Configuration")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "1000" }));
    fireEvent.click(screen.getByRole("button", { name: "Apply Settings" }));

    expect(await screen.findByText(/Chunk: 1000\/150/i)).toBeInTheDocument();
  });
});
