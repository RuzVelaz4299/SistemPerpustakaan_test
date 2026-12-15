
import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  withCredentials: true,
  headers: {
    "Content-Type": "application/json"
  }
});

export const dataOf = (r) =>
  r?.data?.data ?? r?.data;

export const errorOf = (e) =>
  e?.response?.data?.message ||
  e?.response?.data?.error ||
  e?.message ||
  "Terjadi kesalahan saat menghubungi server.";
