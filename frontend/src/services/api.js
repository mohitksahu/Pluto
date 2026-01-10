import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1'; // Adjust as needed

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const uploadFile = async (formData) => {
  return api.post('/ingest', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
};

export const getIngestionStatus = async () => {
  return api.get('/ingest/status');
};

export const queryApi = async (data) => {
  return api.post('/query', data);
};

export default api;
