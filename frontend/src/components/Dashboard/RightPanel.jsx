export default function RightPanel({ isOpen, onToggle, evidenceData, isLoading, width, onResizeStart }) {
  if (!isOpen) {
    return (
      <div className="w-16 flex-shrink-0 border-l border-[var(--card-border,#1f1f2e)]">
        <button
          onClick={onToggle}
          className="w-full h-12 flex items-center justify-center hover:bg-[var(--card-bg,#14141f)] transition-all duration-200 mt-4"
          aria-label="Open evidence panel"
        >
          <svg className="w-5 h-5 text-[var(--secondary-text,#9ca3af)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
          </svg>
        </button>
      </div>
    );
  }

  const hasEvidence = evidenceData && evidenceData.cards && evidenceData.cards.length > 0;

  return (
    <aside className="flex-shrink-0 border-l border-[var(--card-border,#1f1f2e)] flex flex-col relative" style={{ width: width || 300 }}>
      {/* Panel Header */}
      <div className="flex items-center justify-between px-6 py-4">
        <h2 className="text-base font-medium text-white">Evidence</h2>
        <button
          onClick={onToggle}
          className="p-1.5 rounded-lg hover:bg-[var(--card-bg,#14141f)] transition-all duration-200"
          aria-label="Close evidence panel"
        >
          <svg className="w-4 h-4 text-[var(--secondary-text,#9ca3af)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
          </svg>
        </button>
      </div>

      {/* Confidence Indicator */}
      {isLoading ? (
        <div className="px-6 mb-6">
          <div className="p-5 rounded-2xl bg-[var(--card-bg,#14141f)]/50 border border-[var(--card-border,#1f1f2e)]">
            <div className="flex items-center gap-4">
              {/* Skeleton Circular Progress */}
              <div className="relative w-16 h-16 flex-shrink-0">
                <svg className="w-16 h-16 transform -rotate-90">
                  <circle
                    cx="32"
                    cy="32"
                    r="28"
                    stroke="currentColor"
                    strokeWidth="6"
                    fill="none"
                    className="text-[var(--card-border,#1f1f2e)] animate-pulse-slow"
                  />
                </svg>
              </div>
              {/* Skeleton Text */}
              <div className="flex-1 space-y-2">
                <div className="h-4 bg-[var(--card-border,#1f1f2e)] rounded animate-pulse-slow w-3/4"></div>
                <div className="h-3 bg-[var(--card-border,#1f1f2e)] rounded animate-pulse-slow w-1/2"></div>
              </div>
            </div>
          </div>
        </div>
      ) : hasEvidence && evidenceData.confidence !== undefined ? (
        <div className="px-6 mb-6">
          <div className="p-5 rounded-2xl bg-[var(--card-bg,#14141f)]/50 border border-[var(--card-border,#1f1f2e)]">
            <div className="flex items-center gap-4">
              {/* Circular Progress */}
              <div className="relative w-16 h-16 flex-shrink-0">
                <svg className="w-16 h-16 transform -rotate-90">
                  <circle
                    cx="32"
                    cy="32"
                    r="28"
                    stroke="currentColor"
                    strokeWidth="6"
                    fill="none"
                    className="text-[var(--card-border,#1f1f2e)]"
                  />
                  <circle
                    cx="32"
                    cy="32"
                    r="28"
                    stroke="currentColor"
                    strokeWidth="6"
                    fill="none"
                    strokeDasharray={`${2 * Math.PI * 28}`}
                    strokeDashoffset={`${2 * Math.PI * 28 * (1 - evidenceData.confidence / 100)}`}
                    className="text-pluto-purple transition-all duration-1000"
                    strokeLinecap="round"
                  />
                </svg>
                <div className="absolute inset-0 flex items-center justify-center">
                  <span className="text-sm font-semibold text-white">{evidenceData.confidence}%</span>
                </div>
              </div>

              {/* Text */}
              <div className="flex-1">
                <p className="text-sm font-medium text-white mb-1">
                  {evidenceData.confidence >= 80 ? 'Strong Evidence' : evidenceData.confidence >= 60 ? 'Moderate Evidence' : 'Weak Evidence'}
                </p>
                <p className="text-xs text-[var(--secondary-text,#9ca3af)]">
                  {evidenceData.confidence >= 80 ? 'High confidence in results' : evidenceData.confidence >= 60 ? 'Moderate confidence' : 'Limited confidence'}
                </p>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {/* Evidence Cards */}
      <div className="flex-1 overflow-y-auto px-6 space-y-3">
        <h3 className="text-xs font-medium text-[var(--secondary-text,#9ca3af)] uppercase tracking-wider mb-3">
          Supporting Sources
        </h3>
        
        {isLoading ? (
          /* Loading Skeleton */
          <>
            {[1, 2].map((i) => (
              <div
                key={i}
                className="p-4 rounded-xl bg-[var(--card-bg,#14141f)]/50 border border-[var(--card-border,#1f1f2e)]"
              >
                <div className="flex items-start gap-3 mb-3">
                  <div className="w-5 h-5 bg-[var(--card-border,#1f1f2e)] rounded animate-pulse-slow flex-shrink-0"></div>
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-[var(--card-border,#1f1f2e)] rounded animate-pulse-slow w-3/4"></div>
                    <div className="h-3 bg-[var(--card-border,#1f1f2e)] rounded animate-pulse-slow w-1/2"></div>
                  </div>
                </div>
                <div className="mb-3">
                  <div className="h-3 bg-[var(--card-border,#1f1f2e)] rounded animate-pulse-slow mb-1.5"></div>
                  <div className="h-1.5 bg-[var(--card-border,#1f1f2e)] rounded-full animate-pulse-slow"></div>
                </div>
                <div className="h-3 bg-[var(--card-border,#1f1f2e)] rounded animate-pulse-slow"></div>
              </div>
            ))}
          </>
        ) : !hasEvidence ? (
          /* Empty State */
          <div className="flex items-center justify-center py-12">
            <div className="text-center max-w-xs">
              <div className="mb-4 flex justify-center">
                <svg className="w-12 h-12 text-[var(--secondary-text,#9ca3af)] opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
              <p className="text-sm text-[var(--secondary-text,#9ca3af)] leading-relaxed">
                No evidence available yet. Evidence will appear here after a query is processed.
              </p>
            </div>
          </div>
        ) : (
          /* Evidence Cards with Data */
          evidenceData.cards.map((card) => (
            <div
              key={card.id}
              className="group p-4 rounded-xl bg-[var(--card-bg,#14141f)]/50 hover:bg-[var(--card-bg,#14141f)] border border-[var(--card-border,#1f1f2e)] hover:border-[var(--secondary-text,#9ca3af)]/20 cursor-pointer transition-all duration-200"
            >
              {/* File Info */}
              <div className="flex items-start gap-3 mb-3">
                <svg className="w-5 h-5 text-pluto-purple flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" />
                </svg>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-white font-medium truncate leading-tight">
                    {card.filename}
                  </p>
                  <p className="text-xs text-[var(--secondary-text,#9ca3af)] mt-1">
                    {card.timestamp}
                  </p>
                </div>
              </div>

              {/* Confidence Bar */}
              {card.confidence !== undefined && (
                <div className="mb-3">
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-xs text-[var(--secondary-text,#9ca3af)]">Confidence</span>
                    <span className="text-xs font-medium text-pluto-purple">{card.confidence}%</span>
                  </div>
                  <div className="h-1.5 bg-[var(--card-border,#1f1f2e)] rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-pluto-purple to-pluto-purple-light rounded-full transition-all duration-500"
                      style={{ width: `${card.confidence}%` }}
                    />
                  </div>
                </div>
              )}

              {/* Excerpt */}
              {card.excerpt && (
                <p className="text-xs text-[var(--secondary-text,#9ca3af)] leading-relaxed line-clamp-2">
                  {card.excerpt}
                </p>
              )}
            </div>
          ))
        )}
      </div>

      {/* Footer Summary */}
      {hasEvidence && evidenceData.sources !== undefined && (
        <div className="p-6 border-t border-[var(--card-border,#1f1f2e)]">
          <div className="flex items-center justify-between text-sm">
            <span className="text-[var(--secondary-text,#9ca3af)]">Sources used</span>
            <span className="font-medium text-white">{evidenceData.sources}</span>
          </div>
        </div>
      )}

      {/* Resizer */}
      <div
        className="absolute left-0 top-0 bottom-0 w-2 cursor-ew-resize hover:bg-[var(--card-border,#1f1f2e)]/50 active:bg-[var(--card-border,#1f1f2e)] transition-colors z-10"
        onMouseDown={onResizeStart}
        role="separator"
        aria-label="Resize panel"
        aria-orientation="vertical"
        tabIndex={0}
        role="separator"
        aria-orientation="vertical"
        onKeyDown={(e) => {
          if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
            e.preventDefault();
            if (onResizeStart) {
              onResizeStart(e);
            }
          }
        }}
      />
    </aside>
  );
}
