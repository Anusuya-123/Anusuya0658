"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api, getToken } from "../../../lib/api";
import Navbar from "../../components/Navbar";

export default function ReviewPage() {
  const { setId } = useParams();
  const router = useRouter();

  const [queue, setQueue] = useState([]);
  const [current, setCurrent] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [setTitle, setSetTitle] = useState("");
  const [finished, setFinished] = useState(false);

  useEffect(() => {
    if (!getToken()) {
      router.replace("/login");
      return;
    }
    loadSession();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [setId]);

  async function loadSession() {
    setLoading(true);
    setError("");
    try {
      const detail = await api.getSet(setId);
      setSetTitle(detail.title);
      const batch = await api.getReviewBatch(setId);
      setQueue(batch);
      setCurrent(0);
      setRevealed(false);
      setFinished(batch.length === 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleMark(known) {
    const card = queue[current];
    try {
      await api.submitReview(card.id, known);
    } catch (err) {
      setError(err.message);
    }
    setRevealed(false);
    if (current + 1 >= queue.length) {
      setFinished(true);
    } else {
      setCurrent(current + 1);
    }
  }

  if (loading) {
    return (
      <>
        <Navbar />
        <div className="container">
          <p>Loading review session...</p>
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />
      <div className="container">
        <h1>{setTitle}</h1>
        <p className="subtitle">Review session</p>

        {error && <div className="error-text">{error}</div>}

        {!finished && queue.length > 0 && (
          <>
            <p className="progress-text">
              Card {current + 1} of {queue.length}
            </p>
            <div className="card review-card">
              <div className="question">{queue[current].question}</div>
              {revealed ? (
                <>
                  <div className="answer">{queue[current].answer}</div>
                  <div className="review-actions">
                    <button className="not-known-btn" onClick={() => handleMark(false)}>
                      Not Known
                    </button>
                    <button className="known-btn" onClick={() => handleMark(true)}>
                      Known
                    </button>
                  </div>
                </>
              ) : (
                <button className="primary" onClick={() => setRevealed(true)}>
                  Show answer
                </button>
              )}
            </div>
          </>
        )}

        {finished && (
          <div className="card" style={{ textAlign: "center" }}>
            <h2>Session complete 🎉</h2>
            <p className="subtitle">
              Cards you marked &quot;Not Known&quot; will show up more often next time.
            </p>
            <div style={{ display: "flex", gap: 12, justifyContent: "center" }}>
              <button className="primary" onClick={loadSession}>
                Review again
              </button>
              <button className="secondary" onClick={() => router.push("/dashboard")}>
                Back to dashboard
              </button>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
