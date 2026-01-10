import { useState, useRef } from 'react';

export default function LeftPanel({ isOpen, onToggle, sources, onFileUpload, isLoading }) {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      onFileUpload(files);
    }
  };

  const handleFileSelect = (e) => {
    const files = e.target.files;
    if (files.length > 0) {
      onFileUpload(files);
    }
  };

  const getFileIcon = (type) => {
    if (type === 'pdf') {
      return (
        <svg className="w-5 h-5 text-red-400" fill="currentColor" viewBox="0 0 20 20">
          <path d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" />
        </svg>
      );
    }
    return (
      <svg className="w-5 h-5 text-blue-400" fill="currentColor" viewBox="0 0 20 20">
        <path fillRule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4zm2 6a1 1 0 011-1h6a1 1 0 110 2H7a1 1 0 01-1-1zm1 3a1 1 0 100 2h6a1 1 0 100-2H7z" clipRule="evenodd" />
      </svg>
    );
  };

  if (!isOpen) {
    return (
      <div className="w-16 flex-shrink-0 border-r border-dark-border dark:border-dark-border">
        <button
          onClick={onToggle}
          className="w-full h-12 flex items-center justify-center hover:bg-dark-surface transition-all duration-200 mt-4"
          aria-label="Open sources panel"
        >
          <svg className="w-5 h-5 text-dark-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        </button>
      </div>
    );
  }

  return (
    <aside className="w-260 flex-shrink-0 border-r border-dark-border dark:border-dark-border flex flex-col">
      {/* Panel Header */}
      <div className="flex items-center justify-between px-6 py-4">
        <h2 className="text-base font-medium text-white">Sources</h2>
        <button
          onClick={onToggle}
          className="p-1.5 rounded-lg hover:bg-dark-surface transition-all duration-200"
          aria-label="Close sources panel"
        >
          <svg className="w-4 h-4 text-dark-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
      </div>

      {/* Upload Area */}
      <div className="px-4 mb-4">
        <input
          ref={fileInputRef}
          type="file"
          multiple
          className="hidden"
          onChange={handleFileSelect}
          accept=".pdf,.doc,.docx,.txt"
        />
        
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`
            border-2 border-dashed rounded-xl p-6 cursor-pointer
            transition-all duration-200
            ${isDragging 
              ? 'border-pluto-purple bg-pluto-purple/5' 
              : 'border-dark-border hover:border-dark-text-muted hover:bg-dark-surface/50'
            }
          `}
        >
          <div className="flex flex-col items-center text-center gap-2">
            <svg className="w-8 h-8 text-dark-text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <div className="text-sm text-dark-text-muted">
              <span className="text-pluto-purple font-medium">Upload files</span>
              <br />or drag and drop
            </div>
          </div>
        </div>
      </div>

      {/* Sources List */}
      <div className="flex-1 overflow-y-auto px-4 space-y-2">
        {isLoading ? (
          /* Loading Skeleton */
          <>
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="p-3 rounded-xl bg-dark-surface/50 border border-dark-border"
              >
                <div className="flex items-start gap-3">
                  <div className="w-5 h-5 bg-dark-border rounded animate-pulse-slow flex-shrink-0"></div>
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-dark-border rounded animate-pulse-slow w-3/4"></div>
                    <div className="h-3 bg-dark-border rounded animate-pulse-slow w-1/2"></div>
                  </div>
                </div>
              </div>
            ))}
          </>
        ) : sources.length === 0 ? (
          /* Empty State */
          <div className="flex items-center justify-center py-12">
            <div className="text-center max-w-xs px-4">
              <div className="mb-4 flex justify-center">
                <svg className="w-12 h-12 text-dark-text-muted opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                </svg>
              </div>
              <p className="text-sm text-dark-text-muted leading-relaxed">
                No sources added yet. Uploaded documents will appear here.
              </p>
            </div>
          </div>
        ) : (
          /* Source Cards with Data */
          sources.map((source) => (
            <div
              key={source.id}
              className="group p-3 rounded-xl bg-dark-surface/50 hover:bg-dark-surface border border-dark-border hover:border-dark-text-muted/20 cursor-pointer transition-all duration-200 hover:shadow-lg"
            >
              <div className="flex items-start gap-3">
                {getFileIcon(source.type)}
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-white font-medium truncate leading-tight">
                    {source.name}
                  </p>
                  {source.timestamp && (
                    <p className="text-xs text-dark-text-muted mt-1">
                      {source.timestamp}
                    </p>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </aside>
  );
}
