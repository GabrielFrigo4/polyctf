// Trecho do frontend BadgeForge
async function requestBadge(name) {
  const payload = { name, role: 'guest', discount: 0 };
  return fetch('/api/badge', { method: 'POST', body: JSON.stringify(payload) });
}
