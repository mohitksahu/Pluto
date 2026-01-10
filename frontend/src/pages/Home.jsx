import { Link } from 'react-router-dom';

function Home() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="text-center">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          Multimodal RAG System
        </h1>
        <p className="text-xl text-gray-600 mb-8">
          Ingest, retrieve, and reason over heterogeneous data sources
        </p>
        <div className="grid md:grid-cols-2 gap-6 max-w-4xl mx-auto">
          <div className="card">
            <h2 className="text-2xl font-semibold mb-4">Data Ingestion</h2>
            <p className="text-gray-600 mb-4">
              Upload text documents, images, and audio files for processing and storage.
            </p>
            <Link to="/ingest" className="btn-primary inline-block">
              Start Ingesting
            </Link>
          </div>
          <div className="card">
            <h2 className="text-2xl font-semibold mb-4">Query System</h2>
            <p className="text-gray-600 mb-4">
              Ask questions and get evidence-grounded responses across all modalities.
            </p>
            <Link to="/query" className="btn-primary inline-block">
              Start Querying
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Home;
