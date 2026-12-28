import api from './apiClient';
import { getSessionId } from './tabSession';

export { getSessionId };

const historyKey = () => `planetHistory:${getSessionId()}`;
const activeKey = () => `activePlanetId:${getSessionId()}`;
export const getAllPlanets = () => JSON.parse(sessionStorage.getItem(historyKey()) || '[]');
export const savePlanets = planets =>
  sessionStorage.setItem(historyKey(), JSON.stringify(planets.slice(0, 20)));

export const getActivePlanet = () =>
  getAllPlanets().find(p => String(p.id) === sessionStorage.getItem(activeKey()));

export const setActivePlanet = id => sessionStorage.setItem(activeKey(), id);

export function switchToPlanet(id) {
  const planet = getAllPlanets().find(p => p.id === id);
  if (planet) setActivePlanet(id);
  return planet;
}

export function createNewPlanet(name = 'Untitled Planet') {
  const planet = { id: crypto.randomUUID(), name, messages: [], timestamp: new Date().toISOString(), sources: 0 };
  savePlanets([planet, ...getAllPlanets()]);
  setActivePlanet(planet.id);
  return planet;
}

export function updatePlanet(id, updates) {
  savePlanets(getAllPlanets().map(p => p.id === id
    ? { ...p, ...updates, timestamp: new Date().toISOString() }
    : p));
}

export const getSessionInfo = async () => (await api.get('/session/info')).data;

export async function clearSession(clearDocuments = true, clearChatHistory = true) {
  const response = await api.delete('/session/clear', {
    params: { clear_documents: clearDocuments, clear_chat_history: clearChatHistory }
  });
  savePlanets(getAllPlanets().map(p => ({
    ...p,
    messages: clearChatHistory ? [] : p.messages,
    sources: clearDocuments ? 0 : p.sources
  })));
  return response.data;
}

// Multiple planets share one tab session. Removing a local conversation
// must never clear the tab's other documents or change its session ID.
export function deletePlanet(id) {
  savePlanets(getAllPlanets().filter(p => p.id !== id));
  if (sessionStorage.getItem(activeKey()) === String(id)) sessionStorage.removeItem(activeKey());
}

export const renamePlanet = (id, name) => updatePlanet(id, { name });
