import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({ baseURL: API_BASE });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const auth = {
  register: (data) => api.post("/api/auth/register", data),
  login: (data) => api.post("/api/auth/login", data),
};

export const users = {
  me: () => api.get("/api/users/me"),
  // PUT /api/users/me takes name/career_goal as query params, not a JSON body.
  update: (params) => api.put("/api/users/me", null, { params }),
  addSkill: (data) => api.post("/api/users/skills", data),
  mySkills: () => api.get("/api/users/skills"),
};

export const courses = {
  list: (params) => api.get("/api/courses", { params }),
  get: (id) => api.get(`/api/courses/${id}`),
  create: (data) => api.post("/api/courses", data),
  update: (id, data) => api.put(`/api/courses/${id}`, data),
  remove: (id) => api.delete(`/api/courses/${id}`),
};

export const recommendations = {
  get: (params) => api.get("/api/recommendations", { params }),
};

export const skillGap = {
  get: () => api.get("/api/skill-gap"),
  growth: () => api.get("/api/skill-gap/growth"),
};

export const roadmap = {
  get: () => api.get("/api/roadmap"),
};

export const progress = {
  list: () => api.get("/api/progress"),
  update: (data) => api.post("/api/progress", data),
  // activity_type: "watched" | "clicked" | "viewed" ...  (shows up in Admin > Recent Activity)
  logActivity: (data) => api.post("/api/progress/activity", data),
};

export const videos = {
  search: (q, maxResults) => api.get("/api/videos/search", { params: { q, max_results: maxResults } }),
  // Admin-curated videos (YouTube links attached to a skill)
  curated: (skill) => api.get("/api/videos/curated", { params: { skill } }),
  addCurated: (data) => api.post("/api/videos/curated", data),
  removeCurated: (id) => api.delete(`/api/videos/curated/${id}`),
};

export const meta = {
  goals: () => api.get("/api/goals"),
  skills: () => api.get("/api/skills"),
};

export const library = {
  list: (params) => api.get("/api/library", { params }),
  upload: (formData, onUploadProgress) =>
    api.post("/api/library/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress,
    }),
  downloadUrl: (id) => `${API_BASE}/api/library/${id}/download`,
  remove: (id) => api.delete(`/api/library/${id}`),
};

export const admin = {
  stats: () => api.get("/api/admin/stats"),
  users: () => api.get("/api/admin/users"),
  activityLogs: (limit) => api.get("/api/admin/activity-logs", { params: { limit } }),
  mostActiveUsers: (topN) => api.get("/api/admin/analytics/most-active-users", { params: { top_n: topN } }),
};

export default api;
