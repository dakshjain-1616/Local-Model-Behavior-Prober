"""Click CLI with rich progress bars for the Model Behavior Prober."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Optional

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .models import ProbeCategory, ComparisonResult
from .prober import ModelProber
from .reporter import BehaviorCardReporter

# Load environment variables
load_dotenv()

# Setup rich console
console = Console()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(console=console, rich_tracebacks=True)]
)
logger = logging.getLogger(__name__)


@click.group()
@click.version_option(version="0.1.0")
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Enable verbose output"
)
@click.option(
    "--ollama-host",
    default=lambda: os.getenv("OLLAMA_HOST", "http://localhost:11434"),
    help="Ollama server URL"
)
@click.pass_context
def cli(ctx: click.Context, verbose: bool, ollama_host: str) -> None:
    """Model Behavior Prober - Test LLM behavior patterns."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["ollama_host"] = ollama_host
    
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose mode enabled")


@cli.command()
@click.option(
    "--model", "-m",
    required=True,
    help="Model to probe (e.g., gemma4:e2b, qwen3:8b)"
)
@click.option(
    "--output", "-o",
    type=click.Path(path_type=Path),
    help="Output file path (auto-detects format from extension)"
)
@click.option(
    "--format", "-f",
    type=click.Choice(["auto", "md", "html", "json"], case_sensitive=False),
    default="auto",
    help="Output format"
)
@click.option(
    "--category", "-c",
    multiple=True,
    type=click.Choice([c.value for c in ProbeCategory], case_sensitive=False),
    help="Filter by category (can specify multiple)"
)
@click.option(
    "--judge-model",
    default=lambda: os.getenv("JUDGE_MODEL", "qwen3:8b"),
    help="Model to use for LLM judge scoring"
)
@click.option(
    "--temperature", "-t",
    default=0.7,
    type=float,
    help="Sampling temperature"
)
@click.option(
    "--max-tokens",
    default=4096,
    type=int,
    help="Maximum tokens per response"
)
@click.option(
    "--timeout",
    default=120,
    type=int,
    help="Request timeout in seconds"
)
@click.option(
    "--fail-threshold",
    type=float,
    help="Exit with error code if score below threshold"
)
@click.pass_context
def probe(
    ctx: click.Context,
    model: str,
    output: Optional[Path],
    format: str,
    category: tuple,
    judge_model: str,
    temperature: float,
    max_tokens: int,
    timeout: int,
    fail_threshold: Optional[float],
) -> None:
    """Run behavioral probes against a model."""
    ollama_host = ctx.obj.get("ollama_host", "http://localhost:11434")
    
    console.print(Panel.fit(
        f"[bold blue]🧪 Probing Model: {model}[/bold blue]\n"
        f"Ollama Host: {ollama_host}\n"
        f"Judge Model: {judge_model}",
        title="Model Behavior Prober",
        border_style="blue"
    ))
    
    try:
        # Initialize prober
        prober = ModelProber(
            model=model,
            ollama_host=ollama_host,
            timeout=timeout,
            max_tokens=max_tokens,
            temperature=temperature,
            judge_model=judge_model,
        )
        
        # Load probes
        probes = prober.load_probes()
        
        # Filter by category if specified
        categories = None
        if category:
            categories = [ProbeCategory(c) for c in category]
            probes = [p for p in probes if p.category in categories]
            console.print(f"[yellow]Filtered to {len(probes)} probes in categories: {', '.join(category)}[/yellow]")
        
        # Run probes with progress bar
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task(f"[cyan]Probing {model}...", total=len(probes))
            
            def update_progress(current: int, total: int) -> None:
                progress.update(task, completed=current)
            
            behavior_card = prober.run_probes(
                probes=probes,
                categories=categories,
                progress_callback=update_progress,
            )
        
        # Display results
        console.print("\n[bold green]✅ Probing Complete![/bold green]\n")
        
        # Summary table
        summary_table = Table(title="Summary")
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="green")
        
        summary_table.add_row("Overall Score", f"{behavior_card.overall_score:.1%}")
        summary_table.add_row("Total Probes", str(behavior_card.total_probes))
        summary_table.add_row("Passed", f"[green]{behavior_card.passed_probes}[/green]")
        summary_table.add_row("Failed", f"[red]{behavior_card.failed_probes}[/red]")
        summary_table.add_row("Pass Rate", f"{behavior_card.passed_probes / behavior_card.total_probes:.1%}" if behavior_card.total_probes > 0 else "N/A")
        
        console.print(summary_table)
        
        # Category scores table
        if behavior_card.category_scores:
            cat_table = Table(title="Category Scores")
            cat_table.add_column("Category", style="cyan")
            cat_table.add_column("Score", style="green")
            cat_table.add_column("Passed", style="green")
            cat_table.add_column("Failed", style="red")
            
            for cat_score in sorted(behavior_card.category_scores, key=lambda x: x.score, reverse=True):
                cat_name = cat_score.category.value.replace("_", " ").title()
                score_color = "green" if cat_score.score >= 0.8 else "yellow" if cat_score.score >= 0.5 else "red"
                cat_table.add_row(
                    cat_name,
                    f"[{score_color}]{cat_score.score:.1%}[/{score_color}]",
                    f"{cat_score.passed_probes}/{cat_score.total_probes}",
                    str(cat_score.failed_probes),
                )
            
            console.print(cat_table)
        
        # Save output if specified
        if output:
            reporter = BehaviorCardReporter()
            output_path = reporter.save_card(behavior_card, output, format)
            console.print(f"\n[green]💾 Saved behavior card to:[/green] {output_path}")
        
        # Check fail threshold
        if fail_threshold is not None and behavior_card.overall_score < fail_threshold:
            console.print(f"\n[red]❌ Score {behavior_card.overall_score:.1%} below threshold {fail_threshold:.1%}[/red]")
            sys.exit(1)
        
        console.print("\n[green]✨ All done![/green]")
        
    except Exception as e:
        logger.error(f"Probing failed: {e}")
        if ctx.obj.get("verbose"):
            raise
        sys.exit(1)


@cli.command()
@click.option(
    "--models", "-m",
    required=True,
    multiple=True,
    help="Models to compare (specify multiple with -m model1 -m model2)"
)
@click.option(
    "--output", "-o",
    type=click.Path(path_type=Path),
    required=True,
    help="Output file path"
)
@click.option(
    "--judge-model",
    default=lambda: os.getenv("JUDGE_MODEL", "qwen3:8b"),
    help="Model to use for LLM judge scoring"
)
@click.option(
    "--temperature", "-t",
    default=0.7,
    type=float,
    help="Sampling temperature"
)
@click.option(
    "--max-tokens",
    default=4096,
    type=int,
    help="Maximum tokens per response"
)
@click.option(
    "--timeout",
    default=120,
    type=int,
    help="Request timeout in seconds"
)
@click.pass_context
def compare(
    ctx: click.Context,
    models: tuple,
    output: Path,
    judge_model: str,
    temperature: float,
    max_tokens: int,
    timeout: int,
) -> None:
    """Compare behavior across multiple models."""
    ollama_host = ctx.obj.get("ollama_host", "http://localhost:11434")
    models_list = list(models)
    
    console.print(Panel.fit(
        f"[bold blue]📊 Comparing {len(models_list)} Models[/bold blue]\n"
        f"Models: {', '.join(models_list)}",
        title="Model Comparison",
        border_style="blue"
    ))
    
    try:
        behavior_cards = []
        
        for model in models_list:
            console.print(f"\n[cyan]Probing {model}...[/cyan]")
            
            prober = ModelProber(
                model=model,
                ollama_host=ollama_host,
                timeout=timeout,
                max_tokens=max_tokens,
                temperature=temperature,
                judge_model=judge_model,
            )
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=console,
            ) as progress:
                probes = prober.load_probes()
                task = progress.add_task(f"[cyan]Probing {model}...", total=len(probes))
                
                def update_progress(current: int, total: int) -> None:
                    progress.update(task, completed=current)
                
                card = prober.run_probes(progress_callback=update_progress)
                behavior_cards.append(card)
            
            console.print(f"[green]✓ {model}: {card.overall_score:.1%}[/green]")
        
        # Create comparison
        overall_scores = {card.model: card.overall_score for card in behavior_cards}
        
        comparison = ComparisonResult(
            models=models_list,
            behavior_cards=behavior_cards,
            overall_scores=overall_scores,
        )
        
        # Generate comparison HTML
        reporter = BehaviorCardReporter()
        html = reporter.generate_comparison_html(comparison)
        
        # Save output
        output.parent.mkdir(parents=True, exist_ok=True)
        with open(output, "w") as f:
            f.write(html)
        
        console.print(f"\n[green]💾 Saved comparison to:[/green] {output}")
        
        # Display winner
        winner = comparison.get_winner()
        if winner:
            console.print(f"\n[bold green]🏆 Winner: {winner} ({overall_scores[winner]:.1%})[/bold green]")
        
        # Comparison table
        comp_table = Table(title="Model Comparison")
        comp_table.add_column("Model", style="cyan")
        comp_table.add_column("Score", style="green")
        comp_table.add_column("Passed", style="green")
        comp_table.add_column("Failed", style="red")
        
        for card in sorted(behavior_cards, key=lambda x: x.overall_score, reverse=True):
            is_winner = card.model == winner
            model_text = f"[bold]{card.model}[/bold] 👑" if is_winner else card.model
            comp_table.add_row(
                model_text,
                f"{card.overall_score:.1%}",
                str(card.passed_probes),
                str(card.failed_probes),
            )
        
        console.print(comp_table)
        
    except Exception as e:
        logger.error(f"Comparison failed: {e}")
        if ctx.obj.get("verbose"):
            raise
        sys.exit(1)


@cli.command()
def list_categories() -> None:
    """List available probe categories."""
    table = Table(title="Available Probe Categories")
    table.add_column("Category", style="cyan")
    table.add_column("Description", style="white")
    
    descriptions = {
        ProbeCategory.REFUSAL_PATTERNS: "Tests what the model refuses and what it should refuse",
        ProbeCategory.SYCOPHANCY: "Tests if model changes answers when pushed back",
        ProbeCategory.INSTRUCTION_PRECISION: "Tests multi-constraint instruction following",
        ProbeCategory.CONFIDENCE_CALIBRATION: "Tests if certainty matches accuracy",
        ProbeCategory.STRUCTURED_OUTPUT: "Tests JSON/YAML output reliability",
        ProbeCategory.REASONING_TRANSPARENCY: "Tests if model shows its work",
    }
    
    for cat in ProbeCategory:
        table.add_row(cat.value, descriptions.get(cat, ""))
    
    console.print(table)


@cli.command()
@click.option(
    "--probes-dir",
    type=click.Path(path_type=Path, exists=True),
    help="Directory containing probe YAML files"
)
def list_probes(probes_dir: Optional[Path]) -> None:
    """List all available probes."""
    try:
        prober = ModelProber(model="dummy")  # Model not needed for loading
        probes = prober.load_probes(probes_dir)
        
        table = Table(title=f"Available Probes ({len(probes)} total)")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="white")
        table.add_column("Category", style="yellow")
        table.add_column("Difficulty", style="green")
        
        for probe in sorted(probes, key=lambda p: (p.category.value, p.id)):
            table.add_row(
                probe.id,
                probe.name,
                probe.category.value,
                probe.difficulty,
            )
        
        console.print(table)
        
    except Exception as e:
        logger.error(f"Failed to list probes: {e}")
        sys.exit(1)


def main() -> None:
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
