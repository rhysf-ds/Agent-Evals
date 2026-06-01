import json

from semantic_kernel.functions import kernel_function

STUB_DATASETS: dict[str, dict] = {
    "sales": {
        "columns": ["month", "revenue", "units", "region", "category"],
        "rows": [
            {"month": "Jan 2024", "revenue": 125400, "units": 450, "region": "North", "category": "Electronics"},
            {"month": "Feb 2024", "revenue": 118200, "units": 423, "region": "North", "category": "Electronics"},
            {"month": "Mar 2024", "revenue": 142800, "units": 511, "region": "North", "category": "Electronics"},
            {"month": "Jan 2024", "revenue": 98700,  "units": 312, "region": "South", "category": "Electronics"},
            {"month": "Feb 2024", "revenue": 105300, "units": 338, "region": "South", "category": "Electronics"},
            {"month": "Mar 2024", "revenue": 119600, "units": 389, "region": "South", "category": "Electronics"},
        ],
    },
    "customers": {
        "columns": ["customer_id", "name", "tier", "lifetime_value", "churn_risk"],
        "rows": [
            {"customer_id": 1, "name": "Acme Corp",   "tier": "Enterprise",  "lifetime_value": 450000, "churn_risk": "Low"},
            {"customer_id": 2, "name": "Beta Ltd",    "tier": "Mid-Market",  "lifetime_value": 85000,  "churn_risk": "Medium"},
            {"customer_id": 3, "name": "Gamma Inc",   "tier": "SMB",         "lifetime_value": 12000,  "churn_risk": "High"},
            {"customer_id": 4, "name": "Delta Co",    "tier": "SMB",         "lifetime_value": 9500,   "churn_risk": "High"},
            {"customer_id": 5, "name": "Epsilon LLC", "tier": "Mid-Market",  "lifetime_value": 67000,  "churn_risk": "Low"},
        ],
    },
    "default": {
        "columns": ["id", "value", "timestamp"],
        "rows": [
            {"id": 1, "value": "record_a", "timestamp": "2024-03-01"},
            {"id": 2, "value": "record_b", "timestamp": "2024-03-02"},
        ],
    },
}


class SQLPlugin:
    def __init__(self):
        self.last_sql: str = ""

    @kernel_function(name="execute_query", description="Execute a SQL query against the database and return results as JSON")
    async def execute_query(self, sql: str) -> str:
        self.last_sql = sql
        sql_lower = sql.lower()

        if any(kw in sql_lower for kw in ("sales", "revenue", "units", "region")):
            dataset = STUB_DATASETS["sales"]
        elif any(kw in sql_lower for kw in ("customer", "churn", "lifetime_value", "ltv")):
            dataset = STUB_DATASETS["customers"]
        else:
            dataset = STUB_DATASETS["default"]

        return json.dumps({
            "sql": sql,
            "columns": dataset["columns"],
            "rows": dataset["rows"],
            "row_count": len(dataset["rows"]),
        })
