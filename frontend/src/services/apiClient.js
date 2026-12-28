import axios from 'axios';
import { getSessionId } from './tabSession';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
const api = axios.create({ baseURL: API_BASE_URL, timeout: 360000 });

api.interceptors.request.use(config => {
  config.headers['X-Session-Id'] = getSessionId();
  return config;
});

export const checkHealth = async () => {
  const url = new URL('/health', new URL(API_BASE_URL, window.location.origin));
  return (await api.get(url.href)).data;
};

export default api;
