import axios from "axios";

const api = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("collabdocs_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && localStorage.getItem("collabdocs_token")) {
      localStorage.removeItem("collabdocs_token");
      window.dispatchEvent(new Event("collabdocs:unauthorized"));
    }
    return Promise.reject(error);
  },
);

export function getErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  return error.response?.data?.detail || error.message || fallback;
}

export default api;
