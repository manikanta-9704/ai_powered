import React, { useRef, useState } from "react";
import { FileUp, Loader2, Sparkles, UploadCloud } from "lucide-react";

export default function UploadZone({
  onUpload,
  isUploading = false,
  uploadProgress = 0,
  maxFileSizeMb = 25,
  compact = false,
  chunkSize,
  chunkOverlap,
}) {
  const fileInputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFiles = (fileList) => {
    const files = Array.from(fileList || []);
    if (!files.length || isUploading) return;
    onUpload(files);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    handleFiles(e.dataTransfer.files);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isDragging) setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  return (
    <div
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      className={`relative rounded-2xl border-2 border-dashed transition-all duration-200 ${
        isDragging
          ? "border-indigo-500 bg-indigo-50/80 scale-[1.01]"
          : "border-slate-200 bg-white hover:border-indigo-300 hover:bg-slate-50/60"
      } ${compact ? "p-4" : "p-6 sm:p-8"}`}
    >
      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept=".pdf,application/pdf"
        className="hidden"
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = "";
        }}
      />

      <div className={`flex ${compact ? "flex-row items-center justify-between gap-4" : "flex-col items-center text-center gap-3"}`}>
        <div className={`flex ${compact ? "items-center gap-3" : "flex-col items-center gap-2"}`}>
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600 border border-indigo-100">
            {isUploading ? (
              <Loader2 className="h-6 w-6 animate-spin" />
            ) : (
              <UploadCloud className="h-6 w-6" />
            )}
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-900">
              {isUploading ? "Uploading & indexing PDFs into FAISS..." : "Drag and drop PDF documents here"}
            </p>
            <p className="text-xs text-slate-500 mt-0.5">
              Multiple PDFs supported (max {maxFileSizeMb} MB each) • Chunking {chunkSize}/{chunkOverlap}
            </p>
          </div>
        </div>

        <button
          type="button"
          disabled={isUploading}
          onClick={() => fileInputRef.current?.click()}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm shadow-indigo-500/20 hover:bg-indigo-700 disabled:opacity-60 disabled:cursor-not-allowed transition"
        >
          <FileUp className="h-4 w-4" />
          <span>{isUploading ? "Processing..." : "Upload PDF"}</span>
        </button>
      </div>

      {isUploading && (
        <div className="mt-4 space-y-1.5">
          <div className="flex items-center justify-between text-[11px] font-medium text-slate-600">
            <span className="flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-indigo-500" />
              {uploadProgress < 100
                ? "Transferring PDF files..."
                : "Extracting pages, splitting chunks & generating SentenceTransformer embeddings..."}
            </span>
            <span>{uploadProgress}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 transition-all duration-300"
              style={{ width: `${Math.max(8, uploadProgress)}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
