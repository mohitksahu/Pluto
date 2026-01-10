import { useState } from 'react';
import '../../styles/Dashboard.css';
import Header from './Header';
import LeftPanel from './LeftPanel';
import CenterPanel from './CenterPanel';
import RightPanel from './RightPanel';

export default function Dashboard() {
  const [leftPanelOpen, setLeftPanelOpen] = useState(true);
  const [rightPanelOpen, setRightPanelOpen] = useState(true);
  const [sources, setSources] = useState([
    {
      id: 1,
      name: 'Research_Paper_2024.pdf',
      timestamp: '2 hours ago',
      type: 'pdf'
    },
    {
      id: 2,
      name: 'Market_Analysis_Q4.docx',
      timestamp: '5 hours ago',
      type: 'doc'
    },
  ]);
  const [messages, setMessages] = useState([]);
  const [evidenceData, setEvidenceData] = useState({
    confidence: 94,
    sources: 3,
    cards: [
      {
        id: 1,
        filename: 'Research_Paper_2024.pdf',
        timestamp: '2 hours ago',
        confidence: 96,
        excerpt: 'Key findings suggest...'
      },
      {
        id: 2,
        filename: 'Market_Analysis_Q4.docx',
        timestamp: '5 hours ago',
        confidence: 92,
        excerpt: 'The data indicates...'
      },
    ]
  });

  const handleSendMessage = (message) => {
    const newMessage = {
      id: Date.now(),
      type: 'user',
      content: message,
      timestamp: new Date(),
    };
    setMessages([...messages, newMessage]);

    // Simulate AI response
    setTimeout(() => {
      const aiResponse = {
        id: Date.now() + 1,
        type: 'ai',
        content: 'Based on the sources provided, here are the key insights:\n\n• Finding 1: The research indicates significant growth\n• Finding 2: Market trends show positive momentum\n• Finding 3: Data supports the initial hypothesis',
        citations: ['Research_Paper_2024.pdf', 'Market_Analysis_Q4.docx'],
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, aiResponse]);
    }, 1000);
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
    <div className="min-h-screen bg-dark-bg dark:bg-dark-bg transition-colors duration-300">
      {/* Fixed Desktop Canvas */}
      <div className="max-w-desktop mx-auto h-screen flex flex-col">
        
        {/* Header */}
        <Header />

        {/* Main Content Area with 12-column grid */}
        <div className="flex-1 flex overflow-hidden px-8 pb-6">
          
          {/* Left Panel - Sources */}
          <LeftPanel 
            isOpen={leftPanelOpen}
            onToggle={() => setLeftPanelOpen(!leftPanelOpen)}
            sources={sources}
            onFileUpload={handleFileUpload}
          />

          {/* Center Panel - Main Workspace */}
          <CenterPanel 
            messages={messages}
            onSendMessage={handleSendMessage}
            leftPanelOpen={leftPanelOpen}
            rightPanelOpen={rightPanelOpen}
          />

          {/* Right Panel - Evidence */}
          <RightPanel 
            isOpen={rightPanelOpen}
            onToggle={() => setRightPanelOpen(!rightPanelOpen)}
            evidenceData={evidenceData}
          />

        </div>
      </div>
    </div>
  );
}
