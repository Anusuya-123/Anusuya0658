const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("flashcard_token");
}

export function setToken(token) {
  localStorage.setItem("flashcard_token", token);
}

export function clearToken() {
  localStorage.removeItem("flashcard_token");
}

async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    let detail = "Something went wrong.";
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch (_) {
      /* ignore parse errors */
    }
    throw new Error(detail);
  }

  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  signup: (email, password, name) =>
    request("/auth/signup", { method: "POST", body: { email, password, name }, auth: false }),
  login: (email, password) =>
    request("/auth/login", { method: "POST", body: { email, password }, auth: false }),
  listSets: () => request("/flashcards/sets"),
  getSet: (setId) => request(`/flashcards/sets/${setId}`),
  generateSet: (title, notes_text, num_cards) =>
    request("/flashcards/generate", { method: "POST", body: { title, notes_text, num_cards } }),
  getReviewBatch: (setId) => request(`/flashcards/sets/${setId}/review`),
  submitReview: (card_id, known) =>
    request("/flashcards/review", { method: "POST", body: { card_id, known } }),
};
