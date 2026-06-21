export type HealthResponse = {
  status: string;
  service: string;
  version: string;
};

export type IntegrationReadiness = {
  status: string;
  detail: string;
};

export type ReadinessResponse = HealthResponse & {
  integrations: Record<string, IntegrationReadiness>;
};

export type Result<T> = { ok: true; data: T } | { ok: false; error: string };

export type Profile = {
  id: string;
  email: string | null;
  full_name: string | null;
  avatar_url: string | null;
  status: string;
  created_at: string;
  updated_at: string;
};

export type OrganizationRole = "owner" | "admin" | "lawyer" | "staff" | "viewer";

export type Organization = {
  id: string;
  name: string;
  status: string;
  settings: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  created_by: string | null;
  current_user_role: OrganizationRole | null;
};

export type OrganizationMember = {
  organization_id: string;
  user_id: string;
  role: OrganizationRole;
  status: string;
  email: string | null;
  full_name: string | null;
  avatar_url: string | null;
  created_at: string;
  updated_at: string;
};

export type AuthMe = {
  user_id: string;
  email: string | null;
  profile: Profile | null;
  organizations: Organization[];
};

export type MatterStatus = "open" | "pending" | "closed" | "archived";

export type Matter = {
  id: string;
  organization_id: string;
  title: string;
  reference_number: string | null;
  description: string | null;
  jurisdiction_code: string | null;
  subjurisdiction_code: string | null;
  matter_type: string | null;
  client_name: string | null;
  status: MatterStatus;
  opened_at: string;
  closed_at: string | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
  metadata: Record<string, unknown>;
  current_user_role: OrganizationRole | null;
};

export type Conversation = {
  id: string;
  organization_id: string;
  matter_id: string;
  title: string | null;
  status: "active" | "archived";
  created_by: string | null;
  created_at: string;
  updated_at: string;
  last_message_at: string | null;
  metadata: Record<string, unknown>;
};

export type Message = {
  id: string;
  organization_id: string;
  matter_id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  content_type: "text" | "structured" | "error";
  status: string;
  created_by: string | null;
  created_at: string;
  updated_at: string;
  sequence_number: number;
  parent_message_id: string | null;
  metadata: Record<string, unknown>;
};

export type AuditEvent = {
  id: string;
  organization_id: string | null;
  actor_user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  matter_id: string | null;
  request_id: string | null;
  ip_address: string | null;
  user_agent: string | null;
  occurred_at: string;
  metadata: Record<string, unknown>;
};
