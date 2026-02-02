/**
 * API response types — aligned with backend.
 */

export type Health = {
  status: string;
  service: string;
};

export type DbStatus = {
  connected: boolean;
};

export type Tenant = {
  id: string;
  slug: string;
  name: string;
  plan: string;
};

export type GraphQLTenantsResponse = {
  data?: { tenants: Tenant[] };
  errors?: Array<{ message: string; path?: string[] }>;
};

export type TenantMeResponse = Tenant | { detail: string };

export type ApiError = {
  message: string;
  detail?: string;
  status?: number;
};
