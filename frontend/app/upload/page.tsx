"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { UploadCloud, FileText, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { ParsedProfile, Role } from "@/lib/types";
import { Button, Card, Spinner } from "@/components/ui";

const errMsg = (e: unknown) => (e instanceof Error ? e.message : String(e));

function Chips({ label, items }: { label: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div className="mt-2">
      <span className="text-xs uppercase tracking-wide text-zinc-500">{label}</span>
      <div className="mt-1 flex flex-wrap gap-1.5">
        {items.map((t) => (
          <span key={t} className="rounded-full bg-white/5 px-2.5 py-1 text-xs text-zinc-300">{t}</span>
        ))}
      </div>
    </div>
  );
}

export default function UploadPage() {
  const router = useRouter();
  const [roles, setRoles] = useState<Role[]>([]);
  const [roleSlug, setRoleSlug] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [profile, setProfile] = useState<ParsedProfile | null>(null);
  const [parsing, setParsing] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.listRoles()
      .then((r) => { setRoles(r); if (r[0]) setRoleSlug(r[0].slug); })
      .catch((e) => setError(errMsg(e)));
  }, []);

  async function handleFile(f: File | null) {
    setFile(f);
    setProfile(null);
    setError(null);
    if (!f) return;
    setParsing(true);
    try {
      const res = await api.parseResume(f);
      setProfile(res.profile);
    } catch (e) {
      setError(errMsg(e));
    } finally {
      setParsing(false);
    }
  }

  async function start() {
    if (!file || !roleSlug) return;
    setStarting(true);
    setError(null);
    try {
      const interview = await api.createInterview(roleSlug, file);
      router.push(`/interview/${interview.id}`);
    } catch (e) {
      setError(errMsg(e));
      setStarting(false);
    }
  }

  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <motion.h1 initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="text-3xl font-bold">
        Start a screening
      </motion.h1>
      <p className="mt-2 text-zinc-400">Choose a role and upload a resume (PDF or text).</p>

      <Card className="mt-8">
        <h2 className="text-sm font-semibold text-zinc-300">1 · Select a role</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {roles.map((r) => (
            <button
              key={r.id}
              onClick={() => setRoleSlug(r.slug)}
              className={`rounded-xl border p-4 text-left transition ${
                roleSlug === r.slug ? "border-indigo-400/60 bg-indigo-500/10" : "border-white/10 hover:bg-white/5"
              }`}
            >
              <div className="font-medium">{r.name}</div>
              {r.description ? <div className="mt-1 text-xs text-zinc-400">{r.description}</div> : null}
            </button>
          ))}
          {!roles.length && <div className="text-sm text-zinc-500">Loading roles…</div>}
        </div>
      </Card>

      <Card className="mt-5">
        <h2 className="text-sm font-semibold text-zinc-300">2 · Upload the resume</h2>
        <div
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => { e.preventDefault(); handleFile(e.dataTransfer.files?.[0] ?? null); }}
          className="mt-3 flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-white/15 p-8 text-center transition hover:bg-white/5"
        >
          <UploadCloud className="h-7 w-7 text-indigo-400" />
          <div className="mt-2 text-sm text-zinc-300">
            {file ? <span className="inline-flex items-center gap-1.5"><FileText className="h-4 w-4" />{file.name}</span> : "Click or drag a PDF / .txt here"}
          </div>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.txt,text/plain,application/pdf"
            className="hidden"
            onChange={(e) => handleFile(e.target.files?.[0] ?? null)}
          />
        </div>

        {parsing && <div className="mt-3 flex items-center gap-2 text-sm text-zinc-400"><Spinner /> Extracting profile…</div>}
        {profile && (
          <div className="mt-4 rounded-xl border border-white/10 bg-white/[0.02] p-4">
            <div className="flex items-center gap-1.5 text-sm font-medium text-indigo-300"><Sparkles className="h-4 w-4" /> Detected profile</div>
            <Chips label="Technologies" items={profile.technologies} />
            <Chips label="Skills" items={profile.skills} />
            <Chips label="Domains" items={profile.domains} />
          </div>
        )}
      </Card>

      {error && <p className="mt-4 rounded-lg bg-rose-500/10 px-4 py-2 text-sm text-rose-300">{error}</p>}

      <div className="mt-6 flex justify-end">
        <Button onClick={start} disabled={!file || !roleSlug || starting}>
          {starting ? <><Spinner /> Starting…</> : "Start interview"}
        </Button>
      </div>
    </main>
  );
}
