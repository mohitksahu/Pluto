import { useState, useRef, useEffect } from 'react';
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

  // Resize state
  const [leftPanelWidth, setLeftPanelWidth] = useState(260);
  const [rightPanelWidth, setRightPanelWidth] = useState(260);
  const [isResizingLeft, setIsResizingLeft] = useState(false);
  const [isResizingRight, setIsResizingRight] = useState(false);
  const containerRef = useRef(null);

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

  const removeSource = (id) => {
    setSources(sources.filter(source => source.id !== id));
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
  useEffect(() => {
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

        {/* Main Content Area with 12-column grid */}
        <div ref={containerRef} className="flex-1 flex overflow-hidden px-8 pb-6 relative">
          
          {/* Left Panel - Sources */}
          {leftPanelOpen && (
            <>
              <LeftPanel 
                isOpen={leftPanelOpen}
                onToggle={() => setLeftPanelOpen(!leftPanelOpen)}
                sources={sources}
                onFileUpload={handleFileUpload}
                onRemoveSource={removeSource}
                isLoading={sourcesLoading}
                width={leftPanelWidth}
              />
              
              {/* Left Resize Handle */}
              <div
                className={`resize-handle ${isResizingLeft ? 'active' : ''}`}
                onMouseDown={handleMouseDownLeft}
              ></div>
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
          />

          {/* Right Panel - Evidence */}
          {rightPanelOpen && (
            <>
              {/* Right Resize Handle */}
              <div
                className={`resize-handle ${isResizingRight ? 'active' : ''}`}
                onMouseDown={handleMouseDownRight}
              ></div>
              
              <RightPanel 
                isOpen={rightPanelOpen}
                onToggle={() => setRightPanelOpen(!rightPanelOpen)}
                evidenceData={evidenceData}
                isLoading={evidenceLoading}
                width={rightPanelWidth}
              />
            </>
          )}

        </div>
      </div>
    </div>
  );
}
