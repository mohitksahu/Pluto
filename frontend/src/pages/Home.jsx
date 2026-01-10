import { useEffect, useRef } from "react";
import PillNav from "../components/common/PillNav";
import ThemeToggle from "../components/common/ThemeToggle";
import GradientText from "../components/GradientText";
import "../styles/Home.css";

export default function Home() {
  const sectionsRef = useRef([]);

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

  return (
    <div className="pluto-page">
      <ThemeToggle />
      {/* NAVBAR */}
      <PillNav
        logo=""
        logoAlt="PLUTO Logo"
        items={[
          { label: 'Login', href: '/login' },
          { label: 'Signup', href: '/signup' },
          { label: 'About', href: '/about' }
        ]}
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
          <button className="primary-btn">Try PLUTO</button>
          <button className="secondary-btn">Learn more</button>
        </div>
      </section>

      {/* PREVIEW SECTION */}
      <section className="pluto-preview fade-in" ref={addToRefs}>
        <div className="preview-window">
          <div className="preview-header">PLUTO · Workspace</div>

          <div className="preview-body">
            <div className="preview-chat">
              <div className="chat-line user">
                <strong>User:</strong> Summarize the key findings
              </div>
              <div className="chat-line ai">
                <strong>PLUTO:</strong> The document highlights three
                outcomes supported by cited evidence.
              </div>
            </div>

            <div className="preview-docs">
              <div className="doc-card">Research_Paper.pdf</div>
              <div className="doc-card">Market_Report.docx</div>
            </div>
          </div>
        </div>
      </section>

      {/* FEATURES */}
      <section className="pluto-features fade-in" ref={addToRefs}>
        <div className="feature-card">
          <h3>Evidence-First AI</h3>
          <p>Every answer is traceable back to its source.</p>
        </div>

        <div className="feature-card">
          <h3>Multi-Document Reasoning</h3>
          <p>Understand complex document sets instantly.</p>
        </div>

        <div className="feature-card">
          <h3>Private by Design</h3>
          <p>Your data remains secure and isolated.</p>
        </div>
      </section>

      {/* RAG ARCHITECTURE OVERVIEW */}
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
            <div className="video-placeholder">PLUTO in Action</div>
          </div>
          <p className="video-caption">Watch real-time grounded reasoning as PLUTO analyzes documents and provides evidence-backed insights.</p>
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
        </div>
      </section>

      {/* FINAL CTA */}
      <section className="final-cta fade-in" ref={addToRefs}>
        <h2>Start with Evidence</h2>
        <p>Experience the power of grounded AI reasoning.</p>
        <button className="cta-button">Get Started with PLUTO</button>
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
      </section>

      {/* FOOTER */}
      <footer className="pluto-footer">
        © 2026 PLUTO · Truth needs evidence · All rights reserved
      </footer>
    </div>
  );
}
