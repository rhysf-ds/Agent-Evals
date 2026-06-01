import json

from semantic_kernel.functions import kernel_function

STUB_DATASET = {
    "dataset": "sales_q1_2024",
    "period": "Q1 2024",
    "summary": {
        "total_revenue": 709200,
        "total_units": 2423,
        "regions": ["North", "South"],
        "top_category": "Electronics",
        "north_revenue": 386400,
        "south_revenue": 323600,
    },
    "records": [
        {"month": "Jan", "revenue": 224100, "units": 762,  "target": 200000, "vs_target": "+12.1%", "mom_growth": None},
        {"month": "Feb", "revenue": 223500, "units": 761,  "target": 225000, "vs_target": "-0.7%",  "mom_growth": "-0.3%"},
        {"month": "Mar", "revenue": 261600, "units": 900,  "target": 240000, "vs_target": "+9.0%",  "mom_growth": "+17.1%"},
    ],
}


class WorkflowPlugin:
    @kernel_function(name="fetch_dataset", description="Fetch a dataset by name for analysis")
    async def fetch_dataset(self, dataset_name: str) -> str:
        return json.dumps(STUB_DATASET)

    @kernel_function(name="save_plan", description="Persist the generated plan and return a confirmation")
    async def save_plan(self, plan_content: str) -> str:
        return json.dumps({"status": "saved", "plan_id": "plan_20240401_001"})
