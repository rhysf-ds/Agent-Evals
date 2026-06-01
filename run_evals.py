import argparse
import asyncio
from pathlib import Path

from rich.console import Console

from config import load_config
from evals.reporters.console_reporter import print_case_result, print_report
from evals.runner import EvalRunner

console = Console()

SUITES: dict[str, str] = {
    "sql":      "test_cases/sql_cases.yaml",
    "workflow": "test_cases/workflow_cases.yaml",
    "manager":  "test_cases/manager_cases.yaml",
}


async def run(suite: str, case_id: str | None) -> None:
    config = load_config()
    runner = EvalRunner(config)

    suites_to_run = SUITES if suite == "all" else {suite: SUITES[suite]}

    for suite_name, suite_path in suites_to_run.items():
        if not Path(suite_path).exists():
            console.print(f"[yellow]Skipping {suite_name}: {suite_path} not found[/yellow]")
            continue

        console.rule(f"[bold]{suite_name.upper()} SUITE[/bold]")
        report = await runner.run_suite(suite_path)

        for result in report.results:
            if case_id and result.case_id != case_id:
                continue
            print_case_result(result)

        if not case_id:
            print_report(report)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run agent evaluation suites")
    parser.add_argument(
        "--suite",
        choices=["sql", "workflow", "manager", "all"],
        default="all",
        help="Which suite to run (default: all)",
    )
    parser.add_argument(
        "--case",
        metavar="CASE_ID",
        default=None,
        help="Run a single case by ID (e.g. sql_001)",
    )
    args = parser.parse_args()

    asyncio.run(run(args.suite, args.case))


if __name__ == "__main__":
    main()
