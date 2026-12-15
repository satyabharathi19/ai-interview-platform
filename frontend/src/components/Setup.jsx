import React, { useState } from "react";

export default function Setup({ onStart }) {
  const [form, setForm] = useState({
    role: "",
    job_description: "",
    resume_text: "",
    num_questions: 5,
    difficulty: "medium",
  });
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    const fd = new FormData();
    Object.entries(form).forEach(([k, v]) => fd.append(k, v));
    if (file) fd.append("resume_file", file);
    try {
      const res = await fetch("/api/sessions", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Request failed");
      onStart(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <form className="card" onSubmit={submit}>
      <label>Target role
        <input required value={form.role} onChange={set("role")} placeholder="e.g. Backend Engineer" />
      </label>
      <label>Job description
        <textarea rows={5} value={form.job_description} onChange={set("job_description")} />
      </label>
      <label>Resume (PDF or text file)
        <input type="file" accept=".pdf,.txt,.md" onChange={(e) => setFile(e.target.files[0])} />
      </label>
      <label>...or paste resume text
        <textarea rows={4} value={form.resume_text} onChange={set("resume_text")} />
      </label>
      <div className="row">
        <label>Questions
          <input type="number" min={1} max={15} value={form.num_questions} onChange={set("num_questions")} />
        </label>
        <label>Difficulty
          <select value={form.difficulty} onChange={set("difficulty")}>
            <option>easy</option><option>medium</option><option>hard</option>
          </select>
        </label>
      </div>
      {error && <p className="error">{error}</p>}
      <button disabled={loading}>{loading ? "Generating questions…" : "Start interview"}</button>
    </form>
  );
}
