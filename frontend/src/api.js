export const API = "http://127.0.0.1:8000/api";

export async function get(path) {
  const res = await fetch(API + path);
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}