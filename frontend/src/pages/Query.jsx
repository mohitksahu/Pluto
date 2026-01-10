import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import QueryInput from '../components/query/QueryInput';
import ModalityFilter from '../components/query/ModalityFilter';

function Query() {
  const [query, setQuery] = useState('');
  const [selectedModalities, setSelectedModalities] = useState(['text', 'image', 'audio']);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    // Navigate to results page with query data
    navigate('/results', { state: { query, modalities: selectedModalities } });
  };

  return (
    <div className="min-h-screen bg-[var(--bg-color,#000000)] text-[var(--text-color,#ffffff)] p-4 py-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-[var(--text-color,#ffffff)] mb-6">Query the System</h1>
        <form onSubmit={handleSubmit} className="space-y-6">
          <QueryInput value={query} onChange={setQuery} />
          <ModalityFilter
            selected={selectedModalities}
            onChange={setSelectedModalities}
          />
          <button type="submit" className="btn-primary">
            Submit Query
          </button>
        </form>
      </div>
    </div>
  );
}

export default Query;
