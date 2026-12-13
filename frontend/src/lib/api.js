import { writable } from 'svelte/store';
import { goto } from '$app/navigation';
import { CURRENCY, PHONE_PREFIX } from './config.js';

const RAW = import.meta.env.VITE_API_URL;
const BASE = (RAW === undefined ? 'http://localhost:8000' : RAW).replace(/\/$/, '');
const KEY = 'nacheb_token';
const read = () => (typeof localStorage !== 'undefined' ? localStorage.getItem(KEY) : null);

const UKEY = 'nacheb_user';
const readUser = () => { try { return JSON.parse(localStorage.getItem(UKEY)); } catch { return null; } };

export const session = writable(read());
export const user = writable(typeof localStorage !== 'undefined' ? readUser() : null);
export const token = {
  get: read,
  set(t, u) { localStorage.setItem(KEY, t); session.set(t); if (u) { localStorage.setItem(UKEY, JSON.stringify(u)); user.set(u); } },
  clear() { localStorage.removeItem(KEY); localStorage.removeItem(UKEY); session.set(null); user.set(null); }
};

async function req(path, { method = 'GET', body, form, urlencoded } = {}) {
  const headers = {};
  if (token.get()) headers.Authorization = `Bearer ${token.get()}`;
  let payload;
  if (form) payload = form;
  else if (urlencoded) { headers['Content-Type'] = 'application/x-www-form-urlencoded'; payload = new URLSearchParams(urlencoded); }
  else if (body !== undefined) { headers['Content-Type'] = 'application/json'; payload = JSON.stringify(body); }
  let res;
  try { res = await fetch(BASE + path, { method, headers, body: payload }); }
  catch { throw new Error("Impossible de joindre le serveur. Vérifiez votre connexion."); }
  if (res.status === 401 && path !== '/api/auth/login') { token.clear(); goto('/login'); throw new Error('Session expirée'); }
  if (!res.ok) {
    let msg = `Erreur ${res.status}`;
    try {
      const d = (await res.json()).detail;
      msg = typeof d === 'string' ? d : Array.isArray(d) ? d.map((e) => `${(e.loc || []).slice(1).join('.')} : ${e.msg}`).join(' ; ') : msg;
    } catch {}
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  get: (p) => req(p),
  post: (p, body) => req(p, { method: 'POST', body: body ?? {} }),
  patch: (p, body) => req(p, { method: 'PATCH', body }),
  del: (p) => req(p, { method: 'DELETE' }),
  upload: (p, form) => req(p, { method: 'POST', form }),
  login: (username, password) => req('/api/auth/login', { method: 'POST', urlencoded: { username, password } })
};

export async function openDoc(id) {
  const w = window.open('', '_blank');
  try {
    const res = await fetch(`${BASE}/api/documents/${id}/file`, { headers: { Authorization: `Bearer ${token.get()}` } });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || 'Fichier indisponible');
    w.location = URL.createObjectURL(await res.blob());
  } catch (e) { w.close(); alert(e.message); }
}

export const fmt = (n) => new Intl.NumberFormat('fr-FR').format(n ?? 0) + ' ' + CURRENCY;
export const fdate = (d) => (d ? new Date(d + 'T00:00:00').toLocaleDateString('fr-FR') : '—');
export const today = () => new Date().toISOString().slice(0, 10);
export const TYPE_ORDER = ['chambre', 'studio', 'appartement'];
export const TYPES = { chambre: 'Chambre', studio: 'Studio', appartement: 'Appartement' };
export const TYPES_PLURAL = { chambre: 'Chambres', studio: 'Studios', appartement: 'Appartements' };
export const TYPE_FIELD = { chambre: 'chambres', studio: 'studios', appartement: 'appartements' };
export const COUNT_LABEL = { chambre: 'Chambres par niveau', studio: 'Studios par niveau', appartement: 'Appartements par niveau' };
export const RENT_LABEL = { chambre: "Loyer d'une chambre", studio: "Loyer d'un studio", appartement: "Loyer d'un appartement" };
export const DEFAULT_PREFIX = { chambre: 'A', studio: 'B', appartement: 'AP', mixte: 'A' };
export const KINDS = { chambre: 'Chambres', studio: 'Studios', appartement: 'Appartements', mixte: 'Mixte', vide: 'Vide' };
export const STATUS = { libre: 'Libre', occupee: 'Occupée', retard: 'Retard' };
export const RELATIONS = ['Père', 'Mère', 'Frère', 'Sœur', 'Époux / épouse', 'Fils', 'Fille', 'Oncle', 'Tante', 'Cousin / cousine', 'Ami(e)', 'Collègue', 'Voisin(e)', 'Connaissance'];
export const num = (v) => (v === '' || v === null || v === undefined ? null : +v);
export const compo = (bt) =>
  TYPE_ORDER.filter((t) => bt?.[t]?.total)
    .map((t) => `${bt[t].total} ${(bt[t].total > 1 ? TYPES_PLURAL[t] : TYPES[t]).toLowerCase()}`)
    .join(', ');

export async function downloadFile(path, name) {
  const res = await fetch(BASE + path, { headers: { Authorization: `Bearer ${token.get()}` } });
  if (!res.ok) throw new Error('Téléchargement impossible');
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

export function waLink(phone, text) {
  let d = (phone || '').replace(/\D/g, '');
  if (!d) return null;
  if (d.startsWith('0')) d = d.slice(1);
  if (d.length <= 9) d = PHONE_PREFIX + d;
  return `https://wa.me/${d}?text=${encodeURIComponent(text)}`;
}
