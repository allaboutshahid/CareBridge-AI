export type User = { id: string; email: string; full_name: string; language: "en" | "hi" | "as" };

export type DocumentItem = {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  category: string;
  status: string;
  doc_type: string | null;
  created_at: string;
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
