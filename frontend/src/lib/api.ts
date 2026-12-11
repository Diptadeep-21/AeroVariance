import axios from "axios";

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1",
  timeout: 30000,
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    console.error(err?.message || err);
    return Promise.reject(err);
  }
);
