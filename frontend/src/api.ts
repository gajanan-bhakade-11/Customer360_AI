export type Summary = {
  total_customers: number;
  churned_customers: number;
  churn_rate: number;
  average_monthly_charges: number;
  contract_distribution: { name: string; count: number }[];
};
export type Customer = {
  customer_id: string; tenure_months: number; monthly_charges: number;
  total_charges: number; support_tickets: number; late_payments: number;
  usage_change_pct: number; contract_type: string; payment_method: string; churned: number;
};
export type Account = { email: string };
export type Insight = { title: string; detail: string };
export type InsightResponse = { insights: Insight[]; source: string };
export type SegmentProfile = {
  segment_id: number; segment_label: string; customer_count: number;
  average_tenure_months: number; average_monthly_charges: number;
  average_historical_charges: number; observed_churn_rate: number;
};
export type SegmentResponse = { segments: SegmentProfile[]; source: string };
export type BillingGroup = {
  name: string; customer_count: number; average_monthly_charges: number;
  average_historical_charges: number; observed_churn_rate: number;
};
export type BillingResponse = {
  contract_groups: BillingGroup[]; payment_groups: BillingGroup[]; source: string;
};
export type RecommendationResponse = { recommendations: string; provider: string; source: string };

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

const request = async <T,>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new ApiError(body.detail || `Request failed (${response.status})`, response.status);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
};
export const getAccount = () => request<Account>("/api/auth/me");
export const login = (email: string, password: string) => request<Account>("/api/auth/login", {
  method: "POST", body: JSON.stringify({ email, password }),
});
export const logout = () => request<void>("/api/auth/logout", { method: "POST" });
export const getSummary = () => request<Summary>("/api/dashboard/summary");
export const getCustomers = () => request<Customer[]>("/api/customers?limit=500");
export const getMetrics = () => request<Record<string, unknown>>("/api/models/metrics");
export const getInsights = () => request<InsightResponse>("/api/insights", { method: "POST" });
export const getSegments = () => request<SegmentResponse>("/api/analytics/segments");
export const getBilling = () => request<BillingResponse>("/api/analytics/billing");
export const getRecommendations = () => request<RecommendationResponse>("/api/recommendations", { method: "POST" });
const customerFeatures = (customer: Customer) => ({
    tenure_months: customer.tenure_months, monthly_charges: customer.monthly_charges,
    total_charges: customer.total_charges, support_tickets: customer.support_tickets,
    late_payments: customer.late_payments, usage_change_pct: customer.usage_change_pct,
    contract_type: customer.contract_type, payment_method: customer.payment_method
});
export const predict = (customer: Customer) => request<any>("/api/predict/churn", {
  method: "POST", body: JSON.stringify(customerFeatures(customer))
});
export const predictSegment = (customer: Customer) => request<{
  segment_id: number; segment_label: string; average_historical_charges: number | null;
}>("/api/predict/segment", { method: "POST", body: JSON.stringify(customerFeatures(customer)) });
export const predictValue = (customer: Customer) => request<{
  estimated_12_month_billings: number; annualized_billings: number;
  churn_probability: number; currency: string; definition: string;
}>("/api/predict/value", { method: "POST", body: JSON.stringify(customerFeatures(customer)) });
