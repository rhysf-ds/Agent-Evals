from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from evals.models import EvalReport, EvalResult

console = Console()


def print_case_result(result: EvalResult) -> None:
    status = "[bold green]PASS[/bold green]" if result.passed else "[bold red]FAIL[/bold red]"
    console.print(f"\n  {status}  [bold]{result.case_id}[/bold] — {result.description}")

    if result.error:
        console.print(f"       [red]Error: {result.error}[/red]")
        return

    # Assertion results
    for a in result.assertion_results:
        icon = "[green]✓[/green]" if a.passed else "[red]✗[/red]"
        console.print(f"       {icon} [dim]{a.name}:[/dim] {a.message}")

    # Judge scores
    for j in result.judge_scores:
        icon = "[green]✓[/green]" if j.passed else "[red]✗[/red]"
        color = "green" if j.score >= 4 else "yellow" if j.score >= 3 else "red"
        console.print(
            f"       {icon} [dim]{j.criterion}:[/dim] [{color}]{j.score:.1f}/5[/{color}] — {j.reasoning}"
        )

    # Trace summary
    spans = result.trace.spans
    if spans:
        span_summary = " → ".join(f"{s.agent}.{s.step}({s.duration_ms:.0f}ms)" for s in spans)
        console.print(f"       [dim]trace: {span_summary} | total {result.trace.total_duration_ms:.0f}ms[/dim]")


def print_report(report: EvalReport) -> None:
    console.print()

    table = Table(
        title=f"[bold]Suite: {report.suite}[/bold]",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold",
        min_width=45,
    )
    table.add_column("Metric", style="dim")
    table.add_column("Value", justify="right")

    pass_color = "green" if report.pass_rate >= 0.8 else "yellow" if report.pass_rate >= 0.6 else "red"

    table.add_row("Cases run", str(report.total))
    table.add_row("Passed", f"[green]{report.num_passed}[/green]")
    table.add_row("Failed", f"[red]{report.num_failed}[/red]" if report.num_failed else "0")
    table.add_row("Pass rate", f"[{pass_color}]{report.pass_rate:.0%}[/{pass_color}]")
    table.add_row("Avg latency", f"{report.avg_latency_ms():.0f}ms")

    table.add_section()
    for criterion in sorted(report.all_criteria()):
        avg = report.avg_judge_score(criterion)
        color = "green" if avg >= 4 else "yellow" if avg >= 3 else "red"
        table.add_row(f"Judge: {criterion}", f"[{color}]{avg:.2f}/5[/{color}]")

    console.print(table)
