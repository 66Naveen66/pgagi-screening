"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Clock, Send, ArrowRight, ClipboardCheck } from "lucide-react";
import { api } from "@/lib/api";
import type { Interview, Question } from "@/lib/types";
import { Button, Card, DifficultyBadge, Progress, Spinner } from "@/components/ui";
import { formatClock } from "@/lib/utils";

const errMsg = (e: unknown) => (e instanceof Error ? e.message : String(e));

export default function InterviewRoom() {
  const router = useRouter();
  const { id } = useParams<{ id: string }>();

  const [interview, setInterview] = useState<Interview | null>(null);
  const [question, setQuestion] = useState<Question | null>(null);
  const [typed, setTyped] = useState("");
  const [answer, setAnswer] = useState("");
  const [answered, setAnswered] = useState(false);
  const [loadingQ, setLoadingQ] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const generate = useCallback(async () => {
    setLoadingQ(true);
    setError(null);
    setAnswered(false);
    setAnswer("");
    try {
      const q = await api.nextQuestion(id);
      setQuestion(q);
    } catch (e) {
      setError(errMsg(e));
    } finally {
      setLoadingQ(false);
    }
  }, [id]);

  // Load the interview; auto-generate the first question. The ref guards against
  // React StrictMode double-invoking this mount effect (which would otherwise
  // generate two questions).
  const startedRef = useRef(false);
  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;
    api.getInterview(id)
      .then((iv) => {
        setInterview(iv);
        if (iv.status === "active" && iv.question_count === 0) generate();
      })
      .catch((e) => setError(errMsg(e)));
  }, [id, generate]);

  // Typing reveal for the "streaming" feel.
  useEffect(() => {
    if (!question) return;
    setTyped("");
    const full = question.text;
    let i = 0;
    const t = setInterval(() => {
      i += 2;
      setTyped(full.slice(0, i));
      if (i >= full.length) clearInterval(t);
    }, 12);
    return () => clearInterval(t);
  }, [question]);

  // Per-question timer (freezes once answered).
  useEffect(() => { setSeconds(0); }, [question]);
  useEffect(() => {
    if (!question || answered) return;
    const t = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [question, answered]);

  async function submit() {
    if (!question || !answer.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.submitAnswer(id, question.id, answer.trim(), seconds);
      setAnswered(true);
    } catch (e) {
      setError(errMsg(e));
    } finally {
      setSubmitting(false);
    }
  }

  const max = interview?.max_questions ?? 8;
  const seq = question?.sequence_index ?? interview?.question_count ?? 0;
  const isLast = seq >= max;

  return (
    <main className="mx-auto max-w-3xl px-6 py-12">
      <div className="flex items-center justify-between">
        <span className="text-sm text-zinc-400">Interview Room</span>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-white/5 px-3 py-1 text-sm text-zinc-300">
          <Clock className="h-4 w-4" /> {formatClock(seconds)}
        </span>
      </div>

      <div className="mt-3">
        <div className="mb-1 flex justify-between text-xs text-zinc-500">
          <span>Question {Math.max(seq, 1)} of {max}</span>
          <span>{question?.topic}</span>
        </div>
        <Progress value={(seq / max) * 100} />
      </div>

      <Card className="mt-6 min-h-[160px]">
        {loadingQ || (!question && !error) ? (
          <div className="flex items-center gap-2 text-zinc-400"><Spinner /> Generating a grounded question…</div>
        ) : question ? (
          <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
            <div className="mb-3 flex items-center gap-2">
              <DifficultyBadge level={question.difficulty} />
            </div>
            <p className="text-lg leading-relaxed text-zinc-100">
              {typed}
              {typed.length < (question.text?.length ?? 0) && <span className="caret">▍</span>}
            </p>
          </motion.div>
        ) : null}
      </Card>

      {question && (
        <div className="mt-5">
          <textarea
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            disabled={answered}
            placeholder="Type your answer…"
            rows={6}
            className="w-full resize-none rounded-2xl border border-white/10 bg-white/[0.03] p-4 text-sm text-zinc-100 outline-none transition placeholder:text-zinc-500 focus:border-indigo-400/50 disabled:opacity-60"
          />
          <div className="mt-3 flex justify-end gap-3">
            {!answered ? (
              <Button onClick={submit} disabled={!answer.trim() || submitting}>
                {submitting ? <><Spinner /> Submitting…</> : <>Submit answer <Send className="h-4 w-4" /></>}
              </Button>
            ) : isLast ? (
              <Button onClick={() => router.push(`/report/${id}`)}>
                Finish &amp; view report <ClipboardCheck className="h-4 w-4" />
              </Button>
            ) : (
              <Button onClick={generate}>
                Next question <ArrowRight className="h-4 w-4" />
              </Button>
            )}
          </div>
        </div>
      )}

      {error && (
        <div className="mt-4">
          <p className="rounded-lg bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>
          <Button variant="outline" className="mt-3" onClick={generate} disabled={loadingQ}>
            {loadingQ ? "Retrying…" : "Try again"}
          </Button>
        </div>
      )}
    </main>
  );
}
