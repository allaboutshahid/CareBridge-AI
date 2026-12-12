export type User = { id: string; email: string; full_name: string; language: "en" | "hi" | "as" };

export type DocumentItem = {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  category: string;
  status: string;
  doc_type: string | null;
  status_note: string | null;
  created_at: string;
};

export type ExtractedRecord = {
  id: string;
  test_name: string;
  value: string | null;
  unit: string | null;
  reference_range: string | null;
  page: number | null;
};

export type DocumentDetail = DocumentItem & {
  extracted_text: string | null;
  pages: string[];
  dates: string[];
  records: ExtractedRecord[];
};

export type Appointment = {
  id: string;
  doctor_name: string;
  clinic: string | null;
  scheduled_at: string;
  notes: string | null;
};

export type TimelineEvent = {
  id: string;
  event_type: string;
  category: string | null;
  title: string;
  description: string | null;
  event_date: string;
  document_id: string | null;
};

export const CATEGORIES = [
  ["lab_report", "Lab report"],
  ["prescription", "Prescription"],
  ["imaging", "Imaging"],
  ["discharge_summary", "Discharge summary"],
  ["consultation_note", "Consultation note"],
  ["other", "Other"],
] as const;

export type Source = { n: number; document_id: string; filename: string; page: number | null; excerpt: string };

export type ChatResponse = { session_id: string; answer: string; sources: Source[]; is_demo: boolean; disclaimer: string };

export type ExplainResponse = {
  summary_id: string;
  content: string;
  is_demo: boolean;
  values: { test_name: string; value: string | null; unit: string | null; reference_range: string | null; position: string }[];
  terms: { term: string; meaning: string }[];
  disclaimer: string;
};

export const LANGUAGES = [["en", "English"], ["hi", "Hindi"], ["as", "Assamese"]] as const;

export type Summary = {
  id: string;
  kind: string;
  content: string;
  is_demo: boolean;
  document_ids: string[];
  created_at: string;
  updated_at: string;
};

export type ShareItem = { id: string; summary_id: string; token: string; expires_at: string; revoked: boolean };
