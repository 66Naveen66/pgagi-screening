// Mirrors the backend Pydantic DTOs (the Phase 2.6 data-flow contract).

export type Difficulty = "beginner" | "intermediate" | "advanced" | "expert";
export type InterviewStatus = "created" | "active" | "completed" | "evaluated" | "abandoned";
export type HiringRecommendation =
  | "strong_no" | "no" | "lean_no" | "lean_yes" | "yes" | "strong_yes";

export interface Role {
  id: string;
  slug: string;
  name: string;
  description?: string | null;
  is_active: boolean;
}

export interface ParsedProfile {
  technologies: string[];
  skills: string[];
  domains: string[];
  raw_text_chars: number;
}

export interface ResumeParseResult {
  filename?: string | null;
  text: string;
  profile: ParsedProfile;
}

export interface Interview {
  id: string;
  role_id: string;
  status: InterviewStatus;
  resume_filename?: string | null;
  parsed_profile?: ParsedProfile | null;
  current_difficulty: Difficulty;
  question_count: number;
  max_questions: number;
  created_at: string;
}

export interface Question {
  id: string;
  interview_id: string;
  sequence_index: number;
  text: string;
  difficulty: Difficulty;
  topic?: string | null;
}

export interface Answer {
  id: string;
  question_id: string;
  interview_id: string;
  text: string;
  score?: number | null;
  evaluation?: Record<string, unknown> | null;
}

export interface Report {
  id: string;
  interview_id: string;
  overall_score?: number | null;
  hiring_recommendation?: HiringRecommendation | null;
  strengths?: string[] | null;
  weaknesses?: string[] | null;
  skill_assessment?: Record<string, string> | null;
  knowledge_coverage?: Record<string, unknown> | null;
  recommendations?: string[] | null;
  summary?: string | null;
}
