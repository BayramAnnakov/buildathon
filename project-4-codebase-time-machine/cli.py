#!/usr/bin/env python3

import click
import os
import sys
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.markdown import Markdown
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from git_analyzer import GitAnalyzer
from semantic_engine import SemanticEngine
from embeddings import VectorStore
from database import get_db_session, DatabaseManager, init_db
from models import Repository, Commit

console = Console()

def init_services():
    """Initialize services with API key check"""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        console.print("[red]Error: OPENAI_API_KEY environment variable not set[/red]")
        console.print("Please set your OpenAI API key:")
        console.print("  export OPENAI_API_KEY='your-api-key-here'")
        sys.exit(1)
    
    init_db()
    return SemanticEngine(api_key), VectorStore(api_key)

@click.group()
def cli():
    """Codebase Time Machine - Navigate any codebase through time"""
    pass

@cli.command()
@click.argument('repo_url')
@click.option('--max-commits', default=500, help='Maximum number of commits to analyze')
@click.option('--analyze-ai', is_flag=True, help='Perform AI analysis on commits')
def analyze(repo_url, max_commits, analyze_ai):
    """Analyze a git repository"""
    console.print(f"[bold cyan]Analyzing repository:[/bold cyan] {repo_url}")
    
    analyzer = GitAnalyzer()
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Clone repository
        task = progress.add_task("Cloning repository...", total=None)
        try:
            repo_path = analyzer.clone_repo(repo_url)
            progress.update(task, description="Repository cloned successfully")
        except Exception as e:
            console.print(f"[red]Error cloning repository: {e}[/red]")
            return
        
        # Analyze commits
        progress.update(task, description="Analyzing commits...")
        commits = analyzer.analyze_commits(max_commits=max_commits)
        progress.update(task, description=f"Analyzed {len(commits)} commits")
        
        # Save to database
        progress.update(task, description="Saving to database...")
        with get_db_session() as db:
            repo_name = repo_url.split("/")[-1].replace(".git", "")
            repo = DatabaseManager.create_repository(db, repo_url, repo_name)
            DatabaseManager.save_commits(db, repo.id, commits)
            
            # Update repository stats
            contributors = analyzer.get_contributors()
            repo.total_commits = len(commits)
            repo.total_contributors = len(contributors)
            db.commit()
            
            repo_id = repo.id
        
        # AI Analysis (optional)
        if analyze_ai:
            semantic_engine, vector_store = init_services()
            
            progress.update(task, description="Performing AI analysis...")
            analyzed_count = 0
            
            for i, commit in enumerate(commits[:50]):  # Analyze first 50
                if i % 10 == 0:
                    progress.update(task, description=f"AI Analysis: {i}/{min(50, len(commits))} commits")
                
                try:
                    # Get diff
                    changes = analyzer.get_diff(commit.hash)
                    diff_text = "\n".join([c.diff for c in changes[:3]])
                    
                    # Analyze with AI
                    analysis = semantic_engine.analyze_commit(
                        commit.message,
                        diff_text,
                        commit.files_changed
                    )
                    
                    # Update in database
                    with get_db_session() as db:
                        db_commit = db.query(Commit).filter(
                            Commit.repository_id == repo_id,
                            Commit.hash == commit.hash
                        ).first()
                        
                        if db_commit:
                            DatabaseManager.update_commit_analysis(
                                db,
                                db_commit.id,
                                analysis.get("summary", ""),
                                analysis.get("business_impact", ""),
                                analysis.get("patterns", [])
                            )
                    
                    analyzed_count += 1
                except Exception as e:
                    console.print(f"[yellow]Warning: Failed to analyze commit {commit.hash[:8]}: {e}[/yellow]")
            
            progress.update(task, description=f"AI analysis complete: {analyzed_count} commits")
            
            # Index in vector store
            progress.update(task, description="Building search index...")
            with get_db_session() as db:
                commits_data = [
                    {
                        "hash": c.hash,
                        "message": c.message,
                        "author": c.author,
                        "date": c.date.isoformat() if c.date else "",
                        "files_changed": c.files_changed or [],
                        "semantic_summary": c.semantic_summary or "",
                        "business_impact": c.business_impact or "",
                        "patterns_introduced": c.patterns_introduced or []
                    }
                    for c in db.query(Commit).filter(Commit.repository_id == repo_id).all()
                ]
            
            indexed = vector_store.index_commits(repo_name, commits_data)
            progress.update(task, description=f"Indexed {indexed} commits for search")
    
    # Display summary
    console.print("\n[bold green]Analysis Complete![/bold green]\n")
    
    # Create summary table
    table = Table(title="Repository Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Repository", repo_name)
    table.add_row("Total Commits", str(len(commits)))
    table.add_row("Contributors", str(len(contributors)))
    table.add_row("Date Range", f"{commits[-1].date.strftime('%Y-%m-%d')} to {commits[0].date.strftime('%Y-%m-%d')}")
    
    if analyze_ai:
        table.add_row("AI Analyzed", f"{analyzed_count} commits")
        table.add_row("Search Index", f"{indexed} documents")
    
    console.print(table)
    
    # Top contributors
    console.print("\n[bold]Top Contributors:[/bold]")
    top_contributors = sorted(
        [(name, data["commits"]) for name, data in contributors.items()],
        key=lambda x: x[1],
        reverse=True
    )[:5]
    
    for name, commit_count in top_contributors:
        console.print(f"  • {name}: {commit_count} commits")
    
    analyzer.cleanup()

@cli.command()
@click.argument('repository_name')
@click.argument('question')
def query(repository_name, question):
    """Ask questions about a repository's history"""
    semantic_engine, vector_store = init_services()
    
    console.print(f"[bold cyan]Searching for answer...[/bold cyan]\n")
    
    # Search for repository
    with get_db_session() as db:
        repo = db.query(Repository).filter(
            Repository.name.like(f"%{repository_name}%")
        ).first()
        
        if not repo:
            console.print(f"[red]Repository '{repository_name}' not found[/red]")
            console.print("Use 'codetimemachine list' to see available repositories")
            return
        
        # Search for relevant commits
        search_results = vector_store.search_commits(repo.name, question, n_results=10)
        
        if not search_results:
            console.print("[yellow]No relevant commits found. Make sure the repository has been analyzed with --analyze-ai flag[/yellow]")
            return
        
        # Get commit details
        relevant_commits = []
        for result in search_results:
            commit = db.query(Commit).filter(
                Commit.repository_id == repo.id,
                Commit.hash.like(f"{result['metadata'].get('hash', '')}%")
            ).first()
            
            if commit:
                relevant_commits.append({
                    "hash": commit.hash,
                    "date": commit.date.isoformat() if commit.date else "",
                    "author": commit.author,
                    "message": commit.message,
                    "files_changed": commit.files_changed or [],
                    "semantic_summary": commit.semantic_summary or ""
                })
        
        # Generate answer
        repo_context = {
            "total_commits": repo.total_commits,
            "total_contributors": repo.total_contributors
        }
        
        with console.status("[bold green]Generating answer..."):
            answer = semantic_engine.answer_evolution_question(
                question,
                relevant_commits,
                repo_context
            )
        
        # Save query
        DatabaseManager.save_query(
            db,
            repo.id,
            question,
            answer,
            [c["hash"] for c in relevant_commits[:5]]
        )
    
    # Display answer
    console.print(Panel(Markdown(answer), title="Answer", border_style="green"))
    
    # Show relevant commits
    if relevant_commits:
        console.print("\n[bold]Relevant Commits:[/bold]")
        for commit in relevant_commits[:5]:
            date = datetime.fromisoformat(commit["date"]).strftime("%Y-%m-%d") if commit["date"] else "Unknown"
            console.print(f"\n  [cyan]{commit['hash'][:8]}[/cyan] - {date} by {commit['author']}")
            console.print(f"  {commit['message'][:100]}")

@cli.command()
@click.argument('repository_name')
def insights(repository_name):
    """Generate insights about a repository"""
    semantic_engine, _ = init_services()
    
    with get_db_session() as db:
        repo = db.query(Repository).filter(
            Repository.name.like(f"%{repository_name}%")
        ).first()
        
        if not repo:
            console.print(f"[red]Repository '{repository_name}' not found[/red]")
            return
        
        console.print(f"[bold cyan]Generating insights for {repo.name}...[/bold cyan]\n")
        
        # Get repository stats
        commits = db.query(Commit).filter(Commit.repository_id == repo.id).all()
        
        # Calculate stats
        contributors = {}
        file_changes = {}
        
        for commit in commits:
            author = commit.author
            if author not in contributors:
                contributors[author] = 0
            contributors[author] += 1
            
            if commit.files_changed:
                for file in commit.files_changed:
                    if file not in file_changes:
                        file_changes[file] = 0
                    file_changes[file] += 1
        
        repo_stats = {
            "total_commits": len(commits),
            "total_contributors": len(contributors),
            "top_contributors": sorted(
                [(name, count) for name, count in contributors.items()],
                key=lambda x: x[1],
                reverse=True
            )[:5],
            "most_changed_files": sorted(
                [(file, count) for file, count in file_changes.items()],
                key=lambda x: x[1],
                reverse=True
            )[:10]
        }
        
        # Generate insights
        with console.status("[bold green]Analyzing patterns..."):
            ai_insights = semantic_engine.generate_insights(repo_stats)
        
        # Display insights
        for i, insight in enumerate(ai_insights, 1):
            panel = Panel(
                f"[bold]{insight.get('title', 'Insight')}[/bold]\n\n"
                f"{insight.get('description', '')}\n\n"
                f"[italic]Recommendation:[/italic] {insight.get('recommendation', 'N/A')}",
                title=f"Insight {i}: {insight.get('type', 'General')}",
                border_style="cyan"
            )
            console.print(panel)
            console.print()
        
        # Save insights to database
        for insight in ai_insights:
            DatabaseManager.save_insight(
                db,
                repo.id,
                insight.get("type", "general"),
                insight.get("title", ""),
                insight.get("description", ""),
                insight
            )

@cli.command()
def list():
    """List all analyzed repositories"""
    with get_db_session() as db:
        repos = db.query(Repository).all()
        
        if not repos:
            console.print("[yellow]No repositories analyzed yet[/yellow]")
            console.print("Use 'codetimemachine analyze <repo-url>' to analyze a repository")
            return
        
        table = Table(title="Analyzed Repositories")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="white")
        table.add_column("URL", style="dim")
        table.add_column("Commits", style="green")
        table.add_column("Contributors", style="blue")
        table.add_column("Analyzed", style="yellow")
        
        for repo in repos:
            analyzed_date = repo.analyzed_at.strftime("%Y-%m-%d %H:%M") if repo.analyzed_at else "Unknown"
            table.add_row(
                str(repo.id),
                repo.name,
                repo.url[:50] + "..." if len(repo.url) > 50 else repo.url,
                str(repo.total_commits),
                str(repo.total_contributors),
                analyzed_date
            )
        
        console.print(table)

@cli.command()
def server():
    """Start the FastAPI server"""
    console.print("[bold cyan]Starting Codebase Time Machine API server...[/bold cyan]")
    console.print("Server will be available at: http://localhost:8000")
    console.print("API docs available at: http://localhost:8000/docs")
    console.print("\nPress Ctrl+C to stop the server\n")
    
    os.chdir(os.path.join(os.path.dirname(__file__), 'backend'))
    os.system("uvicorn main:app --reload --host 0.0.0.0 --port 8000")

if __name__ == "__main__":
    cli()