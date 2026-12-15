import React, { useState } from "react";
import Setup from "./components/Setup.jsx";
import Interview from "./components/Interview.jsx";
import Report from "./components/Report.jsx";

export default function App() {
  const [session, setSession] = useState(null);
  const [finished, setFinished] = useState(false);

  const reset = () => {
    setSession(null);
    setFinished(false);
  };

  return (
    <main className="container">
      <header>
        <h1>AI Interview Platform</h1>
        <p className="muted">Personalized questions, live evaluation, actionable feedback.</p>
      </header>
      {!session && <Setup onStart={setSession} />}
      {session && !finished && (
        <Interview session={session} onDone={() => setFinished(true)} />
      )}
      {session && finished && <Report sessionId={session.session_id} onRestart={reset} />}
    </main>
  );
}
