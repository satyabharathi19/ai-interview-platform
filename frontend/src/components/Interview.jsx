import React, { useEffect, useRef, useState } from "react";

export default function Interview({ session, onDone }) {
  const ws = useRef(null);
  const [q, setQ] = useState(null);
  const [answer, setAnswer] = useState("");
  const [evaluation, setEvaluation] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const sock = new WebSocket(`${proto}://${location.host}/ws/sessions/${session.session_id}`);
    ws.current = sock;
    sock.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.type === "question") { setQ(m); setAnswer(""); setEvaluation(null); setBusy(false); }
      else if (m.type === "evaluating") setBusy(true);
      else if (m.type === "evaluation") { setEvaluation(m); setBusy(false); }
      else if (m.type === "complete") onDone();
      else if (m.type === "error") { setError(m.message); setBusy(false); }
    };
    sock.onerror = () => setError("Connection error");
    return () => sock.close();
  }, [session.session_id]);

  const send = (payload) => ws.current?.send(JSON.stringify(payload));
  const submit = () => { setError(""); send({ type: "answer", text: answer }); };
  const next = () => send({ type: "next" });

  if (!q) return <div className="card">{error || "Connecting…"}</div>;
  const last = q.index + 1 === q.total;

  return (
    <div className="card">
      <p className="muted">Question {q.index + 1} / {q.total} · {q.category}</p>
      <h2>{q.question}</h2>
      {!evaluation && (
        <>
          <textarea rows={8} value={answer} onChange={(e) => setAnswer(e.target.value)}
            placeholder="Type your answer…" disabled={busy} />
          <button onClick={submit} disabled={busy || !answer.trim()}>
            {busy ? "Evaluating…" : "Submit answer"}
          </button>
        </>
      )}
      {evaluation && (
        <div className="eval">
          <div className="score">{evaluation.score}<span>/10</span></div>
          <p>{evaluation.feedback}</p>
          {evaluation.strengths.length > 0 && <><h4>Strengths</h4><ul>{evaluation.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul></>}
          {evaluation.improvements.length > 0 && <><h4>Improve</h4><ul>{evaluation.improvements.map((s, i) => <li key={i}>{s}</li>)}</ul></>}
          <button onClick={next}>{last ? "Finish & view report" : "Next question"}</button>
        </div>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  );
}
