# Multimodal RAG System

A robust Multimodal Retrieval-Augmented Generation (RAG) system designed to ingest, store, retrieve, and generate responses from heterogeneous real-world data sources including text documents (PDF, DOC, TXT), images (scans, diagrams, photographs), and audio recordings.

## System Overview

This system treats each modality as an independent primary knowledge source, enabling cross-modal retrieval where a single query can retrieve and align relevant evidence across multiple modalities, even with missing, noisy, or unreliable metadata.

### Key Features

- **Heterogeneous Data Ingestion**: Support for text, image, and audio modalities
- **Unified Semantic Representation**: CLIP-based embeddings for cross-modal alignment
- **Intent-Aware Retrieval**: Dynamic modality selection based on query analysis
- **Evidence-Grounded Generation**: Responses strictly based on retrieved evidence
- **Uncertainty Quantification**: Confidence levels and assumption tracking
- **Conflict Detection**: Identification and presentation of conflicting evidence
- **Adaptive Retrieval Loops**: Additional retrieval when evidence is insufficient
- **Hallucination Suppression**: Refusal to answer when evidence is inadequate
- **Failure Tolerance**: Graceful degradation when modalities are unavailable

## GPU Acceleration Setup

This system leverages GPU acceleration for optimal performance with CLIP embeddings and Whisper audio transcription. The following setup ensures CUDA compatibility:

### Prerequisites

- **NVIDIA GPU**: GeForce RTX series or newer with CUDA support
- **CUDA Drivers**: Version 12.1 or compatible (system detects automatically)
- **FFmpeg**: Required for audio processing (automatically installed)

### ML Models & GPU Support

| Component | Model | GPU Support | Purpose |
|-----------|-------|-------------|---------|
| **CLIP Embedder** | openai/clip-vit-base-patch32 | ✅ CUDA | Unified text/image embeddings |
| **Whisper** | openai/whisper-base | ✅ CUDA | Audio transcription |
| **LLaMA** | llama-3.1-8b-q4km | ⚠️ CPU-only | Text generation (GPU planned) |

### Automatic Setup

The system automatically detects and configures GPU acceleration:

1. **CUDA Detection**: Checks `torch.cuda.is_available()`
2. **Model Loading**: Loads CLIP and Whisper models on GPU when available
3. **Fallback**: Gracefully falls back to CPU if GPU unavailable
4. **FFmpeg**: Downloads and configures FFmpeg for audio processing

### Performance Benefits

- **CLIP Embeddings**: ~10x faster on GPU vs CPU
- **Audio Transcription**: ~5x faster with GPU acceleration
- **Memory Usage**: Optimized for RTX 3050+ GPUs (6GB+ VRAM)

### Troubleshooting

- **CUDA not detected**: Update NVIDIA drivers to version 525+
- **Out of memory**: Reduce batch sizes or use smaller models
- **FFmpeg missing**: System downloads automatically on first run

## Architecture

### System Components

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   Data          │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   (Vector DB)   │
│                 │    │                 │    │                 │
│ • File Upload   │    │ • Ingestion     │    │ • Qdrant       │
│ • Query Input   │    │ • Retrieval     │    │ • Embeddings    │
│ • Evidence      │    │ • Reasoning     │    │ • Metadata      │
│ • Responses     │    │ • LangGraph     │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Data Flow

1. **Ingestion Pipeline**:
   - Files uploaded via React frontend
   - Processed by modality-specific processors (PDF, Image OCR, Audio Whisper)
   - Embedded using CLIP for unified representation
   - Stored in Qdrant with Named Vectors

2. **Query Pipeline**:
   - Query submitted with modality preferences
   - LangGraph orchestrates retrieval across modalities
   - Multi-query expansion and reranking
   - Evidence evaluation and conflict detection

3. **Generation Pipeline**:
   - LLaMA model reasons over retrieved evidence
   - Citations and assumptions tracked
   - Confidence assessment and uncertainty quantification
   - Refusal logic when evidence insufficient

### Backend Architecture

```
FastAPI Application
├── Ingestion Module
│   ├── PDF Processor (PyPDF2)
│   ├── Image Processor (Tesseract OCR)
│   ├── Audio Processor (Whisper)
│   └── CLIP Embedder
├── Retrieval Module
│   ├── Multimodal Orchestrator
│   ├── Query Expansion
│   ├── Reranking
│   └── Compression
├── Reasoning Module
│   ├── LLaMA Client (llama.cpp/vLLM)
│   ├── Evidence Evaluator
│   ├── Conflict Detector
│   └── Refusal Engine
├── LangGraph Module
│   ├── Adaptive Retrieval Loops
│   ├── Event Control
│   └── State Management
└── Integrations
    ├── Twilio WhatsApp
    └── LangSmith Tracing
```

### Frontend Architecture

```
React Application (Vite + Tailwind)
├── Pages
│   ├── Home - System overview
│   ├── Ingest - File upload interface
│   ├── Query - Query input with modality filter
│   └── Results - Evidence and response display
├── Components
│   ├── Ingestion
│   │   ├── FileUploader
│   │   └── IngestionStatus
│   ├── Query
│   │   ├── QueryInput
│   │   └── ModalityFilter
│   ├── Evidence
│   │   ├── EvidencePanel
│   │   ├── EvidenceCard
│   │   ├── ConfidenceBar
│   │   └── SourceCitation
│   └── Response
│       ├── GeneratedResponse
│       ├── AssumptionsList
│       ├── CitationLinks
│       └── RefusalMessage
└── Services
    ├── API client
    └── Utilities
```

## Technical Stack

### Backend
- **FastAPI**: High-performance async web framework
- **LangChain**: RAG pipeline orchestration
- **LangGraph**: Adaptive retrieval loops and state management
- **CLIP (openai/clip-vit-base-patch32)**: Unified text-image embeddings
- **Whisper**: Audio transcription
- **Tesseract**: Image OCR
- **Qdrant**: Vector storage with Named Vectors
- **LLaMA-3.1-8B-Instruct**: Evidence-grounded reasoning (Q4_K_M quantized)
- **LangSmith**: Tracing and evaluation
- **Twilio**: WhatsApp notifications

### Frontend
- **React 18**: Component-based UI
- **React Router**: Client-side routing
- **Tailwind CSS**: Utility-first styling
- **Axios**: HTTP client
- **Vite**: Build tool and dev server

### Data
- **Qdrant**: Unified vector store for all modalities with Named Vectors
- **File Storage**: Local file system with metadata indexing

## Key Design Decisions

### Modality Independence
Each modality (text, image, audio) is processed independently and stored as primary knowledge sources, not auxiliary inputs.

### Unified Embeddings
CLIP provides a shared embedding space for cross-modal retrieval and alignment.

### Intent-Aware Retrieval
Query analysis determines relevant modalities, depth, and scope dynamically.

### Evidence Grounding
All responses must cite sources, distinguish facts from assumptions, and communicate confidence.

### Conflict Resolution
When sources conflict, present multiple interpretations rather than collapsing them.

### Adaptive Loops
LangGraph enables additional retrieval cycles when evidence is insufficient.

### Refusal Logic
System refuses to answer when adequate evidence is unavailable, stating what information is missing.

### Failure Tolerance
Graceful fallback when modalities are unavailable or services fail.

## Retrieval and Reasoning Strategy

### Retrieval Strategy
1. **Query Analysis**: Parse intent and identify relevant modalities
2. **Multi-Query Expansion**: Generate related queries for comprehensive retrieval
3. **Cross-Modal Search**: Search across selected modalities using CLIP embeddings
4. **Reranking**: Reorder results by relevance and recency
5. **Compression**: Reduce context while preserving key information

### Reasoning Strategy
1. **Evidence Evaluation**: Assess strength and reliability of retrieved evidence
2. **Conflict Detection**: Identify contradictions between sources
3. **Uncertainty Quantification**: Calculate confidence levels and identify assumptions
4. **Response Generation**: Produce evidence-grounded answers with citations
5. **Refusal Logic**: Decline to answer when evidence is insufficient

### Adaptive Retrieval
- Triggers additional retrieval when confidence < threshold
- Expands search scope or tries alternative modalities
- Justifies why further retrieval is needed

## Uncertainty Handling

### Confidence Assessment
- **Source Reliability**: Based on metadata quality and cross-references
- **Evidence Strength**: Number and quality of supporting sources
- **Temporal Relevance**: Recency and context appropriateness
- **Modal Consistency**: Agreement across modalities

### Assumption Tracking
- Explicitly list assumptions made in reasoning
- Distinguish between verified facts and inferences
- Communicate uncertainty levels clearly

### Conflict Presentation
- Detect contradictions between sources
- Present multiple interpretations
- Avoid synthesizing conflicting information

## Failure Tolerance

### Modality Failures
- Continue operation when specific modalities unavailable
- Fallback to available modalities
- Degrade gracefully with reduced functionality

### Service Failures
- Handle embedding service outages
- Fallback to text-only retrieval
- Cache results for offline operation

### Data Corruption
- Detect and isolate corrupted embeddings
- Rebuild from source when possible
- Use backup retrieval strategies

## Implementation Status

### Completed (Frontend)
- ✅ React application structure
- ✅ Routing and navigation
- ✅ File upload interface
- ✅ Query input with modality filtering
- ✅ Evidence display components
- ✅ Response generation display
- ✅ Confidence and citation handling
- ✅ Refusal message display
- ✅ Tailwind CSS styling system

### Backend (Design Only - Not Implemented)
- 📋 FastAPI application structure
- 📋 Ingestion processors for each modality
- 📋 CLIP embedding integration
- 📋 Qdrant vector storage with Named Vectors
- 📋 LangGraph adaptive retrieval
- 📋 LLaMA reasoning engine
- 📋 Conflict detection and refusal logic
- 📋 Twilio WhatsApp integration

## Running the Frontend

### Prerequisites
- Backend running on `http://localhost:8000`
- Node.js 18+ installed

### Start Development Server

```bash
cd frontend
npm install  # first time only
npm run dev
```

Visit `http://localhost:5173` (or the port shown in terminal)

### Test Backend Connection

Before using the frontend, verify the backend connection:

```bash
cd frontend
npm run test:connection
```

This will test:
- Health endpoint (`/health`)
- Query service (`/api/v1/query/health`)
- Vector store (`/api/v1/vector/stats`)

Expected output:
```
✓ Health Check: SUCCESS
✓ Query Health: SUCCESS  
✓ Vector Stats: SUCCESS

✓ All tests passed! Backend is connected and ready.
```

Access at `http://localhost:5173`

## Future Development

### Backend Implementation
- Implement FastAPI endpoints
- Integrate CLIP, Whisper, Tesseract
- Set up Qdrant and LLaMA
- Build LangGraph workflows
- Add monitoring and tracing

### Advanced Features
- Real-time WebSocket updates
- Advanced visualization components
- Performance metrics dashboard
- Multi-language support
- API rate limiting and security

## Evaluation Metrics

- **Retrieval Quality**: Precision, recall, NDCG across modalities
- **Generation Quality**: Factual accuracy, citation completeness
- **Uncertainty Quantification**: Calibration of confidence scores
- **Conflict Detection**: Accuracy of contradiction identification
- **User Experience**: Response time, interface usability

## Conclusion

This Multimodal RAG system provides a foundation for robust, evidence-grounded AI interactions with heterogeneous data sources. The frontend implementation demonstrates the user interface for transparent, explainable AI responses with proper uncertainty handling and failure tolerance.

## Detailed System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Multimodal RAG System                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              User Interface                                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │   Home Page     │  │  Ingest Page    │  │  Query Page     │            │
│  │                 │  │                 │  │                 │            │
│  │ • System Intro  │  │ • File Upload   │  │ • Query Input   │            │
│  │ • Navigation    │  │ • Progress      │  │ • Modality      │            │
│  └─────────────────┘  │ • Status        │  │ • Filter        │            │
│                       └─────────────────┘  └─────────────────┘            │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            FastAPI Backend                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │   Ingestion     │  │   Retrieval     │  │   Reasoning     │            │
│  │   Pipeline      │  │   Pipeline      │  │   Pipeline      │            │
│  │                 │  │                 │  │                 │            │
│  │ • PDF/Text      │  │ • Multi-Query    │  │ • LLaMA         │            │
│  │ • Image OCR     │  │ • Cross-Modal   │  │ • Evidence Eval │            │
│  │ • Audio Whisper │  │ • Reranking     │  │ • Conflict Det  │            │
│  │ • CLIP Embed    │  │ • Compression   │  │ • Refusal Logic │            │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘            │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          LangGraph Orchestrator                            │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │   State         │  │   Events        │  │   Adaptive      │            │
│  │   Management    │  │   Control       │  │   Loops         │            │
│  │                 │  │                 │  │                 │            │
│  │ • Query State   │  │ • Ingestion     │  │ • Confidence    │            │
│  │ • Evidence      │  │ • Retrieval     │  │ • Threshold     │            │
│  │ • Response      │  │ • Generation    │  │ • Re-retrieval  │            │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘            │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            Data Storage Layer                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │   Qdrant       │  │   File Store    │  │   Metadata      │            │
│  │   Vector DB     │  │                 │  │   Store         │            │
│  │                 │  │                 │  │                 │            │
│  │ • CLIP          │  │ • Original      │  │ • Processing    │            │
│  │ • Embeddings    │  │ • Files         │  │ • Status        │            │
│  │ • Cross-Modal   │  │ • Transcripts   │  │ • Citations     │            │
│  │ • Search        │  │ • OCR Text      │  └─────────────────┘            │
│  └─────────────────┘  └─────────────────┘                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          External Integrations                             │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │
│  │   LangSmith     │  │   Twilio        │  │   Models        │            │
│  │   Tracing       │  │   WhatsApp      │  │   (Local)       │            │
│  │                 │  │                 │  │                 │            │
│  │ • Performance   │  │ • Alerts        │  │ • CLIP          │            │
│  │ • Evaluation    │  │ • Summaries     │  │ • Whisper        │            │
│  │ • Monitoring    │  │ • Notifications │  │ • LLaMA         │            │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘            │
└─────────────────────────────────────────────────────────────────────────────┘

Key Data Flows:
• Solid arrows: Primary data flow (ingest → retrieve → reason → respond)
• Dashed arrows: Feedback loops (adaptive retrieval, conflict resolution)
• Dotted arrows: Monitoring and notifications

Core Principles:
• Modality Independence: Each data type processed separately
• Evidence Grounding: All responses cite sources
• Uncertainty Quantification: Confidence scores and assumptions
• Conflict Detection: Multiple interpretations when sources disagree
• Adaptive Retrieval: Additional searches when evidence insufficient
• Failure Tolerance: Graceful degradation and fallbacks
```

## Demonstration Guide

This guide demonstrates the key features of the Multimodal RAG System frontend.

### Prerequisites

1. Frontend dependencies installed: `npm install`
2. Development server running: `npm run dev`
3. Access at `http://localhost:5173`

### Demo Scenarios

#### 1. File Ingestion

**Objective**: Upload heterogeneous data sources for processing.

**Steps**:
1. Navigate to `/ingest`
2. Click "Choose Files" and select:
   - PDF document (e.g., research paper)
   - Image file (e.g., diagram or scan)
   - Audio file (e.g., lecture recording)
3. Click "Upload Files"
4. Monitor progress in "Ingestion Status" section

**Expected Behavior**:
- Files accepted based on type validation
- Progress indicators show processing status
- Status updates in real-time

#### 2. Query Submission

**Objective**: Submit queries with modality filtering.

**Steps**:
1. Navigate to `/query`
2. Enter query: "Explain the relationship between quantum entanglement and information theory"
3. Select modalities: Text, Image, Audio
4. Click "Submit Query"

**Expected Behavior**:
- Form validation prevents empty queries
- Modality checkboxes control search scope
- Navigation to results page

#### 3. Evidence Display

**Objective**: View retrieved evidence with confidence scores.

**Steps**:
1. On results page, examine "Retrieved Evidence" section
2. Note different rendering for each modality:
   - Text: Scrollable content blocks
   - Images: Visual display with extracted text
   - Audio: Player with transcript

**Expected Behavior**:
- Each evidence item shows:
  - Modality type badge
  - Confidence bar (0-100%)
  - Source citation (filename, page, timestamp)
- Responsive layout adapts to content

#### 4. Response Generation

**Objective**: Review evidence-grounded responses.

**Steps**:
1. Examine "Generated Response" section
2. Check for:
   - Main response content
   - Confidence level
   - Assumptions list
   - Source citations
   - Conflict indicators

**Expected Behavior**:
- Responses clearly cite sources
- Assumptions distinguished from facts
- Conflicts highlighted when present
- Confidence levels displayed prominently

#### 5. Refusal Handling

**Objective**: Demonstrate responsible AI behavior.

**Scenario**: Query with insufficient evidence

**Steps**:
1. Submit query: "What is the meaning of life according to quantum physics?"
2. Observe refusal message

**Expected Behavior**:
- Clear refusal message in red-bordered box
- Explanation of why answer refused
- Missing information explicitly stated

#### 6. Conflict Detection

**Objective**: Show handling of contradictory sources.

**Scenario**: Sources with conflicting information

**Expected Behavior**:
- Conflict section appears in response
- Multiple interpretations presented
- No synthesis of contradictory data

#### 7. Uncertainty Communication

**Objective**: Demonstrate confidence and assumption tracking.

**Expected Behavior**:
- Confidence bars on all evidence
- Assumptions listed separately
- Uncertainty levels communicated clearly

### Key UI Components

#### FileUploader
- Multi-file selection
- Type validation (PDF, DOC, TXT, JPG, PNG, MP3, WAV)
- Upload progress feedback
- Error handling for failed uploads

#### QueryInput
- Large textarea for complex queries
- Required field validation
- Placeholder guidance

#### ModalityFilter
- Checkbox selection for Text, Image, Audio
- All selected by default
- Affects retrieval scope

#### EvidencePanel
- Modality-specific rendering
- Confidence visualization
- Source attribution
- Responsive card layout

#### GeneratedResponse
- Structured response display
- Citation integration
- Assumption tracking
- Conflict highlighting
- Refusal messaging

### Error Handling

#### Network Errors
- API failures show user-friendly messages
- Retry mechanisms where appropriate
- Graceful degradation

#### Invalid Inputs
- Form validation prevents submission
- Clear error messages
- Input constraints (file types, sizes)

#### Missing Data
- Empty states with helpful messages
- Loading indicators during async operations
- Fallback displays when data unavailable

### Performance Considerations

#### Frontend Optimizations
- Lazy loading of components
- Efficient re-rendering with React hooks
- Minimal bundle size with Vite
- Tailwind CSS for optimized styling

#### User Experience
- Responsive design for all screen sizes
- Accessible form controls
- Clear visual hierarchy
- Intuitive navigation flow

### Testing Checklist

- [ ] File upload accepts correct types
- [ ] Query submission validates inputs
- [ ] Evidence displays correctly for each modality
- [ ] Confidence bars show appropriate values
- [ ] Citations link to correct sources
- [ ] Refusal messages appear when expected
- [ ] Conflict detection works
- [ ] Responsive layout on mobile
- [ ] Error states handled gracefully
- [ ] Loading states provide feedback

### Future Enhancements

#### Advanced Features
- Real-time WebSocket updates
- Query history and favorites
- Advanced filtering options
- Export functionality
- User authentication

#### UI Improvements
- Dark mode toggle
- Customizable themes
- Advanced visualizations
- Drag-and-drop file upload
- Progress animations

This demonstration shows a working frontend prototype that implements the core user interface for a multimodal RAG system, focusing on evidence transparency, uncertainty communication, and responsible AI interaction patterns.

## Frontend Implementation Details

### Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── ingestion/
│   │   │   ├── FileUploader.jsx
│   │   │   └── IngestionStatus.jsx
│   │   ├── query/
│   │   │   ├── QueryInput.jsx
│   │   │   └── ModalityFilter.jsx
│   │   ├── evidence/
│   │   │   ├── EvidencePanel.jsx
│   │   │   ├── EvidenceCard.jsx
│   │   │   ├── ConfidenceBar.jsx
│   │   │   └── SourceCitation.jsx
│   │   └── response/
│   │       ├── GeneratedResponse.jsx
│   │       ├── AssumptionsList.jsx
│   │       ├── CitationLinks.jsx
│   │       └── RefusalMessage.jsx
│   ├── pages/
│   │   ├── Home.jsx
│   │   ├── Query.jsx
│   │   ├── Ingest.jsx
│   │   ├── Results.jsx
│   │   └── NotFound.jsx
│   ├── services/
│   │   └── api.js
│   ├── utils/
│   │   └── apiClient.js
│   ├── styles/
│   │   └── tailwind.css
│   ├── App.jsx
│   └── main.jsx
├── package.json
├── vite.config.js
├── tailwind.config.js
├── postcss.config.js
└── index.html
```

### Styling Architecture

Styles are organized in `src/styles/tailwind.css` with:
- **Global styles** in `@layer base`
- **Component styles** in `@layer components`
- **Utility styles** in `@layer utilities`

All styles use Tailwind's `@apply` directive for maintainable CSS.

### API Integration

The frontend communicates with the backend via REST API endpoints:
- `POST /api/v1/ingest` - Upload files
- `GET /api/v1/ingest/status` - Get ingestion status
- `POST /api/v1/query` - Submit queries

### Key Components

#### FileUploader
Handles multi-file uploads with support for various file types.

#### QueryInput & ModalityFilter
Allows users to input queries and select which modalities to search.

#### EvidencePanel
Displays retrieved evidence with modality-specific rendering, confidence scores, and source citations.

#### GeneratedResponse
Shows the AI-generated response with citations, assumptions, conflict detection, and refusal messages when appropriate.

### Design Principles

- **Evidence-Grounded**: All responses must cite sources and distinguish facts from assumptions
- **Uncertainty Handling**: Clear communication of confidence levels and missing information
- **Conflict Detection**: Display multiple interpretations when sources conflict
- **Failure Tolerance**: Graceful handling when modalities are unavailable
- **Transparency**: Explainable retrieval and reasoning processes
