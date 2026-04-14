import axios from "axios";

const http = axios.create({
  baseURL: "/api",
  timeout: 60000,
});

http.interceptors.request.use((config) => {
  config.headers["x-client-app"] = "rag-agent-ui";
  return config;
});

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error?.response?.data?.detail ?? error?.message ?? "Unknown API error";
    return Promise.reject(new Error(String(message)));
  },
);

export default http;
