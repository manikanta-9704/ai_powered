import React from "react";
import { BookOpenCheck, Cpu, SearchCheck, Sparkles } from "lucide-react";
import UploadZone from "./UploadZone";

const SUGGESTED_PROMPTS = [
  "Summarize the key findings and main recommendations across my documents.",
  "What are the most important metrics, dates, or deadlines mentioned?",
  "Compare the main conclusions or terms across the uploaded PDFs.",
  "List any risks, limitations, or compliance requirements stated in the document.",
];

export default function WelcomeScreen({
  documents,
  onUpload,
  isUploading,
  uploadProgress,
  ragConfig,
  maxFileSizeMb,
  onSelectSuggestedPrompt,
}) {
  const completedCount = documents.filter((d) => d.status === "completed").length;

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6 py-6 sm:py-10 px-4">
      <div className="text-center space-y-2.5">
        <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 border border-indigo-100">
          <Sparkles className="h-3.5 w-3.5" />
          Retrieval-Augmented Generation Workspace
        </div>
        <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
          Ask anything about your PDF documents
        </h2>
        <p className="mx-auto max-w-xl text-sm text-slate-600">
          Upload multi-page PDFs below. DocuMind extracts page text, chunks content with
          LangChain, builds SentenceTransformer embeddings in FAISS, and answers with exact
          page-level citations.
        </p>
      </div>

      <UploadZone
        onUpload={onUpload}
        isUploading={isUploading}
        uploadProgress={uploadProgress}
        maxFileSizeMb={maxFileSizeMb}
        chunkSize={ragConfig.chunkSize}
        chunkOverlap={ragConfig.chunkOverlap}
      />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <BookOpenCheck className="h-5 w-5 text-indigo-600 mb-2" />
          <h3 className="text-xs font-semibold text-slate-900">Page-Grounded Citations</h3>
          <p className="text-[11px] text-slate-500 mt-1">
            Every response links back to exact filenames, page numbers, and similarity scores.
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <SearchCheck className="h-5 w-5 text-emerald-600 mb-2" />
          <h3 className="text-xs font-semibold text-slate-900">FAISS Semantic Retrieval</h3>
          <p className="text-[11px] text-slate-500 mt-1">
            Retrieves top-{ragConfig.topK} chunks using normalized MiniLM embeddings with document filtering.
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <Cpu className="h-5 w-5 text-violet-600 mb-2" />
          <h3 className="text-xs font-semibold text-slate-900">Conversational Memory</h3>
          <p className="text-[11px] text-slate-500 mt-1">
            Understands follow-up questions across persistent SQLite conversation sessions.
          </p>
        </div>
      </div>

      <div className="space-y-2">
        <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
          {completedCount > 0 ? "Try a sample question" : "Sample questions (upload a PDF to start)"}
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          {SUGGESTED_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => onSelectSuggestedPrompt(prompt)}
              className="rounded-xl border border-slate-200 bg-white p-3 text-left text-xs text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/40 transition shadow-sm"
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
