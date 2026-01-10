import { useEffect, useRef } from "react";
import { useNavigate, Link, useLocation } from "react-router-dom";
import PillNav from "../components/common/PillNav";
import ThemeToggle from "../components/common/ThemeToggle";
import GradientText from "../components/GradientText";
import SpotlightCard from "../components/SpotlightCard";
import ElectricBorder from "../components/ElectricBorder";
import "../styles/Home.css";

export default function Home() {
  const sectionsRef = useRef([]);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
          }
        });
      },
      { threshold: 0.1 }
    );

    sectionsRef.current.forEach((section) => {
      if (section) observer.observe(section);
    });

    return () => observer.disconnect();
  }, []);

  const addToRefs = (el) => {
    if (el && !sectionsRef.current.includes(el)) {
      sectionsRef.current.push(el);
    }
  };

  // Conditionally add back button for about page
  const navItems = location.pathname === '/about' 
    ? [
        { label: '← back home', href: '/' },
        { label: 'new workspace +', href: '/dashboard' }
      ]
    : [
        { label: 'new workspace +', href: '/dashboard' }
      ];

  return (
    <div className="pluto-page">
      <ThemeToggle />
      {/* NAVBAR */}
      <PillNav
        logo=""
        logoAlt="PLUTO Logo"
        items={navItems}
        activeHref="/"
        className="custom-nav"
        ease="power2.easeOut"
      />

      {/* HERO */}
      <section className="pluto-hero fade-in" ref={addToRefs}>
        <h1>
          <GradientText>PLUTO<span>.</span></GradientText>
        </h1>
        <p className="pluto-tagline">Truth needs evidence</p>

        <p className="pluto-subtitle">
          Analyze documents, ask grounded questions, and generate
          evidence-backed insights — all in one workspace.
        </p>

        <div className="pluto-cta">
          <button className="primary-btn" onClick={() => navigate('/dashboard')}>Try PLUTO</button>
          <button className="secondary-btn" onClick={() => navigate('/about')}>Learn more</button>
        </div>
      </section>

      {/* PREVIEW SECTION */}
      <section className="pluto-preview fade-in" ref={addToRefs}>
        <div className="preview-window">
          <div className="preview-header" >PLUTO · Evidence-Grounded Workspace</div>

          <ElectricBorder
            color="var(--electric-border-color, #6366f1)"
            speed={0.8}
            chaos={0.08}
            borderRadius={16}
          >
            <div className="preview-body">
              <div className="preview-chat">
                <div className="chat-line user">
                  <strong>User:</strong> Identify and summarize key findings from the research data
                </div>
                <div className="chat-line ai">
                  <strong style={{fontWeight: '600'}}>PLUTO:</strong> Analysis corroborates three key outcomes, each supported by verifiable source citations and cross-referenced evidence chains.
                </div>
              </div>

              <div className="preview-docs">
                <div className="doc-card">Evidence: Research_Paper.pdf</div>
                <div className="doc-card">Evidence: Market_Report.docx</div>
              </div>
            </div>
          </ElectricBorder>
        </div>
      </section>

      {/* FEATURES */}
      <section className="pluto-features fade-in" ref={addToRefs}>
        <SpotlightCard>
          <div className="feature-card">
            <h3>Evidence-First Answers</h3>
            <p>
              Each answer is backed by verifiable sources, allowing users to inspect
              and trust every conclusion with complete transparency.
            </p>
          </div>
        </SpotlightCard>

        <SpotlightCard>
          <div className="feature-card">
            <h3>Multi-Source Understanding</h3>
            <p>
              Analyze and reason over multiple documents simultaneously, maintaining
              context and accuracy across complex document sets.
            </p>
          </div>
        </SpotlightCard>

        <SpotlightCard>
          <div className="feature-card">
            <h3>Secure by Design</h3>
            <p>
              Your documents remain private, isolated, and never shared across users
              or sessions. Enterprise-grade security built-in.
            </p>
          </div>
        </SpotlightCard>

        <SpotlightCard>
          <div className="feature-card">
            <h3>Advanced Analytics</h3>
            <p>
              Gain deep insights with automated document analysis, trend detection,
              and intelligent summarization powered by cutting-edge AI.
            </p>
          </div>
        </SpotlightCard>

      </section>

      <section className="rag-architecture fade-in" ref={addToRefs}>
        <h2>RAG Architecture Overview</h2>
        <div className="architecture-diagram">
          <div className="component">
            <h4>Vector Store</h4>
            <p>Stores document embeddings for efficient similarity search.</p>
          </div>
          <div className="arrow">→</div>
          <div className="component">
            <h4>Retriever</h4>
            <p>Fetches relevant chunks based on query embeddings.</p>
          </div>
          <div className="arrow">→</div>
          <div className="component">
            <h4>LLM</h4>
            <p>Generates responses using retrieved context.</p>
          </div>
          <div className="arrow">→</div>
          <div className="component">
            <h4>Evidence Ranking</h4>
            <p>Ranks and cites sources for trustworthy answers.</p>
          </div>
        </div>
      </section>

      {/* WHY EVIDENCE MATTERS */}
      <section className="why-evidence fade-in" ref={addToRefs}>
        <h2>Why Evidence Matters</h2>
        <div className="comparison">
          <div className="column">
            <h3>Generic LLM</h3>
            <p>Provides general knowledge responses that may include hallucinations or outdated information.</p>
          </div>
          <div className="column">
            <h3>Evidence-First RAG</h3>
            <p>Delivers grounded, verifiable answers directly linked to your documents, ensuring truth and relevance.</p>
          </div>
        </div>
      </section>

      {/* VIDEO / MOTION SECTION */}
      <section className="video-section fade-in" ref={addToRefs}>
        <div className="video-container">
          <div className="video-player">
            <svg
              className="pluto-interface-svg"
              viewBox="0 0 1200 675"
              xmlns="http://www.w3.org/2000/svg"
            >
              {/* Background with subtle gradient */}
              <defs>
                <linearGradient id="bgGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" style={{stopColor: '#0f0f0f', stopOpacity: 1}} />
                  <stop offset="100%" style={{stopColor: '#1a1a1a', stopOpacity: 1}} />
                </linearGradient>
                <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">
                  <feDropShadow dx="0" dy="2" stdDeviation="3" floodColor="rgba(0,0,0,0.3)"/>
                </filter>
                <linearGradient id="purpleBar" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" style={{stopColor: '#a855f7', stopOpacity: 1}} />
                  <stop offset="100%" style={{stopColor: '#c084fc', stopOpacity: 1}} />
                </linearGradient>
                <linearGradient id="greenBar" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" style={{stopColor: '#10b981', stopOpacity: 1}} />
                  <stop offset="100%" style={{stopColor: '#34d399', stopOpacity: 1}} />
                </linearGradient>
                <linearGradient id="orangeBar" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" style={{stopColor: '#f59e0b', stopOpacity: 1}} />
                  <stop offset="100%" style={{stopColor: '#fbbf24', stopOpacity: 1}} />
                </linearGradient>
              </defs>

              {/* Main background */}
              <rect width="1200" height="675" fill="url(#bgGradient)" rx="24"/>

              {/* Header */}
              <rect x="0" y="0" width="1200" height="80" fill="rgba(255,255,255,0.02)" rx="24"/>
              <text x="40" y="50" fill="#ffffff" fontSize="20" fontWeight="600" fontFamily="Inter, system-ui, sans-serif">PLUTO · Evidence-Grounded Workspace</text>

              {/* Left Panel - Chat Interface */}
              <rect x="40" y="120" width="520" height="480" fill="rgba(255,255,255,0.03)" rx="16" stroke="rgba(255,255,255,0.1)" strokeWidth="1"/>

              {/* User Query */}
              <text x="60" y="160" fill="#ffffff" fontSize="16" fontWeight="600" fontFamily="Inter, system-ui, sans-serif">User Query</text>
              <text x="60" y="185" fill="#a1a1aa" fontSize="14" fontFamily="Inter, system-ui, sans-serif">Identify and summarize key findings from the research data</text>

              {/* AI Response */}
              <text x="60" y="230" fill="#a855f7" fontSize="16" fontWeight="600" fontFamily="Inter, system-ui, sans-serif">PLUTO Response</text>
              <text x="60" y="255" fill="#ffffff" fontSize="14" fontFamily="Inter, system-ui, sans-serif">Analysis corroborates three key outcomes, each supported by</text>
              <text x="60" y="275" fill="#ffffff" fontSize="14" fontFamily="Inter, system-ui, sans-serif">verifiable source citations and cross-referenced evidence chains.</text>

              {/* Document Buttons with subtle shadows */}
              <rect x="60" y="320" width="280" height="40" fill="rgba(255,255,255,0.05)" rx="8" stroke="rgba(255,255,255,0.2)" strokeWidth="1" filter="url(#shadow)"/>
              <text x="80" y="345" fill="#ffffff" fontSize="13" fontFamily="Inter, system-ui, sans-serif">📄 Research_Paper.pdf</text>

              <rect x="60" y="375" width="280" height="40" fill="rgba(255,255,255,0.05)" rx="8" stroke="rgba(255,255,255,0.2)" strokeWidth="1" filter="url(#shadow)"/>
              <text x="80" y="400" fill="#ffffff" fontSize="13" fontFamily="Inter, system-ui, sans-serif">📄 Market_Report.docx</text>

              {/* Right Panel - Document Analysis */}
              <rect x="600" y="120" width="560" height="480" fill="rgba(255,255,255,0.03)" rx="16" stroke="rgba(255,255,255,0.1)" strokeWidth="1"/>

              <text x="620" y="160" fill="#ffffff" fontSize="18" fontWeight="600" fontFamily="Inter, system-ui, sans-serif">Document Analysis</text>

              {/* Progress Bars with gradients */}
              <rect x="620" y="190" width="300" height="12" fill="rgba(255,255,255,0.1)" rx="6"/>
              <rect x="620" y="190" width="240" height="12" fill="url(#purpleBar)" rx="6"/>
              <text x="935" y="202" fill="#a855f7" fontSize="12" fontWeight="500" fontFamily="Inter, system-ui, sans-serif" textAnchor="end">78%</text>

              <rect x="620" y="220" width="300" height="12" fill="rgba(255,255,255,0.1)" rx="6"/>
              <rect x="620" y="220" width="180" height="12" fill="url(#greenBar)" rx="6"/>
              <text x="935" y="232" fill="#10b981" fontSize="12" fontWeight="500" fontFamily="Inter, system-ui, sans-serif" textAnchor="end">60%</text>

              <rect x="620" y="250" width="300" height="12" fill="rgba(255,255,255,0.1)" rx="6"/>
              <rect x="620" y="250" width="270" height="12" fill="url(#orangeBar)" rx="6"/>
              <text x="935" y="262" fill="#f59e0b" fontSize="12" fontWeight="500" fontFamily="Inter, system-ui, sans-serif" textAnchor="end">90%</text>

              {/* Status Labels */}
              <text x="620" y="295" fill="#a1a1aa" fontSize="13" fontFamily="Inter, system-ui, sans-serif">Vectorizing documents</text>
              <text x="620" y="315" fill="#a1a1aa" fontSize="13" fontFamily="Inter, system-ui, sans-serif">Analyzing evidence chains</text>
              <text x="620" y="335" fill="#a1a1aa" fontSize="13" fontFamily="Inter, system-ui, sans-serif">Generating grounded response</text>

              <defs>
                <marker id="arrowhead" markerWidth="12" markerHeight="8" refX="11" refY="4" orient="auto">
                  <polygon points="0 0, 12 4, 0 8" fill="#ffffff" fillOpacity="0.6"/>
                </marker>
              </defs>
            </svg>
          </div>
          <p className="video-caption">Experience the PLUTO RAG system interface - where documents meet AI-powered evidence-based reasoning.</p>
        </div>
      </section>

      {/* BUILT FOR RESEARCH & DECISION MAKING */}
      <section className="built-for fade-in" ref={addToRefs}>
        <h2>Built for Research & Decision Making</h2>
        <div className="use-cases">
          <div className="use-case">
            <h3>Research</h3>
            <p>Accelerate literature reviews with evidence-traced summaries.</p>
          </div>
          <div className="use-case">
            <h3>Legal Analysis</h3>
            <p>Ensure compliance and accuracy in legal document review.</p>
          </div>
          <div className="use-case">
            <h3>Policy Review</h3>
            <p>Ground policy decisions in comprehensive document analysis.</p>
          </div>
          <div className="use-case">
            <h3>Technical Documentation</h3>
            <p>Navigate complex technical docs with precise, sourced answers.</p>
          </div>
          <div className="use-case">
            <h3>Business Intelligence</h3>
            <p>Extract actionable insights from market reports and financial data.</p>
          </div>
          <div className="use-case">
            <h3>Healthcare Analysis</h3>
            <p>Analyze medical research and patient data with evidence-based accuracy.</p>
          </div>
        </div>
      </section>

      {/* FINAL CTA */}
      <section className="final-cta fade-in" ref={addToRefs}>
        <h2>Start with Evidence</h2>
        <p>Experience the power of grounded AI reasoning.</p>
        <Link to="/about" className="cta-button-link">
          <button className="cta-button">Learn More About PLUTO</button>
        </Link>
      </section>

      {/* PLUTO DECORATIVE */}
      <section className="pluto-decorative">
        <div className="decorative-content">
          <div className="pluto-symbol">P</div>
          <div className="pluto-symbol">L</div>
          <div className="pluto-symbol">U</div>
          <div className="pluto-symbol">T</div>
          <div className="pluto-symbol">O</div>
        </div>
        <p className="decorative-text">Truth needs evidence</p>
        <div className="decorative-subtitle">
          <span>Retrieval-Augmented Generation</span>
          <span>•</span>
          <span>Evidence-Based AI</span>
          <span>•</span>
          <span>Document Intelligence</span>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="pluto-footer">
        © 2026 PLUTO · Truth needs evidence · All rights reserved
      </footer>
    </div>
  );
}
