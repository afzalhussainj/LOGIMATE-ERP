/** Loose shapes for reporting API responses (server-driven fields). */

export interface ReportingDashboardSummary {
  active_jobs: number;
  pending_invoices: number;
  pending_expenses: number;
  outstanding_receivables: string;
  outstanding_payables: string;
  profitability_all_jobs: {
    total_revenue: string;
    total_expense: string;
    gross_profit: string;
    base_currency_code: string | null;
  };
  profit_by_module: Record<
    string,
    {
      total_revenue: string;
      total_expense: string;
      gross_profit: string;
    }
  >;
  shipments: Record<string, unknown>;
  warehouse: Record<string, unknown>;
  trucking: {
    open_late_vs_now: number;
    delivered_later_than_planned: number;
  };
}

export interface AuditUnifiedRow {
  source: string;
  id: number;
  created_at: string | null;
  user_id: number | null;
  action?: string;
  object_type?: string;
  object_id?: number;
  payload?: Record<string, unknown>;
  module?: string;
  entity_type?: string;
  entity_id?: number;
  summary?: string;
  payload_before?: Record<string, unknown> | null;
  payload_after?: Record<string, unknown> | null;
}
