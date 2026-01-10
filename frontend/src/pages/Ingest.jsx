import FileUploader from '../components/ingestion/FileUploader';
import IngestionStatus from '../components/ingestion/IngestionStatus';

function Ingest() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-gray-900 mb-6">Data Ingestion</h1>
        <div className="space-y-6">
          <FileUploader />
          <IngestionStatus />
        </div>
      </div>
    </div>
  );
}

export default Ingest;
