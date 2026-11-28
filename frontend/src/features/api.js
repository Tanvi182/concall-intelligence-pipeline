
import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000",
  headers: {
    "Content-Type": "application/json",
  },
});

export const getFilings = () =>
  api.get("/api/summaries");

export const getFilingById = (id) =>
  api.get(`/api/summaries/${id}`);

export default api;
