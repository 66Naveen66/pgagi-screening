import type { Answer, Interview, Question, Report, ResumeParseResult, Role } from "./types";

const BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000") + "/api/v1";

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      message = body?.error?.message || body?.detail || message;
    } catch {
      /* non-JSON error body */
    }
    throw new Error(message);
  }
  return (await res.json()) as T;
}

export const api = {
  listRoles: () => fetch(`${BASE}/roles`).then((r) => handle<Role[]>(r)),

  parseResume: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return fetch(`${BASE}/resumes/parse`, { method: "POST", body: fd }).then((r) =>
      handle<ResumeParseResult>(r),
    );
  },

  createInterview: (roleSlug: string, file: File) => {
    const fd = new FormData();
    fd.append("role_slug", roleSlug);
    fd.append("file", file);
    return fetch(`${BASE}/interviews`, { method: "POST", body: fd }).then((r) =>
      handle<Interview>(r),
    );
  },

  getInterview: (id: string) => fetch(`${BASE}/interviews/${id}`).then((r) => handle<Interview>(r)),

  nextQuestion: (id: string) =>
    fetch(`${BASE}/interviews/${id}/questions/next`, { method: "POST" }).then((r) =>
      handle<Question>(r),
    ),

  listQuestions: (id: string) =>
    fetch(`${BASE}/interviews/${id}/questions`).then((r) => handle<Question[]>(r)),

  submitAnswer: (id: string, questionId: string, text: string, seconds: number) =>
    fetch(`${BASE}/interviews/${id}/questions/${questionId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, time_taken_seconds: seconds }),
    }).then((r) => handle<Answer>(r)),

  generateReport: (id: string) =>
    fetch(`${BASE}/interviews/${id}/report`, { method: "POST" }).then((r) => handle<Report>(r)),

  getReport: (id: string) =>
    fetch(`${BASE}/interviews/${id}/report`).then((r) => handle<Report>(r)),
};
