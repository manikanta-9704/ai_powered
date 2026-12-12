import React, { useEffect, useState } from "react";
import { SlidersHorizontal, X } from "lucide-react";

const CHUNK_PRESETS = [500, 800, 1000];
const OVERLAP_PRESETS = [100, 150, 200];

export default function SettingsModal({
  isOpen,
  onClose,
  ragConfig,
  onSaveConfig,
  serverSettings,
}) {
  const [draft, setDraft] = useState(ragConfig);

  useEffect(() => {
    if (isOpen) setDraft(ragConfig);
  }, [isOpen, ragConfig]);

  if (!isOpen) return null;

  const isInvalidOverlap = draft.chunkOverlap >= draft.chunkSize;

  const handleSave = (e) => {
    e.preventDefault();
    if (isInvalidOverlap) return;
    onSaveConfig(draft);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
      <div className="w-full max-w-lg rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-5 w-5 text-indigo-600" />
            <div>
              <h2 className="text-sm font-bold text-slate-900">RAG & Retrieval Configuration</h2>
              <p className="text-xs text-slate-500">
                Tune text chunking presets, top-K retrieval, and extraction engine
              </p>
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

        <form onSubmit={handleSave} className="p-5 space-y-4">
          {/* Chunk Size */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-700">
              Chunk Size (characters) — Experiment presets: 500, 800, 1000
            </label>
            <div className="flex items-center gap-2">
              {CHUNK_PRESETS.map((size) => (
                <button
                  key={size}
                  type="button"
                  onClick={() => setDraft((prev) => ({ ...prev, chunkSize: size }))}
                  className={`rounded-xl px-3 py-1.5 text-xs font-semibold border transition ${
                    draft.chunkSize === size
                      ? "bg-indigo-600 text-white border-indigo-600"
                      : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  {size}
                </button>
              ))}
              <input
                type="number"
                min={100}
                max={4000}
                value={draft.chunkSize}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, chunkSize: Number(e.target.value) || 800 }))
                }
                className="ml-auto w-24 rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs font-mono text-slate-900"
              />
            </div>
          </div>

          {/* Chunk Overlap */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-700">
              Chunk Overlap (characters) — Experiment presets: 100, 150, 200
            </label>
            <div className="flex items-center gap-2">
              {OVERLAP_PRESETS.map((overlap) => (
                <button
                  key={overlap}
                  type="button"
                  onClick={() => setDraft((prev) => ({ ...prev, chunkOverlap: overlap }))}
                  className={`rounded-xl px-3 py-1.5 text-xs font-semibold border transition ${
                    draft.chunkOverlap === overlap
                      ? "bg-indigo-600 text-white border-indigo-600"
                      : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  {overlap}
                </button>
              ))}
              <input
                type="number"
                min={0}
                max={1000}
                value={draft.chunkOverlap}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, chunkOverlap: Number(e.target.value) || 0 }))
                }
                className="ml-auto w-24 rounded-xl border border-slate-200 px-2.5 py-1.5 text-xs font-mono text-slate-900"
              />
            </div>
            {isInvalidOverlap && (
              <p className="text-[11px] text-red-600">
                Chunk overlap must be strictly less than chunk size.
              </p>
            )}
          </div>

          {/* Top-K & Temperature */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">
                Retrieval Top-K ({draft.topK} chunks)
              </label>
              <input
                type="range"
                min={1}
                max={12}
                value={draft.topK}
                onChange={(e) => setDraft((prev) => ({ ...prev, topK: Number(e.target.value) }))}
                className="w-full accent-indigo-600"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">
                LLM Temperature ({draft.temperature})
              </label>
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={draft.temperature}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, temperature: Number(e.target.value) }))
                }
                className="w-full accent-indigo-600"
              />
            </div>
          </div>

          {/* Extraction Engine */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-700">PDF Extraction Engine</label>
            <select
              value={draft.extractionEngine}
              onChange={(e) =>
                setDraft((prev) => ({ ...prev, extractionEngine: e.target.value }))
              }
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900"
            >
              <option value="auto">Auto Hybrid (PyMuPDF primary + PDFPlumber table/fallback)</option>
              <option value="pymupdf">PyMuPDF (Fast text extraction)</option>
              <option value="pdfplumber">PDFPlumber (Table & layout focused)</option>
            </select>
          </div>

          {/* Read-only Model Summary */}
          {serverSettings && (
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-[11px] text-slate-600 space-y-1">
              <p>
                <span className="font-semibold text-slate-800">Embedding Model:</span>{" "}
                <span className="font-mono">{serverSettings.embedding_model}</span>
              </p>
              <p>
                <span className="font-semibold text-slate-800">LLM Model:</span>{" "}
                <span className="font-mono">{serverSettings.openai_model}</span> (
                {serverSettings.llm_configured ? "API key active" : "API key missing in backend/.env"})
              </p>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isInvalidOverlap}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              Apply Settings
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
