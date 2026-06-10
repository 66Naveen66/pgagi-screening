"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle2, AlertTriangle, RotateCcw } from "lucide-react";
import { api } from "@/lib/api";
import type { HiringRecommendation, Report } from "@/lib/types";
import { Button, Card, Spinner } from "@/components/ui";

const errMsg = (e: unknown) => (e instanceof Error ? e.message : String(e));

const REC_LABEL: Record<HiringRecommendation, string> = {
  strong_no: "Strong No", no: "No", lean_no: "Lean No",
  lean_yes: "Lean Yes", yes: "Yes", strong_yes: "Strong Yes",
};
const REC_STYLE: Record<HiringRecommendation, string> = {
  strong_no: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  no: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  lean_no: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  lean_yes: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  yes: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  strong_yes: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
};

function List({ title, items, icon: Icon, tone }: { title: string; items?: string[] | null; icon: typeof CheckCircle2; tone: string }) {
  if (!items?.length) return null;
  return (
    <Card>
      <div className={`flex items-center gap-2 font-semibold ${tone}`}><Icon className="h-5 w-5" /> {title}</div>
      <ul className="mt-3 space-y-2 text-sm text-zinc-300">
        {items.map((it, i) => <li key={i} className="flex gap-2"><span className="text-zinc-500">•</span>{it}</li>)}
      </ul>
    </Card>
  );
}

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        let r: Report;
        try {
          r = await api.getReport(id);
        } catch {
          r = await api.generateReport(id);
        }
        setReport(r);
      } catch (e) {
        setError(errMsg(e));
      }
    })();
  }, [id]);

  if (error) {
    return (
      <main className="mx-auto max-w-3xl px-6 py-20 text-center">
        <p className="rounded-lg bg-rose-500/10 px-4 py-3 text-rose-300">{error}</p>
        <Link href="/upload" className="mt-4 inline-block"><Button variant="outline">Back to start</Button></Link>
      </main>
    );
  }

  if (!report) {
    return (
      <main className="mx-auto flex max-w-3xl flex-col items-center px-6 py-28 text-center">
        <Spinner className="h-6 w-6" />
        <p className="mt-4 text-zinc-400">Analyzing the interview and grading answers against the source material…</p>
      </main>
    );
  }

  const score = report.overall_score ?? 0;
  const rec = report.hiring_recommendation;
  const skills = report.skill_assessment ?? {};

  return (
    <main className="mx-auto max-w-4xl px-6 py-14">
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="text-3xl font-bold">Evaluation Report</h1>
        <p className="mt-1 text-zinc-400">Scores reflect answers graded against the retrieved knowledge base.</p>
      </motion.div>

      <div className="mt-8 grid gap-4 sm:grid-cols-3">
        <Card className="sm:col-span-1 flex flex-col items-center justify-center text-center">
          <span className="text-xs uppercase tracking-wide text-zinc-500">Overall score</span>
          <div className="mt-1 text-5xl font-bold gradient-text">{Number(score).toFixed(0)}</div>
          <span className="text-zinc-500">/ 100</span>
        </Card>
        <Card className="sm:col-span-2 flex flex-col justify-center">
          <span className="text-xs uppercase tracking-wide text-zinc-500">Hiring recommendation</span>
          {rec ? (
            <span className={`mt-2 w-fit rounded-full border px-4 py-1.5 text-sm font-semibold ${REC_STYLE[rec]}`}>
              {REC_LABEL[rec]}
            </span>
          ) : <span className="mt-2 text-zinc-400">—</span>}
          {report.summary && <p className="mt-3 text-sm leading-relaxed text-zinc-300">{report.summary}</p>}
        </Card>
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <List title="Strengths" items={report.strengths} icon={CheckCircle2} tone="text-emerald-300" />
        <List title="Areas to improve" items={report.weaknesses} icon={AlertTriangle} tone="text-amber-300" />
      </div>

      {Object.keys(skills).length > 0 && (
        <Card className="mt-4">
          <div className="font-semibold">Skill assessment</div>
          <div className="mt-3 flex flex-wrap gap-2">
            {Object.entries(skills).map(([k, v]) => (
              <span key={k} className="rounded-full bg-white/5 px-3 py-1 text-sm text-zinc-300">
                {k}: <span className="text-indigo-300">{String(v)}</span>
              </span>
            ))}
          </div>
        </Card>
      )}

      {report.recommendations?.length ? (
        <List title="Recommendations" items={report.recommendations} icon={CheckCircle2} tone="text-indigo-300" />
      ) : null}

      <div className="mt-8 flex justify-center">
        <Link href="/upload"><Button variant="outline"><RotateCcw className="h-4 w-4" /> New interview</Button></Link>
      </div>
    </main>
  );
}
