const key = 'pluto_session_id';

export function getSessionId() {
  const sid = sessionStorage.getItem(key) || crypto.randomUUID();
  sessionStorage.setItem(key, sid);
  return sid;
}

// Duplicating a tab can copy sessionStorage. Claim the UUID before React
// reads history or makes requests. An ordinary reload keeps the same UUID.
export async function initializeTab() {
  const sid = getSessionId();
  if (!navigator.locks) {
    if (window.opener && performance.getEntriesByType('navigation')[0]?.type === 'navigate') {
      sessionStorage.setItem(key, crypto.randomUUID());
    }
    return;
  }
  await new Promise((resolve, reject) => {
    function claim(id) {
      navigator.locks.request(`pluto:${id}`, { ifAvailable: true }, lock => {
        if (!lock) {
          claim(crypto.randomUUID());
          return;
        }
        sessionStorage.setItem(key, id);
        resolve();
        return new Promise(release => window.addEventListener('pagehide', release, { once: true }));
      }).catch(reject);
    }
    claim(sid);
  });
}
