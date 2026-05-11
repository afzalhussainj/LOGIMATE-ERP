"""
AgentActionRegistry — Phase 15 deterministic action registry.

Responsibilities:
  - Single source of truth for every agent-triggerable operation
  - Permission preflight  (checks RBAC; LLM never decides this)
  - Field validation preflight (checks required fields; no DB writes)
  - Available-action listing filtered by user permissions

This registry is separate from the Phase 13 ACTION_REGISTRY so both can
coexist during the phased migration.  The engine will eventually switch to
this registry exclusively.
"""

from __future__ import annotations

from apps.chatbot.actions.definitions import (
    ActionCategory,
    AgentActionDefinition,
    FieldSchema,
    RiskLevel,
)
from apps.foundation.permissions import user_has_permission_key


# ── Field schema helpers ──────────────────────────────────────────────── #

def _f(name: str, label: str, description: str, field_type: str = "string",
       required: bool = True, choices: tuple[str, ...] = ()) -> FieldSchema:
    return FieldSchema(
        name=name,
        label=label,
        description=description,
        field_type=field_type,
        required=required,
        choices=choices,
    )


# ── Registry class ────────────────────────────────────────────────────── #

class AgentActionRegistry:
    """Thread-safe singleton registry of all agent actions."""

    def __init__(self) -> None:
        self._registry: dict[str, AgentActionDefinition] = {}

    def register(self, action: AgentActionDefinition) -> None:
        self._registry[action.action_key] = action

    def get(self, action_key: str) -> AgentActionDefinition | None:
        return self._registry.get(action_key)

    def all(self) -> list[AgentActionDefinition]:
        return list(self._registry.values())

    # ── Preflight: permissions ──────────────────────────────────────── #

    def check_permissions(self, user, action_key: str) -> dict:
        """
        Permission preflight — deterministic RBAC gate.

        Returns {"allowed": bool, "reason": str, "missing_permission": str|None}
        The LLM is never consulted here.
        """
        action = self.get(action_key)
        if not action:
            return {
                "allowed": False,
                "reason": f"Unknown action: {action_key}",
                "missing_permission": None,
            }
        for perm_key in action.required_permissions:
            if not user_has_permission_key(user, perm_key):
                return {
                    "allowed": False,
                    "reason": f"Missing permission: {perm_key}",
                    "missing_permission": perm_key,
                }
        return {"allowed": True, "reason": "", "missing_permission": None}

    # ── Preflight: required fields ──────────────────────────────────── #

    def check_required_fields(self, action_key: str, payload: dict) -> dict:
        """
        Field validation preflight — does not execute or touch the DB.

        Returns {"valid": bool, "missing_fields": list[dict]}
        """
        action = self.get(action_key)
        if not action:
            return {
                "valid": False,
                "missing_fields": [],
                "error": f"Unknown action: {action_key}",
            }
        missing = [
            {
                "name": f.name,
                "label": f.label,
                "description": f.description,
                "field_type": f.field_type,
                "choices": list(f.choices),
            }
            for f in action.required_fields
            if not payload.get(f.name, "")
        ]
        return {"valid": len(missing) == 0, "missing_fields": missing}

    # ── User-scoped listing ─────────────────────────────────────────── #

    def get_available_for_user(self, user) -> list[AgentActionDefinition]:
        """Return only actions the requesting user is permitted to invoke."""
        return [
            action
            for action in self._registry.values()
            if self.check_permissions(user, action.action_key)["allowed"]
        ]


# ── Singleton instance + registrations ───────────────────────────────── #

AGENT_ACTION_REGISTRY = AgentActionRegistry()

_r = AGENT_ACTION_REGISTRY.register  # shorthand

# ── 1. Read-only actions (no confirmation required) ─────────────────── #

_r(AgentActionDefinition(
    action_key="get_job_summary",
    display_name="Get Job Summary",
    description="Retrieve summary details for a specific job number.",
    module="foundation",
    entity_type="Job",
    category=ActionCategory.READ_ONLY,
    risk_level=RiskLevel.LOW,
    required_permissions=("foundation.jobs.read",),
    required_fields=(
        _f("job_no", "Job Number", "The job number to look up, e.g. J-2024-001"),
    ),
    optional_fields=(),
))

_r(AgentActionDefinition(
    action_key="get_job_profitability",
    display_name="Get Job Profitability",
    description="Show revenue, costs, and margin for a specific job.",
    module="opfinance",
    entity_type="Job",
    category=ActionCategory.READ_ONLY,
    risk_level=RiskLevel.LOW,
    required_permissions=("opfinance.profitability.read",),
    required_fields=(
        _f("job_no", "Job Number", "The job number to analyse, e.g. J-2024-001"),
    ),
    optional_fields=(),
))

# ── 2. Report-generation actions (no confirmation required) ──────────── #

_r(AgentActionDefinition(
    action_key="generate_ledger_report",
    display_name="Generate Ledger Report",
    description="Generate a general-ledger report for a date range.",
    module="accounts",
    entity_type="LedgerEntry",
    category=ActionCategory.REPORT_GENERATION,
    risk_level=RiskLevel.LOW,
    required_permissions=("accounts.read",),
    required_fields=(
        _f("date_from", "Date From", "Start date in YYYY-MM-DD format", field_type="date"),
        _f("date_to", "Date To", "End date in YYYY-MM-DD format", field_type="date"),
    ),
    optional_fields=(
        _f("account_code", "Account Code",
           "Filter to a specific account code", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="generate_job_status_report",
    display_name="Generate Job Status Report",
    description="Summarise jobs grouped by status for a given date range.",
    module="foundation",
    entity_type="Job",
    category=ActionCategory.REPORT_GENERATION,
    risk_level=RiskLevel.LOW,
    required_permissions=("foundation.jobs.read",),
    required_fields=(),
    optional_fields=(
        _f("status", "Job Status",
           "Filter by status: open, in_progress, completed, cancelled",
           required=False,
           choices=("open", "in_progress", "completed", "cancelled")),
        _f("date_from", "Date From", "Start date YYYY-MM-DD",
           field_type="date", required=False),
        _f("date_to", "Date To", "End date YYYY-MM-DD",
           field_type="date", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="generate_invoice_history_report",
    display_name="Generate Invoice History Report",
    description="List invoices with totals, filtered by party and/or date range.",
    module="opfinance",
    entity_type="Invoice",
    category=ActionCategory.REPORT_GENERATION,
    risk_level=RiskLevel.LOW,
    required_permissions=("opfinance.invoice.read",),
    required_fields=(),
    optional_fields=(
        _f("party_name", "Party Name",
           "Filter to invoices for this customer/vendor", required=False),
        _f("date_from", "Date From", "Start date YYYY-MM-DD",
           field_type="date", required=False),
        _f("date_to", "Date To", "End date YYYY-MM-DD",
           field_type="date", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="generate_outstanding_statement",
    display_name="Generate Outstanding Statement",
    description="Show the outstanding invoice balance for a specific party, grouped by currency.",
    module="opfinance",
    entity_type="Invoice",
    category=ActionCategory.REPORT_GENERATION,
    risk_level=RiskLevel.LOW,
    required_permissions=("opfinance.invoice.read",),
    required_fields=(
        _f("party_name", "Party Name",
           "Customer or vendor name to check balance for"),
    ),
    optional_fields=(),
))

_r(AgentActionDefinition(
    action_key="generate_warehouse_stock_report",
    display_name="Generate Warehouse Stock Report",
    description="Show current stock balances in the warehouse, optionally filtered by job, item, or location.",
    module="warehouse",
    entity_type="WarehouseStockBalance",
    category=ActionCategory.REPORT_GENERATION,
    risk_level=RiskLevel.LOW,
    required_permissions=("warehouse.read",),
    required_fields=(),
    optional_fields=(
        _f("job_no", "Job Number",
           "Filter to a specific job number", required=False),
        _f("item_description", "Item Description",
           "Filter by item description keyword", required=False),
        _f("location_code", "Location Code",
           "Filter by warehouse location code", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="generate_trucking_trip_report",
    display_name="Generate Trucking Trip Report",
    description="List trucking trips, optionally filtered by job, container, driver, status, or date.",
    module="trucking",
    entity_type="TruckingTrip",
    category=ActionCategory.REPORT_GENERATION,
    risk_level=RiskLevel.LOW,
    required_permissions=("trucking.read",),
    required_fields=(),
    optional_fields=(
        _f("job_no", "Job Number",
           "Filter to a specific job number", required=False),
        _f("container_no", "Container Number",
           "Filter by container number", required=False),
        _f("driver_name", "Driver Name",
           "Filter by driver name keyword", required=False),
        _f("status", "Trip Status",
           "Filter by status: assigned, picked_up, in_transit, delivered, completed",
           required=False,
           choices=("assigned", "picked_up", "in_transit", "delivered", "completed")),
        _f("date_from", "Date From", "Start date YYYY-MM-DD",
           field_type="date", required=False),
        _f("date_to", "Date To", "End date YYYY-MM-DD",
           field_type="date", required=False),
    ),
))

# ── 3. Sensitive actions (confirmation required) — Phase 20 executors ── #

_r(AgentActionDefinition(
    action_key="create_air_import_hawb",
    display_name="Create Air Import HAWB",
    description="Create a new House Airwaybill under an existing Master Airwaybill.",
    module="air_import",
    entity_type="AirImportHAWB",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("air_import.write",),
    required_fields=(
        _f("mawb_no", "MAWB Number", "Master Airwaybill number, e.g. MH-2024-001"),
        _f("hawb_no", "HAWB Number", "House Airwaybill number to assign, e.g. HW-2024-001"),
        _f("consignee_name", "Consignee Name",
           "Name of the consignee party (must exist in the system)"),
    ),
    optional_fields=(
        _f("shipper_name", "Shipper Name",
           "Name of the shipper party", required=False),
        _f("weight", "Gross Weight (kg)",
           "Gross weight in kilograms", field_type="decimal", required=False),
        _f("pieces", "Pieces",
           "Number of pieces in the shipment", field_type="integer", required=False),
        _f("commodity", "Commodity",
           "Commodity description", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="create_air_export_hawb",
    display_name="Create Air Export HAWB",
    description="Create a new House Airwaybill under an existing Air Export Master Airwaybill.",
    module="air_export",
    entity_type="AirExportHAWB",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("air_export.write",),
    required_fields=(
        _f("mawb_no", "MAWB Number", "Air export MAWB number, e.g. MX-2024-001"),
        _f("hawb_no", "HAWB Number", "House Airwaybill number to assign"),
        _f("consignee_name", "Consignee Name",
           "Name of the consignee party (must exist in the system)"),
    ),
    optional_fields=(
        _f("shipper_name", "Shipper Name",
           "Name of the shipper party", required=False),
        _f("weight", "Gross Weight (kg)",
           "Gross weight in kilograms", field_type="decimal", required=False),
        _f("pieces", "Pieces",
           "Number of pieces in the shipment", field_type="integer", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="create_sea_import_hbl",
    display_name="Create Sea Import HBL",
    description="Create a new House Bill of Lading under an existing Master Bill of Lading.",
    module="sea_import",
    entity_type="SeaImportHBL",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("sea_import.write",),
    required_fields=(
        _f("mbl_no", "MBL Number", "Master Bill of Lading number"),
        _f("hbl_no", "HBL Number", "House Bill of Lading number to assign"),
        _f("shipper_name", "Shipper Name",
           "Name of the shipper party (must exist in the system)"),
        _f("consignee_name", "Consignee Name",
           "Name of the consignee party (must exist in the system)"),
    ),
    optional_fields=(
        _f("gross_weight", "Gross Weight (kg)",
           "Gross weight in kilograms", field_type="decimal", required=False),
        _f("packages", "Packages",
           "Number of packages", field_type="integer", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="create_sea_export_booking",
    display_name="Create Sea Export Booking",
    description="Create a new sea export booking with an auto-generated job.",
    module="sea_export",
    entity_type="SeaExportBooking",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("sea_export.write",),
    required_fields=(
        _f("customer_name", "Customer Name",
           "Customer party name (must exist in the system)"),
        _f("shipper_name", "Shipper Name",
           "Shipper party name (must exist in the system)"),
        _f("pol_code", "Port of Loading Code",
           "Port of loading code, e.g. SGSIN"),
        _f("pod_code", "Port of Discharge Code",
           "Port of discharge code, e.g. PKKAR"),
        _f("booking_date", "Booking Date",
           "Booking date in YYYY-MM-DD format", field_type="date"),
    ),
    optional_fields=(
        _f("freight_type", "Freight Type",
           "prepaid or collect", required=False,
           choices=("prepaid", "collect")),
        _f("service_type", "Service Type",
           "fcl or lcl", required=False,
           choices=("fcl", "lcl")),
        _f("incoterms", "Incoterms",
           "Incoterms code, e.g. FOB, CIF, EXW", required=False),
        _f("notes", "Notes", "Booking notes", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="update_shipment_status",
    display_name="Update Shipment Status",
    description=(
        "Change the status of a shipment document "
        "(Air Import HAWB, Air Export HAWB, or Trucking Trip)."
    ),
    module="foundation",
    entity_type="Shipment",
    category=ActionCategory.STATUS_CHANGE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("air_import.write",),
    required_fields=(
        _f("module", "Module",
           "The module: air_import, air_export, or trucking",
           choices=("air_import", "air_export", "trucking")),
        _f("reference_no", "Reference Number",
           "HAWB number (air) or trip number (trucking)"),
        _f("new_status", "New Status",
           "air_import: created/arrived/delivered  "
           "air_export: draft/booked/shipped/completed  "
           "trucking: assigned/picked_up/in_transit/delivered/completed"),
    ),
    optional_fields=(
        _f("notes", "Notes", "Optional status-change notes", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="create_trucking_trip",
    display_name="Create Trucking Trip",
    description="Create a new trucking trip for an existing trucking job.",
    module="trucking",
    entity_type="TruckingTrip",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("trucking.write",),
    required_fields=(
        _f("job_no", "Job Number", "The trucking job number"),
        _f("container_no", "Container Number", "Container number for this trip"),
        _f("truck_no", "Truck Number", "Vehicle/truck registration number"),
        _f("driver_name", "Driver Name", "Driver full name (must exist in the system)"),
        _f("pickup_location", "Pickup Location", "Pickup address or location description"),
        _f("delivery_location", "Delivery Location", "Delivery address or location description"),
    ),
    optional_fields=(
        _f("planned_dispatch_at", "Planned Dispatch",
           "Planned dispatch date/time ISO format", required=False),
        _f("notes", "Notes", "Trip notes", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="create_warehouse_inward",
    display_name="Create Warehouse Inward",
    description="Record a warehouse inward (goods receipt) for a warehouse job.",
    module="warehouse",
    entity_type="WarehouseInward",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("warehouse.write",),
    required_fields=(
        _f("job_no", "Job Number", "The warehouse job number"),
        _f("inward_date", "Inward Date", "Goods receipt date YYYY-MM-DD", field_type="date"),
        _f("item_description", "Item Description", "Description of goods being received"),
        _f("quantity", "Quantity", "Number of units received", field_type="integer"),
        _f("location_code", "Location Code", "Warehouse location code, e.g. A-01"),
    ),
    optional_fields=(
        _f("weight_kg", "Weight (kg)",
           "Weight in kilograms", field_type="decimal", required=False),
        _f("cbm", "CBM",
           "Volume in cubic metres", field_type="decimal", required=False),
        _f("packages", "Packages",
           "Number of packages/cartons", field_type="integer", required=False),
        _f("notes", "Notes", "Inward notes", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="create_invoice",
    display_name="Create Invoice",
    description="Create a new sales invoice linked to a job.",
    module="opfinance",
    entity_type="Invoice",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.HIGH,
    required_permissions=("opfinance.invoice.write",),
    required_fields=(
        _f("job_no", "Job Number", "The job this invoice belongs to"),
        _f("party_name", "Party Name",
           "Customer or vendor name (must exist in the system)"),
        _f("amount", "Amount", "Invoice amount", field_type="decimal"),
        _f("currency", "Currency", "3-letter currency code, e.g. USD",
           choices=("USD", "EUR", "GBP", "PKR", "AED")),
    ),
    optional_fields=(
        _f("description", "Description",
           "Invoice description or narration", required=False),
        _f("due_date", "Due Date", "Due date YYYY-MM-DD",
           field_type="date", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="create_expense",
    display_name="Create Expense",
    description="Record an operational expense against a job.",
    module="opfinance",
    entity_type="Expense",
    category=ActionCategory.CREATE,
    risk_level=RiskLevel.MEDIUM,
    required_permissions=("opfinance.expense.write",),
    required_fields=(
        _f("job_no", "Job Number", "The job this expense belongs to"),
        _f("category", "Expense Category",
           "Expense category, e.g. freight, handling, customs"),
        _f("amount", "Amount", "Expense amount", field_type="decimal"),
        _f("currency", "Currency", "3-letter currency code, e.g. USD",
           choices=("USD", "EUR", "GBP", "PKR", "AED")),
    ),
    optional_fields=(
        _f("description", "Description",
           "Expense description", required=False),
        _f("vendor_name", "Vendor Name",
           "Vendor or supplier name", required=False),
    ),
))

_r(AgentActionDefinition(
    action_key="post_voucher",
    display_name="Post Accounting Voucher",
    description="Post a double-entry accounting voucher to the general ledger.",
    module="accounts",
    entity_type="Voucher",
    category=ActionCategory.POST,
    risk_level=RiskLevel.CRITICAL,
    required_permissions=("accounts.write",),
    required_fields=(
        _f("voucher_type", "Voucher Type",
           "Type: journal, payment, receipt, contra",
           choices=("journal", "payment", "receipt", "contra")),
        _f("amount", "Amount", "Voucher total amount", field_type="decimal"),
        _f("debit_account", "Debit Account Code",
           "Account code to debit, e.g. 1001"),
        _f("credit_account", "Credit Account Code",
           "Account code to credit, e.g. 2001"),
        _f("date", "Voucher Date", "Voucher date YYYY-MM-DD", field_type="date"),
    ),
    optional_fields=(
        _f("narration", "Narration",
           "Voucher description or narration", required=False),
        _f("reference", "Reference",
           "External reference number", required=False),
    ),
))
