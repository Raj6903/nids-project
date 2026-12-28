export const API = "http://127.0.0.1:8000/api";

export async function get(path) {
  const res = await fetch(API + path);
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

export async function upload(path, file) {
  const body = new FormData();
  body.append("file", file);
  const res = await fetch(API + path, { method: "POST", body });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Upload failed (${res.status})`);
  return data;
}

export async function post(path) {
  const res = await fetch(API + path, { method: "POST" });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}