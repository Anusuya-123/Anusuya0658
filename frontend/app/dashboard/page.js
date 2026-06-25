"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getToken } from "../../lib/api";
import Navbar from "../components/Navbar";

export default function DashboardPage() {
  const router = useRouter();
  const [sets, setSets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    api
      .listSets()
      .then(setSets)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [router]);

  return (
    <>
      <Navbar />
      <div className="container">
        <h1>Your flashcard sets</h1>
        <p className="subtitle">Pick a set to review, or create a new one from fresh notes.</p>

        {error && <div className="error-text">{error}</div>}

        <div className="card">
          {loading && <p>Loading...</p>}
          {!loading && sets.length === 0 && (
            <p style={{ color: "var(--muted)" }}>
              You don&apos;t have any flashcard sets yet.{" "}
              <a href="/notes">Create your first one</a>.
            </p>
          )}
          {!loading &&
            sets.map((s) => (
              <div className="set-row" key={s.id}>
                <div>
                  <strong>{s.title}</strong>
                  <div className="meta">
                    {s.card_count} cards &middot; created{" "}
                    {new Date(s.created_at).toLocaleDateString()}
                  </div>
                </div>
                <button className="secondary" onClick={() => router.push(`/review/${s.id}`)}>
                  Review
                </button>
              </div>
            ))}
        </div>

        <a href="/notes">
          <button className="primary">+ New flashcard set</button>
        </a>
      </div>
    </>
  );
}
