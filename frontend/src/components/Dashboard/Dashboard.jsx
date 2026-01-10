import { useState, useRef } from 'react';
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
  const [leftWidth, setLeftWidth] = useState(260);
  const [rightWidth, setRightWidth] = useState(300);
  const containerRef = useRef(null);

  const handleLeftResizeStart = (e) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = leftWidth;

    const handleMouseMove = (e) => {
      const newWidth = Math.max(200, Math.min(400, startWidth + (e.clientX - startX)));
      setLeftWidth(newWidth);
    };

    const handleMouseUp = () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
  };

  const handleRightResizeStart = (e) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = rightWidth;

    const handleMouseMove = (e) => {
      const newWidth = Math.max(200, Math.min(400, startWidth - (e.clientX - startX)));
      setRightWidth(newWidth);
    };

    const handleMouseUp = () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
  };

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

  return (
    <div className="min-h-screen bg-[var(--bg-color,#000000)] dark:bg-[var(--bg-color,#000000)] transition-colors duration-300">
      {/* Fixed Desktop Canvas */}
      <div className="max-w-desktop mx-auto h-screen flex flex-col">
        
        {/* Header */}
        <Header user={user} />

        {/* Main Content Area with 12-column grid */}
        <div ref={containerRef} className="flex-1 flex overflow-hidden px-8 pb-6">
          
          {/* Left Panel - Sources */}
          <LeftPanel 
            isOpen={leftPanelOpen}
            onToggle={() => setLeftPanelOpen(!leftPanelOpen)}
            sources={sources}
            onFileUpload={handleFileUpload}
            isLoading={sourcesLoading}
            width={leftWidth}
            onResizeStart={handleLeftResizeStart}
          />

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
          <RightPanel 
            isOpen={rightPanelOpen}
            onToggle={() => setRightPanelOpen(!rightPanelOpen)}
            evidenceData={evidenceData}
            isLoading={evidenceLoading}
            width={rightWidth}
            onResizeStart={handleRightResizeStart}
          />

        </div>
      </div>
    </div>
  );
}
