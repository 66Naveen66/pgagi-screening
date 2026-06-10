"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, FileText, Brain, BarChart3 } from "lucide-react";
import { Button, Card } from "@/components/ui";

const features = [
  { icon: FileText, title: "Resume-aware", body: "We parse the resume and let the candidate background steer the topics and difficulty." },
  { icon: Brain, title: "RAG-grounded", body: "Every question is grounded in a curated ML knowledge base via real vector retrieval — no hallucinations." },
  { icon: BarChart3, title: "Structured report", body: "Answers are scored against the source material, producing a final evaluation and hiring recommendation." },
];

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col items-center justify-center px-6 py-20 text-center">
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}>
        <span className="rounded-full border border-white/10 bg-white/5 px-4 py-1.5 text-xs text-zinc-400">
          RAG-grounded technical interviews
        </span>
        <h1 className="mt-6 text-5xl font-bold tracking-tight sm:text-6xl">
          AI-Powered <span className="gradient-text">Candidate Screening</span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-lg text-zinc-400">
          Upload a resume, pick a role, and let an AI interviewer ask questions grounded in a curated
          knowledge base — then receive a structured evaluation report.
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link href="/upload">
            <Button>
              Start an interview <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
          <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer">
            <Button variant="outline">View the API</Button>
          </a>
        </div>
      </motion.div>

      <div className="mt-16 grid w-full gap-4 sm:grid-cols-3">
        {features.map((f, i) => (
          <motion.div
            key={f.title}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 + i * 0.1 }}
          >
            <Card className="h-full text-left">
              <f.icon className="h-6 w-6 text-indigo-400" />
              <h3 className="mt-3 font-semibold">{f.title}</h3>
              <p className="mt-1 text-sm text-zinc-400">{f.body}</p>
            </Card>
          </motion.div>
        ))}
      </div>
    </main>
  );
}
