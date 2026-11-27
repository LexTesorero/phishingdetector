const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function checkUrl(url) {
  let res;
  try {
    res = await fetch(`${API_URL}/api/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ urls: [url] }),
    });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body.detail) detail = body.detail;
    } catch {
      /* keep default message */
    }
    throw new Error(detail);
  }

  const body = await res.json();
  return { probability: body.data[0].probability, model: body.model };
}