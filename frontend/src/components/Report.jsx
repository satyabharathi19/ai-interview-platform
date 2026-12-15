import React, { useEffect, useState } from "react";

export default function Report({ sessionId, onRestart }) {
  const [r, setR] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(`/api/sessions/${sessionId}/report`)
      .then(async (res) => {
        const d = await res.json();
        if (!res.ok) throw new Error(d.detail || "Failed");
        setR(d);
      })
      .catch((e) => setError(e.message));
  }, [sessionId]);

  if (error) return <div className="card error">{error}</div>;
  if (!r) return <div className="card">Generating report…</div>;

  const list = (title, items) =>
    items?.length > 0 && <><h4>{title}</h4><ul>{items.map((s, i) => <li key={i}>{s}</li>)}</ul></>;

  return (
    <div className="card">
      <h2>Interview report</h2>
      <div className="score">{r.average_score}<span>/10 avg</span></div>
      <p><b>Recommendation:</b> {r.recommendation?.replace("_", " ")}</p>
      <p>{r.summary}</p>
      {list("Top strengths", r.top_strengths)}
      {list("Areas to improve", r.areas_to_improve)}
      {list("Study plan", r.study_plan)}
      <h3>Question breakdown</h3>
      {r.answers.map((a, i) => (
        <details key={i}>
          <summary>{a.score}/10 — {a.question}</summary>
          <p><i>{a.answer}</i></p>
          <p>{a.feedback}</p>
        </details>
      ))}
      <button onClick={onRestart}>New interview</button>
    </div>
  );
}
