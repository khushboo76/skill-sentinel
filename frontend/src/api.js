import axios from 'axios';

// The session lives in an httpOnly cookie the browser sends by itself; no token is handled here.
const http = axios.create({ baseURL: '/api' });

http.interceptors.response.use(
  (r) => r,
  (err) => {
    // A 401 anywhere except the auth screens means the session ended.
    if (err.response?.status === 401 && !err.config.url.startsWith('/auth/')) {
      window.dispatchEvent(new Event('ss-logout'));
      if (window.location.pathname !== '/login') window.location.replace('/login');
    }
    return Promise.reject(err);
  }
);

export function errMsg(e) {
  const d = e.response?.data?.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) return d.map((x) => x.msg.replace(/^Value error, /, '')).join(', ');
  if (e.code === 'ERR_NETWORK' || !e.response) return 'Cannot reach the server. Is the backend running?';
  return e.message;
}

const get = (url, params) => http.get(url, { params }).then((r) => r.data);
const post = (url, body) => http.post(url, body).then((r) => r.data);
const del = (url) => http.delete(url).then((r) => r.data);

export const api = {
  // auth
  config: () => get('/auth/config'),
  login: (username, password) => post('/auth/login', { username, password }),
  signup: (username, email, password) => post('/auth/signup', { username, email, password }),
  google: (credential) => post('/auth/google', { credential }),
  logout: () => post('/auth/logout'),
  me: () => get('/auth/me'),
  forgot: (email) => post('/auth/forgot-password', { email }),
  reset: (token, password) => post('/auth/reset-password', { token, password }),
  verifyEmail: (token) => post('/auth/verify-email', { token }),
  resendVerification: (email) => post('/auth/resend-verification', { email }),
  changePassword: (current_password, new_password) => post('/auth/change-password', { current_password, new_password }),
  // linked accounts
  githubAuthorize: () => get('/integrations/github/authorize'),
  githubDisconnect: () => del('/integrations/github'),
  leetcodeStart: (username) => post('/integrations/leetcode/start', { username }),
  leetcodeVerify: () => post('/integrations/leetcode/verify'),
  leetcodeDisconnect: () => del('/integrations/leetcode'),
  // data
  skills: () => get('/skills'),
  skill: (id) => get(`/skills/${id}`),
  addSkill: (skill_name, category) => post('/skills', { skill_name, category }),
  deleteSkill: (id) => http.delete(`/skills/${id}`),
  recompute: () => post('/skills/recompute'),
  recos: () => get('/recommendations'),
  feedback: (id, accepted) => post(`/recommendations/${id}/feedback`, { accepted }),
  summary: () => get('/analytics/summary'),
  heatmap: () => get('/analytics/heatmap'),
  streaks: () => get('/analytics/streaks'),
  sync: (which) => post(`/sync/${which}`),
  syncStatus: () => get('/sync/status'),
};
