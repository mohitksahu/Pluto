# Multimodal RAG System - Frontend

A React-based frontend for a robust Multimodal Retrieval-Augmented Generation (RAG) system that handles heterogeneous real-world data including text documents, images, and audio recordings.

## Features

- **File Ingestion**: Upload PDF, DOC, TXT, images (JPG, PNG), and audio files (MP3, WAV)
- **Query Interface**: Submit queries with modality filtering
- **Evidence Display**: View retrieved evidence across modalities with confidence scores
- **Response Generation**: Display evidence-grounded responses with citations, assumptions, and conflict detection
- **Refusal Handling**: Clear display when system refuses to answer due to insufficient evidence

## Tech Stack

- **React 18** with hooks
- **React Router** for navigation
- **Tailwind CSS** for styling with custom components
- **Axios** for API calls
- **Vite** for build tooling

## Project Structure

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

## Styling

Styles are organized in `src/styles/tailwind.css` with:
- Global styles in `@layer base`
- Component styles in `@layer components`
- Utility styles in `@layer utilities`

All styles use Tailwind's `@apply` directive for maintainable CSS.

## API Integration

The frontend communicates with the backend via REST API endpoints:
- `POST /api/v1/ingest` - Upload files
- `GET /api/v1/ingest/status` - Get ingestion status
- `POST /api/v1/query` - Submit queries

## Running the Application

```bash
npm install
npm run dev
```

The application will be available at `http://localhost:5173`.

## Key Components

### FileUploader
Handles multi-file uploads with support for various file types.

### QueryInput & ModalityFilter
Allows users to input queries and select which modalities to search.

### EvidencePanel
Displays retrieved evidence with modality-specific rendering, confidence scores, and source citations.

### GeneratedResponse
Shows the AI-generated response with citations, assumptions, conflict detection, and refusal messages when appropriate.

## Design Principles

- **Evidence-Grounded**: All responses must cite sources and distinguish facts from assumptions
- **Uncertainty Handling**: Clear communication of confidence levels and missing information
- **Conflict Detection**: Display multiple interpretations when sources conflict
- **Failure Tolerance**: Graceful handling when modalities are unavailable
- **Transparency**: Explainable retrieval and reasoning processes