"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getToken } from "../../lib/api";
import Navbar from "../components/Navbar";

export default function NotesPage() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [notes, setNotes] = useState("");
  const [numCards, setNumCards] = useState(8);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!getToken()) router.replace("/login");
  }, [router]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const result = await api.generateSet(title, notes, Number(numCards));
      router.push(`/review/${result.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <Navbar />
      <div className="container">
        <h1>Generate flashcards</h1>
        <p className="subtitle">
          Paste a paragraph of study notes. The backend will extract key sentences and terms
          and turn them into question / answer flashcards automatically.
        </p>

        <div className="card">
          {error && <div className="error-text">{error}</div>}
          <form onSubmit={handleSubmit}>
            <label htmlFor="title">Set title</label>
            <input
              id="title"
              type="text"
              required
              placeholder="e.g. Chapter 4: Photosynthesis"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />

            <label htmlFor="notes">Study notes</label>
            <textarea
              id="notes"
              required
              minLength={40}
              placeholder="Paste a paragraph of notes here (at least a few sentences)..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />

            <label htmlFor="numCards">Number of flashcards</label>
            <input
              id="numCards"
              type="number"
              min={3}
              max={20}
              value={numCards}
              onChange={(e) => setNumCards(e.target.value)}
            />

            <button className="primary" type="submit" disabled={loading}>
              {loading ? "Generating..." : "Generate flashcards"}
            </button>
          </form>
        </div>
      </div>
    </>
  );
}
