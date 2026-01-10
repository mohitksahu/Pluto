import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import EvidencePanel from '../components/evidence/EvidencePanel';
import GeneratedResponse from '../components/response/GeneratedResponse';
import { queryApi } from '../services/api';

function Results() {
  const location = useLocation();
  const { query, modalities } = location.state || {};
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (query) {
      handleQuery();
    }
  }, [query, modalities]);

  const handleQuery = async () => {
    try {
      const response = await queryApi({ query, modalities });
      setResults(response.data);
    } catch (error) {
      console.error('Query failed:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="container mx-auto px-4 py-8 text-center">Loading...</div>;
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-6xl mx-auto space-y-8">
        <h1 className="text-3xl font-bold text-gray-900">Query Results</h1>
        <GeneratedResponse response={results?.response} />
        <EvidencePanel evidence={results?.evidence} />
      </div>
    </div>
  );
}

export default Results;
