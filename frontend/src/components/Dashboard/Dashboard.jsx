import React, { useState, useRef, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import '../../styles/Dashboard.css';
import Header from './Header';
import LeftPanel from './LeftPanel';
import CenterPanel from './CenterPanel';
import RightPanel from './RightPanel';
import { uploadSingleFile, uploadBatchFiles } from '../../services/ingestionService';
import { submitQuery } from '../../services/queryService';

export default function Dashboard() {
  const location = useLocation();
  const [leftPanelOpen, setLeftPanelOpen] = useState(true);
  const [rightPanelOpen, setRightPanelOpen] = useState(true);
  const [sources, setSources] = useState([]);
  const [sourcesLoading, setSourcesLoading] = useState(false);
  const [pageName, setPageName] = useState('Untitled Planet');
  const [messages, setMessages] = useState([]);
  const [messagesLoading, setMessagesLoading] = useState(false);
  const [chatHistory, setChatHistory] = useState([]);
  const [currentChatId, setCurrentChatId] = useState(null);
  const [evidenceData, setEvidenceData] = useState(null);
  const [evidenceLoading, setEvidenceLoading] = useState(false);
  const [user, setUser] = useState(null); // Backend will provide user data

  // Upload states for real-time progress
  const [uploadProgress, setUploadProgress] = useState({});
  const [uploadingFiles, setUploadingFiles] = useState(new Set());

  const [leftPanelWidth, setLeftPanelWidth] = useState(260);
  const [rightPanelWidth, setRightPanelWidth] = useState(300);
  const [isResizingLeft, setIsResizingLeft] = useState(false);
  const [isResizingRight, setIsResizingRight] = useState(false);
  const containerRef = useRef(null);
  const [isMobile, setIsMobile] = useState(false);

  // Handle loading planet from navigation state
  useEffect(() => {
    if (location.state?.loadPlanet) {
      const planet = location.state.loadPlanet;
      setPageName(planet.name);
      setMessages(planet.messages || []);
      setCurrentChatId(planet.id);
      // Clear the navigation state
      window.history.replaceState({}, document.title);
    }
  }, [location.state]);

  // Responsive panel handling
  React.useEffect(() => {
    const handleResize = () => {
      const width = window.innerWidth;
      
      if (width < 640) {
        // Small screens: panels closed
        setIsMobile(true);
        setLeftPanelOpen(false);
        setRightPanelOpen(false);
        setLeftPanelWidth(200);
        setRightPanelWidth(250);
      } else if (width < 1024) {
        // Medium screens (tablets): panels open but narrower
        setIsMobile(false);
        setLeftPanelOpen(true);
        setRightPanelOpen(true);
        setLeftPanelWidth(220);
        setRightPanelWidth(260);
      } else {
        // Large screens: panels open with full width
        setIsMobile(false);
        setLeftPanelOpen(true);
        setRightPanelOpen(true);
        setLeftPanelWidth(260);
        setRightPanelWidth(300);
      }
    };

    handleResize(); // Set initial state
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const handleSendMessage = async (message) => {
    // Add user message immediately
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: message,
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, userMessage]);

    // Add loading indicator message
    const loadingMessage = {
      id: Date.now() + 0.5,
      type: 'ai',
      content: 'Processing your query... This may take a few minutes as the AI analyzes your documents.',
      timestamp: new Date(),
      isLoading: true
    };
    setMessages(prev => [...prev, loadingMessage]);

    // Set loading state
    setMessagesLoading(true);
    setEvidenceLoading(true);

    const startTime = Date.now();

    try {
      // Call backend API with extended timeout handling
      const response = await submitQuery(message);
      
      // Debug: Log full API response
      console.log("FULL API RESPONSE:", response);

      const processingTime = ((Date.now() - startTime) / 1000).toFixed(1);

      // FIX 4 & 6: Render ONLY response.answer (stable contract)
      // Backend sends plain text answer - NEVER raw LLM output
      const aiMessage = {
        id: Date.now() + 1,
        type: 'ai',
        content: response.answer || 'No response received',  // FIX 4: Use only 'answer' field
        timestamp: new Date(),
        citations: (response.sources || []).map(source => 
          source.file_name || 'Unknown'
        ),
        processingTime: processingTime
      };
      setMessages(prev => prev.filter(msg => !msg.isLoading).concat(aiMessage));

      // FIX 1.4: Update evidence with per-source confidence (deduplicated at source level)
      // Backend sends 'sources' array (unique filenames) and 'confidence_per_source' object
      const sourcesArray = response.sources || [];
      const confidencePerSource = response.confidence_per_source || {};
      
      // FIX 1.4: Render sources ONCE per file (not per chunk)
      const evidenceCards = sourcesArray.map((filename, index) => {
        // Use per-source confidence from backend
        const confidencePercent = confidencePerSource[filename] || response.confidence || 0;
        
        return {
          id: index,
          filename: filename,
          timestamp: 'Just now',
          confidence: confidencePercent,
          excerpt: '',  // No chunk-level data in frontend
          modality: 'text',  // Infer from extension if needed
          fileType: 'text'
        };
      });

      // Use global confidence from stable response contract
      const globalConfidence = response.confidence ?? 0;

      setEvidenceData({
        confidence: globalConfidence,
        sources: sourcesArray.length,
        cards: evidenceCards,
        conflictsDetected: response.conflicts_detected || false
      });

    } catch (error) {
      console.error('Query failed:', error);

      // Determine error message based on error type
      let errorContent = 'Sorry, I encountered an error processing your query.';
      
      if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        errorContent = 'The query is taking longer than expected. The backend might still be processing. Please try a simpler query or wait a moment and try again.';
      } else if (error.response) {
        errorContent = `Error: ${error.response.data?.detail || error.response.statusText || 'Server error occurred'}`;
      } else if (error.request) {
        errorContent = 'Unable to reach the server. Please ensure the backend is running and try again.';
      }

      // Remove loading message and add error message
      const errorMessage = {
        id: Date.now() + 1,
        type: 'ai',
        content: errorContent,
        timestamp: new Date(),
        isError: true
      };
      setMessages(prev => prev.filter(msg => !msg.isLoading).concat(errorMessage));

      // Clear evidence on error
      setEvidenceData(null);
    } finally {
      setMessagesLoading(false);
      setEvidenceLoading(false);
    }
  };

  const handleFileUpload = async (files) => {
    const fileArray = Array.from(files);

    // Add files to uploading state for progress tracking
    const fileIds = fileArray.map(file => `${file.name}-${Date.now()}`);
    setUploadingFiles(prev => new Set([...prev, ...fileIds]));

    // Initialize progress for each file
    const initialProgress = {};
    fileIds.forEach(id => {
      initialProgress[id] = { status: 'uploading', progress: 0, error: null };
    });
    setUploadProgress(prev => ({ ...prev, ...initialProgress }));

    try {
      if (fileArray.length === 1) {
        // Single file upload
        const file = fileArray[0];
        const fileId = fileIds[0];

        // Update progress to processing
        setUploadProgress(prev => ({
          ...prev,
          [fileId]: { status: 'processing', progress: 50, error: null }
        }));

        const result = await uploadSingleFile(file, {
          chunking_strategy: 'character',
          chunk_size: 1000,
          chunk_overlap: 200
        });

        // Update progress to completed
        setUploadProgress(prev => ({
          ...prev,
          [fileId]: { status: 'completed', progress: 100, error: null }
        }));

        // Add to sources
        const newSource = {
          id: Date.now(),
          name: file.name,
          timestamp: 'Just uploaded',
          type: file.type.includes('pdf') ? 'pdf' : file.type.includes('image') ? 'image' : 'doc',
          status: 'completed',
          chunks: result.stored_chunks || 0,
          modality: result.modality || 'text'
        };
        setSources(prev => [newSource, ...prev]);

      } else {
        // Batch upload
        const results = await uploadBatchFiles(fileArray, {
          chunking_strategy: 'character',
          chunk_size: 1000,
          chunk_overlap: 200
        });

        // Update progress for all files
        fileIds.forEach((fileId, index) => {
          const result = results[index];
          setUploadProgress(prev => ({
            ...prev,
            [fileId]: {
              status: 'completed',
              progress: 100,
              error: null
            }
          }));

          // Add to sources
          const file = fileArray[index];
          const newSource = {
            id: Date.now() + index,
            name: file.name,
            timestamp: 'Just uploaded',
            type: file.type.includes('pdf') ? 'pdf' : file.type.includes('image') ? 'image' : 'doc',
            status: 'completed',
            chunks: result?.stored_chunks || 0,
            modality: result?.modality || 'text'
          };
          setSources(prev => [newSource, ...prev]);
        });
      }

    } catch (error) {
      console.error('Upload failed:', error);

      // Update progress to error for all files
      fileIds.forEach(fileId => {
        setUploadProgress(prev => ({
          ...prev,
          [fileId]: {
            status: 'error',
            progress: 0,
            error: error.message || 'Upload failed'
          }
        }));
      });

    } finally {
      // Remove from uploading state after a delay
      setTimeout(() => {
        setUploadingFiles(prev => {
          const newSet = new Set(prev);
          fileIds.forEach(id => newSet.delete(id));
          return newSet;
        });
      }, 2000);
    }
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
    const screenWidth = window.innerWidth;

    // Responsive resize limits
    let minWidth, maxWidth;
    if (screenWidth < 640) {
      minWidth = 150;
      maxWidth = 250;
    } else if (screenWidth < 1024) {
      minWidth = 180;
      maxWidth = 350;
    } else {
      minWidth = 200;
      maxWidth = 500;
    }

    if (isResizingLeft) {
      const newWidth = Math.max(minWidth, Math.min(maxWidth, e.clientX - containerRect.left));
      setLeftPanelWidth(newWidth);
    } else if (isResizingRight) {
      const newWidth = Math.max(minWidth, Math.min(maxWidth, containerRect.right - e.clientX));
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

  // Chat History Functions
  const saveCurrentChat = () => {
    if (messages.length > 0 && pageName.trim()) {
      const chatSession = {
        id: currentChatId || Date.now(),
        name: pageName,
        messages: [...messages],
        timestamp: new Date(),
        sources: sources.length,
      };

      setChatHistory(prev => {
        const existingIndex = prev.findIndex(chat => chat.id === chatSession.id);
        if (existingIndex >= 0) {
          // Update existing chat
          const updated = [...prev];
          updated[existingIndex] = chatSession;
          return updated;
        } else {
          // Add new chat
          return [chatSession, ...prev];
        }
      });

      setCurrentChatId(chatSession.id);
    }
  };

  const loadChat = (chatId) => {
    const chat = chatHistory.find(c => c.id === chatId);
    if (chat) {
      setPageName(chat.name);
      setMessages(chat.messages);
      setCurrentChatId(chat.id);
    }
  };

  const createNewChat = () => {
    // Save current chat if it has messages
    if (messages.length > 0) {
      saveCurrentChat();
    }

    // Reset to new chat
    setPageName('Untitled Planet');
    setMessages([]);
    setCurrentChatId(null);
    setEvidenceData(null);
  };

  // Auto-save chat when page name changes
  React.useEffect(() => {
    if (messages.length > 0) {
      saveCurrentChat();
    }
  }, [pageName]);

  const handlePageNameChange = (newName) => {
    const oldName = pageName;
    setPageName(newName);

    // Save to planet history if it's not "Untitled Planet" and different from old name
    if (newName.trim() && newName !== 'Untitled Planet' && newName !== oldName) {
      const planetHistory = JSON.parse(localStorage.getItem('planetHistory') || '[]');
      const planetData = {
        id: currentChatId || Date.now(),
        name: newName,
        messages: messages,
        timestamp: new Date().toISOString(),
        sources: sources.length,
      };

      // Remove any existing planet with same name
      const filteredHistory = planetHistory.filter(p => p.name !== newName);
      filteredHistory.unshift(planetData); // Add to beginning

      // Keep only last 20 planets
      const trimmedHistory = filteredHistory.slice(0, 20);

      localStorage.setItem('planetHistory', JSON.stringify(trimmedHistory));
    }
  };

  return (
    <div className="h-screen bg-[var(--bg-color,#000000)] dark:bg-[var(--bg-color,#000000)] transition-colors duration-300 overflow-hidden">
      {/* Fixed Desktop Canvas */}
      <div className="w-full h-full flex flex-col dashboard-container">
        
        {/* Header */}
        <Header user={user} />

        <div ref={containerRef} className="flex-1 flex overflow-hidden relative panel-layout h-full">
          
          {/* Left Panel - Sources */}
          {leftPanelOpen && (
            <>
              <LeftPanel 
                sources={sources}
                onFileUpload={handleFileUpload}
                isLoading={sourcesLoading}
                width={leftPanelWidth}
                uploadProgress={uploadProgress}
                uploadingFiles={uploadingFiles}
                chatHistory={chatHistory}
                onLoadChat={loadChat}
                onNewChat={createNewChat}
                onTogglePanel={() => setLeftPanelOpen(!leftPanelOpen)}
              />
              
              {/* Left Resize Handle */}
              {!isMobile && (
                <div
                  className={`resize-handle ${isResizingLeft ? 'active' : ''}`}
                  onMouseDown={handleMouseDownLeft}
                >
                  <div className="resize-handle-button"></div>
                </div>
              )}
            </>
          )}

          {/* Left Panel Toggle Button - When closed */}
          {!leftPanelOpen && (
            <button
              onClick={() => setLeftPanelOpen(!leftPanelOpen)}
              className="absolute left-2 top-20 z-30 p-2 rounded-r-lg bg-[var(--card-bg,#14141f)] hover:bg-[var(--card-bg,#14141f)]/80 border border-[var(--card-border,#1f1f2e)] transition-all duration-200 shadow-sm"
              aria-label="Toggle sources panel"
            >
              <svg className="w-4 h-4 text-[var(--secondary-text,#9ca3af)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
            </button>
          )}

          {/* Center Panel - Main Workspace */}
          <CenterPanel 
            messages={messages}
            onSendMessage={handleSendMessage}
            leftPanelOpen={leftPanelOpen}
            rightPanelOpen={rightPanelOpen}
            isLoading={messagesLoading}
            pageName={pageName}
            onPageNameChange={handlePageNameChange}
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
                >
                  <div className="resize-handle-button"></div>
                </div>
              )}
              
              <RightPanel 
                evidenceData={evidenceData}
                isLoading={evidenceLoading}
                width={rightPanelWidth}
                onTogglePanel={() => setRightPanelOpen(!rightPanelOpen)}
              />
            </>
          )}

          {/* Right Panel Toggle Button - When closed */}
          {!rightPanelOpen && (
            <button
              onClick={() => setRightPanelOpen(!rightPanelOpen)}
              className="absolute right-2 top-20 z-30 p-2 rounded-l-lg bg-[var(--card-bg,#14141f)] hover:bg-[var(--card-bg,#14141f)]/80 border border-[var(--card-border,#1f1f2e)] transition-all duration-200 shadow-sm"
              aria-label="Toggle analysis panel"
            >
              <svg className="w-4 h-4 text-[var(--secondary-text,#9ca3af)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
          )}

        </div>
      </div>
    </div>
  );
}
