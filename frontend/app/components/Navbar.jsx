"use client";

import { useRouter } from "next/navigation";
import { clearToken } from "../../lib/api";

export default function Navbar() {
  const router = useRouter();

  function logout() {
    clearToken();
    router.push("/login");
  }

  return (
    <div className="navbar">
      <div className="brand">📚 Smart Flashcards</div>
      <nav>
        <a href="/dashboard">Dashboard</a>
        <a href="/notes">New Set</a>
        <button className="linklike" onClick={logout}>
          Log out
        </button>
      </nav>
    </div>
  );
}
