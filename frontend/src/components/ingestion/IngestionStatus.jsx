import { useState, useEffect } from 'react';
import { getIngestionStatus } from '../../services/api';

function IngestionStatus() {
  const [status, setStatus] = useState([]);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const response = await getIngestionStatus();
        setStatus(response.data);
      } catch (error) {
        console.error('Failed to fetch status:', error);
      }
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 5000); // Poll every 5 seconds

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="card">
      <h2 className="text-2xl font-semibold mb-4">Ingestion Status</h2>
      {status.length === 0 ? (
        <p className="text-[var(--secondary-text,#6b7280)]">No recent ingestions.</p>
      ) : (
        <ul className="space-y-2">
          {status.map((item, index) => (
            <li key={index} className="flex justify-between items-center">
              <span>{item.filename}</span>
              <span className={`px-2 py-1 rounded text-sm ${
                item.status === 'completed' ? 'bg-green-100 text-green-800' :
                item.status === 'processing' ? 'bg-yellow-100 text-yellow-800' :
                'bg-red-100 text-red-800'
              }`}>
                {item.status}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default IngestionStatus;
