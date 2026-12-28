import api from './apiClient';

/**
 * Upload a single file for ingestion
 * @param {File} file - The file to upload
 * @param {Object} options - Ingestion options
 * @returns {Promise} Upload result
 */
export const uploadSingleFile = async (file, options = {}) => {
  const formData = new FormData();
  formData.append('file', file);
  
  // Add optional parameters
  if (options.chunking_strategy) {
    formData.append('chunking_strategy', options.chunking_strategy);
  }
  if (options.chunk_size) {
    formData.append('chunk_size', options.chunk_size);
  }
  if (options.chunk_overlap) {
    formData.append('chunk_overlap', options.chunk_overlap);
  }

  try {
    const response = await api.post('/ingest/file', formData);
    return response.data;
  } catch (error) {
    console.error('File upload failed:', error.response?.status);
    throw error;
  }
};

/**
 * Upload multiple files for batch ingestion
 * @param {File[]} files - Array of files to upload
 * @param {Object} options - Ingestion options
 * @returns {Promise} Upload results
 */
export const uploadBatchFiles = async (files, options = {}) => {
  const formData = new FormData();
  
  files.forEach(file => {
    formData.append('files', file);
  });
  
  // Add optional parameters
  if (options.chunking_strategy) {
    formData.append('chunking_strategy', options.chunking_strategy);
  }
  if (options.chunk_size) {
    formData.append('chunk_size', options.chunk_size);
  }
  if (options.chunk_overlap) {
    formData.append('chunk_overlap', options.chunk_overlap);
  }

  try {
    const response = await api.post('/ingest/batch', formData);
    return response.data;
  } catch (error) {
    console.error('Batch upload failed:', error.response?.status);
    throw error;
  }
};

export async function listFiles() {
  const { data } = await api.get('/files');
  return Array.isArray(data) ? data : [];
}

/**
 * Get ingestion status
 * @returns {Promise} Ingestion status
 */
export const getIngestionStatus = async (taskId) => {
  try {
    if (!taskId) {
      const files = await listFiles();
      return files.map(file => ({ filename: file.name, status: 'completed' }));
    }
    const response = await api.get(`/ingest/status/${encodeURIComponent(taskId)}`);
    return response.data;
  } catch (error) {
    console.error('Failed to get ingestion status:', error.response?.status);
    throw error;
  }
};

export default {
  uploadSingleFile,
  uploadBatchFiles,
  getIngestionStatus
};
