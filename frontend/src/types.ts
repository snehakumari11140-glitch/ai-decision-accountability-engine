export type Role = "admin" | "developer" | "reviewer" | "auditor";

export interface User {
  full_name: string;
  role: Role;
}

export interface Decision {
  id: string;
  external_id: string;
  decision_type: string;
  input_data: Record<string, unknown>;
  output_data: Record<string, unknown>;
  confidence: number | null;
  reported_explanation: string | null;
  decided_at: string;
  model_version: { model_name: string; version: string };
}

export interface Evaluation {
  id: string;
  outcome: string;
  created_at: string;
  results: { policy_name: string; status: string; actual: unknown }[];
}

export interface Evidence {
  id: string;
  title: string;
  content: string;
  fingerprint_matches: boolean;
}

export interface Explanation {
  id: string;
  model: string;
  notice: string;
  fields_not_in_input: string[];
  content: {
    summary: string;
    factors: { field: string; relevance: string }[];
    missing_information: string[];
  };
}

export interface Review {
  action: string;
  reason: string;
  override_output: Record<string, unknown> | null;
}