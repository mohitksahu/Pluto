import React, { useState, useRef } from 'react';
import '../../styles/Dashboard.css';
import Header from './Header';
import LeftPanel from './LeftPanel';
import CenterPanel from './CenterPanel';
import RightPanel from './RightPanel';

export default function Dashboard() {
  const [leftPanelOpen, setLeftPanelOpen] = useState(true);
  const [rightPanelOpen, setRightPanelOpen] = useState(true);
  const [sources, setSources] = useState([]);
  const [sourcesLoading, setSourcesLoading] = useState(false);
  const [pageName, setPageName] = useState('Untitled page');
  const [messages, setMessages] = useState([]);
  const [messagesLoading, setMessagesLoading] = useState(false);
  const [evidenceData, setEvidenceData] = useState(null);
  const [evidenceLoading, setEvidenceLoading] = useState(false);
  const [user, setUser] = useState(null); // Backend will provide user data

  const [leftPanelWidth, setLeftPanelWidth] = useState(260);
  const [rightPanelWidth, setRightPanelWidth] = useState(300);
  const [isResizingLeft, setIsResizingLeft] = useState(false);
  const [isResizingRight, setIsResizingRight] = useState(false);
  const containerRef = useRef(null);
  const [isMobile, setIsMobile] = useState(false);

  // Responsive panel handling
  React.useEffect(() => {
    const handleResize = () => {
      const mobile = window.innerWidth < 768;
      setIsMobile(mobile);
      if (mobile) {
        setLeftPanelOpen(false);
        setRightPanelOpen(false);
      } else {
        setLeftPanelOpen(true);
        setRightPanelOpen(true);
      }
    };

    handleResize(); // Set initial state
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const handleSendMessage = (message) => {
    const newMessage = {
      id: Date.now(),
      type: 'user',
      content: message,
      timestamp: new Date(),
    };
    setMessages([...messages, newMessage]);
    // Backend will handle AI response
  };

  const handleFileUpload = (files) => {
    const newSources = Array.from(files).map((file, index) => ({
      id: Date.now() + index,
      name: file.name,
      timestamp: 'Just now',
      type: file.type.includes('pdf') ? 'pdf' : 'doc'
    }));
    setSources([...newSources, ...sources]);
  };

  // Resize handlers
  const handleMouseDownLeft = (e) => {
    setIsResizingLeft(true);
    e.preventDefault();
  };

  const handleMouseDownRight = (e) => {
    setIsResizingRight(true);
    e.preventDefault();
  };

  const handleMouseMove = (e) => {
    if (!containerRef.current) return;

    const containerRect = containerRef.current.getBoundingClientRect();

    if (isResizingLeft) {
      const newWidth = Math.max(150, Math.min(500, e.clientX - containerRect.left));
      setLeftPanelWidth(newWidth);
    } else if (isResizingRight) {
      const newWidth = Math.max(150, Math.min(500, containerRect.right - e.clientX));
      setRightPanelWidth(newWidth);
    }
  };

  const handleMouseUp = () => {
    setIsResizingLeft(false);
    setIsResizingRight(false);
  };

  // Add global mouse event listeners when resizing
  React.useEffect(() => {
    if (isResizingLeft || isResizingRight) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = 'col-resize';
      document.body.style.userSelect = 'none';
      document.body.classList.add('resizing');
    } else {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      document.body.classList.remove('resizing');
    }

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      document.body.classList.remove('resizing');
    };
  }, [isResizingLeft, isResizingRight]);

  return (
    <div className="min-h-screen bg-[var(--bg-color,#000000)] dark:bg-[var(--bg-color,#000000)] transition-colors duration-300">
      {/* Fixed Desktop Canvas */}
      <div className="max-w-desktop mx-auto h-screen flex flex-col">
        
        {/* Header */}
        <Header user={user} />

        <div ref={containerRef} className="flex-1 flex overflow-hidden px-4 sm:px-8 pb-6 relative">
          
          {/* Left Toggle Button */}
          <div className="absolute left-0 top-4 z-30">
            <button
              onClick={() => setLeftPanelOpen(!leftPanelOpen)}
              className="p-2 rounded-r-lg bg-[var(--card-bg,#14141f)] hover:bg-[var(--card-bg,#14141f)]/80 border border-[var(--card-border,#1f1f2e)] transition-all duration-200"
              aria-label="Toggle sources panel"
            >
              <svg className="w-4 h-4 text-[var(--secondary-text,#9ca3af)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
          </div>

          {/* Left Panel - Sources */}
          {leftPanelOpen && (
            <>
              <LeftPanel 
                sources={sources}
                onFileUpload={handleFileUpload}
                isLoading={sourcesLoading}
                width={leftPanelWidth}
              />
              
              {/* Left Resize Handle */}
              {!isMobile && (
                <div
                  className={`resize-handle ${isResizingLeft ? 'active' : ''}`}
                  onMouseDown={handleMouseDownLeft}
                ></div>
              )}
            </>
          )}

          {/* Center Panel - Main Workspace */}
          <CenterPanel 
            messages={messages}
            onSendMessage={handleSendMessage}
            leftPanelOpen={leftPanelOpen}
            rightPanelOpen={rightPanelOpen}
            isLoading={messagesLoading}
            pageName={pageName}
            onPageNameChange={setPageName}
            isMobile={isMobile}
          />

          {/* Right Panel - Evidence */}
          {rightPanelOpen && (
            <>
              {/* Right Resize Handle */}
              {!isMobile && (
                <div
                  className={`resize-handle ${isResizingRight ? 'active' : ''}`}
                  onMouseDown={handleMouseDownRight}
                ></div>
              )}
              
              <RightPanel 
                evidenceData={evidenceData}
                isLoading={evidenceLoading}
                width={rightPanelWidth}
              />
            </>
          )}

          {/* Right Toggle Button */}
          <div className="absolute right-0 top-4 z-30">
            <button
              onClick={() => setRightPanelOpen(!rightPanelOpen)}
              className="p-2 rounded-l-lg bg-[var(--card-bg,#14141f)] hover:bg-[var(--card-bg,#14141f)]/80 border border-[var(--card-border,#1f1f2e)] transition-all duration-200"
              aria-label="Toggle evidence panel"
            >
              <svg className="w-4 h-4 text-[var(--secondary-text,#9ca3af)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>

        </div>
      </div>
    </div>
  );
}
