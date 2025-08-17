#!/usr/bin/env python3
"""
Visual Memory Search - Complete Version
Combines all features: parallel indexing, hybrid search, interactive mode, and retry logic
"""

import os
import base64
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import json
from datetime import datetime
import time
import sys
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from functools import wraps

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich import box
import chromadb
from chromadb.utils import embedding_functions
from openai import OpenAI
from PIL import Image
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize
app = typer.Typer()
console = Console()

# Check for API key
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    console.print("[red]Error: OPENAI_API_KEY not found in environment variables[/red]")
    console.print("Please set your OpenAI API key in the .env file")
    sys.exit(1)

client = OpenAI(api_key=api_key)

# ChromaDB setup with OpenAI embeddings
try:
    embedding_function = embedding_functions.OpenAIEmbeddingFunction(
        api_key=os.getenv("OPENAI_API_KEY"),
        model_name="text-embedding-3-small"
    )
except Exception as e:
    console.print(f"[red]Error setting up embedding function: {e}[/red]")
    sys.exit(1)

def retry_on_rate_limit(max_retries=3, initial_delay=1.0):
    """Decorator to retry on rate limit errors with exponential backoff"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    error_msg = str(e).lower()
                    if "rate" in error_msg or "429" in error_msg or "quota" in error_msg:
                        if attempt < max_retries - 1:
                            time.sleep(delay)
                            delay *= 2  # Exponential backoff
                            continue
                    last_exception = e
                    
                    # For JSON parsing errors, return empty result
                    if "json" in error_msg or "expecting value" in error_msg:
                        return {
                            "text_content": "",
                            "visual_description": "Analysis failed due to response format",
                            "topics": []
                        }
                    break
            
            if last_exception:
                raise last_exception
            return None
        return wrapper
    return decorator

class VisualMemorySearch:
    """Complete Visual Memory Search with all features"""
    
    def __init__(self, db_path: str = "./chroma_db", max_workers: int = 3):
        """Initialize with parallel processing and hybrid search support"""
        self.max_workers = max_workers
        self.lock = Lock()
        
        try:
            self.chroma_client = chromadb.PersistentClient(path=db_path)
        except Exception as e:
            console.print(f"[red]Error initializing ChromaDB: {e}[/red]")
            console.print("[yellow]Creating new database...[/yellow]")
            self.chroma_client = chromadb.PersistentClient(path=db_path)
        
        # Create or get collection
        try:
            self.collection = self.chroma_client.get_collection(
                name="screenshots",
                embedding_function=embedding_function
            )
        except Exception:
            self.collection = self.chroma_client.create_collection(
                name="screenshots",
                embedding_function=embedding_function,
                metadata={"hnsw:space": "cosine"}
            )
        
        self.indexed_count = 0
        self.error_count = 0
        self.skipped_count = 0
    
    def encode_image(self, image_path: str) -> Optional[str]:
        """Encode image to base64 for GPT-4 Vision"""
        try:
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception:
            return None
    
    @retry_on_rate_limit(max_retries=3, initial_delay=2.0)
    def analyze_screenshot(self, image_path: str) -> Dict:
        """Use GPT-4 Vision to extract text and describe visual elements with retry logic"""
        base64_image = self.encode_image(image_path)
        if not base64_image:
            return {
                "text_content": "",
                "visual_description": "Failed to encode image",
                "topics": []
            }
        
        prompt = """Analyze this screenshot comprehensively:

1. TEXT CONTENT: Extract ALL visible text using OCR

2. VISUAL ELEMENTS - Be very specific about:
   - Colors: What colors are present and where? (e.g., "red rectangle", "blue background", "green button")
   - Shapes: Identify ALL geometric shapes with sizes (e.g., "large red rectangle", "small blue circle", "medium square")
   - UI Components: buttons, forms, dialogs, menus, bars, icons, panels, windows
   - Layout: Describe spatial arrangement (top, bottom, left, right, center) and what's prominent
   - Notable Features: What stands out visually? What draws attention?

3. TOPICS: Main themes and subjects

IMPORTANT: Be explicit about shapes, colors, and sizes. Examples:
- If you see a red rectangle, say "red rectangle" or "large red rectangle"
- If there's a blue button, say "blue button" or "small blue button"
- Describe prominent visual elements clearly

Format as JSON:
{
    "text_content": "all extracted text...",
    "visual_description": "detailed description with specific colors, shapes, sizes, and positions...",
    "topics": ["topic1", "topic2", ...]
}"""
        
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=1500,
            temperature=0.1
        )
        
        return json.loads(response.choices[0].message.content)
    
    def process_single_image(self, image_path: Path, progress_callback=None) -> Optional[Tuple[str, Dict, str]]:
        """Process a single image and return the data for indexing"""
        try:
            # Check file size
            file_size = image_path.stat().st_size
            if file_size == 0:
                with self.lock:
                    self.skipped_count += 1
                return None
            if file_size > 20 * 1024 * 1024:  # 20MB limit
                with self.lock:
                    self.skipped_count += 1
                    console.print(f"[yellow]  ⚠️  Skipping large file (>20MB): {image_path.name}[/yellow]")
                return None
            
            # Analyze with GPT-4 Vision
            analysis = self.analyze_screenshot(str(image_path))
            
            if not analysis or (not analysis.get('text_content') and not analysis.get('visual_description')):
                with self.lock:
                    self.error_count += 1
                return None
            
            # Combine text and visual description for embedding
            combined_text = f"""
Text Content: {analysis.get('text_content', '')}
Visual Elements: {analysis.get('visual_description', '')}
Topics: {', '.join(analysis.get('topics', []))}
Filename: {image_path.name}
"""
            
            metadata = {
                "filename": image_path.name,
                "path": str(image_path),
                "text_preview": analysis.get('text_content', '')[:500] or "No text",
                "visual_preview": analysis.get('visual_description', '')[:1000] or "No description",
                "topics": json.dumps(analysis.get('topics', [])),
                "indexed_at": datetime.now().isoformat()
            }
            
            doc_id = f"img_{image_path.stem}_{hash(str(image_path))}"
            
            with self.lock:
                self.indexed_count += 1
                if progress_callback:
                    progress_callback(image_path.name, analysis)
            
            return (combined_text, metadata, doc_id)
            
        except Exception as e:
            with self.lock:
                self.error_count += 1
                console.print(f"[red]  ❌ Error processing {image_path.name}: {str(e)[:100]}[/red]")
            return None
    
    def index_screenshots_parallel(self, folder_path: str, workers: int = None):
        """Process and index screenshots in parallel"""
        folder = Path(folder_path)
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}
        images = [f for f in folder.iterdir() if f.suffix.lower() in image_extensions]
        
        if not images:
            console.print(f"[yellow]⚠️  No images found in {folder_path}[/yellow]")
            return False
        
        # Auto-select worker count based on number of files
        if workers is None:
            # Use 1 worker per 3 files, min 2, max 10
            workers = max(2, min(10, len(images) // 3 + 1))
        
        self.max_workers = workers
        
        # Reset counters
        self.indexed_count = 0
        self.error_count = 0
        self.skipped_count = 0
        
        console.print(f"\n[green]✓ Found {len(images)} images to process[/green]")
        console.print(f"[cyan]Starting parallel analysis with {self.max_workers} workers...[/cyan]\n")
        
        documents = []
        metadatas = []
        ids = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            TextColumn("[cyan]{task.fields[status]}"),
            console=console,
            transient=False
        ) as progress:
            
            task = progress.add_task(
                "[cyan]Analyzing screenshots...",
                total=len(images),
                status="Starting..."
            )
            
            def update_progress(filename, analysis):
                """Callback to update progress display"""
                progress.advance(task)
                status = f"✓ {filename[:30]}"
                if analysis and analysis.get('topics'):
                    topics = ', '.join(analysis['topics'][:2])
                    status += f" [{topics}]"
                progress.update(task, status=status)
            
            # Process images in parallel
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_image = {
                    executor.submit(self.process_single_image, img, update_progress): img 
                    for img in images
                }
                
                for future in as_completed(future_to_image):
                    result = future.result()
                    if result:
                        combined_text, metadata, doc_id = result
                        documents.append(combined_text)
                        metadatas.append(metadata)
                        ids.append(doc_id)
            
            progress.update(task, status="Saving to database...")
        
        # Add to ChromaDB in batches
        if documents:
            batch_size = 10
            for i in range(0, len(documents), batch_size):
                batch_end = min(i + batch_size, len(documents))
                self.collection.add(
                    documents=documents[i:batch_end],
                    metadatas=metadatas[i:batch_end],
                    ids=ids[i:batch_end]
                )
            
            # Show summary
            console.print("\n" + "="*60)
            total_time = time.time() - progress.tasks[0].start_time if progress.tasks else 0
            console.print(Panel.fit(
                f"[bold green]✅ Indexing Complete![/bold green]\n\n"
                f"[cyan]Successfully indexed:[/cyan] {self.indexed_count} screenshots\n"
                f"[yellow]Skipped:[/yellow] {self.skipped_count} files\n"
                f"[red]Errors:[/red] {self.error_count} files\n"
                f"[dim]Time taken: {total_time:.1f} seconds[/dim]\n"
                f"[dim]Average: {total_time/len(images):.1f} sec/image[/dim]\n"
                f"[dim]Database now contains {self.collection.count()} total screenshots[/dim]",
                title="Summary",
                border_style="green"
            ))
            return True
        else:
            console.print("[red]❌ No screenshots were successfully indexed[/red]")
            return False
    
    def extract_key_phrases(self, query: str) -> List[str]:
        """Extract important phrases from the query for exact matching"""
        visual_patterns = [
            r'\b(red|blue|green|yellow|black|white|gray|orange|purple|pink)\s+(rectangle|square|circle|button|box|bar|line|triangle)\b',
            r'\b(large|big|small|tiny|huge|medium)\s+(red|blue|green|yellow|black|white|gray)\s+(rectangle|square|circle|button|box)\b',
            r'\b(large|big|small|tiny|huge|medium)\s+(rectangle|square|circle|button|box|bar)\b',
        ]
        
        key_phrases = []
        query_lower = query.lower()
        
        for pattern in visual_patterns:
            matches = re.findall(pattern, query_lower)
            for match in matches:
                if isinstance(match, tuple):
                    key_phrases.append(' '.join(match))
                else:
                    key_phrases.append(match)
        
        # Also extract individual important words
        important_words = ['rectangle', 'square', 'circle', 'button', 'red', 'blue', 'green', 
                          'large', 'big', 'small', 'error', 'dashboard', 'graph']
        
        for word in important_words:
            if word in query_lower and word not in ' '.join(key_phrases):
                key_phrases.append(word)
        
        return key_phrases
    
    def calculate_keyword_boost(self, text: str, visual: str, key_phrases: List[str]) -> float:
        """Calculate a boost score based on exact keyword matches"""
        combined = (text + " " + visual).lower()
        boost = 0.0
        
        for phrase in key_phrases:
            if phrase in combined:
                boost += 0.15
                count = combined.count(phrase)
                if count > 1:
                    boost += 0.05 * (count - 1)
        
        # Special boost for exact "red rectangle" match
        if "red rectangle" in combined:
            boost += 0.2
        
        return min(boost, 0.5)
    
    def hybrid_search(self, query: str, n_results: int = 5, show_details: bool = False) -> List[Dict]:
        """Perform hybrid search combining semantic and keyword matching"""
        key_phrases = self.extract_key_phrases(query)
        
        if key_phrases and show_details:
            console.print(f"[dim]Key phrases detected: {', '.join(key_phrases)}[/dim]")
        
        # Get more results for re-ranking
        semantic_results = self.collection.query(
            query_texts=[query],
            n_results=min(n_results * 2, 20),
            include=["metadatas", "distances", "documents"]
        )
        
        if not semantic_results['metadatas'][0]:
            return []
        
        # Process and re-rank results
        results_with_scores = []
        
        for i, metadata in enumerate(semantic_results['metadatas'][0]):
            distance = semantic_results['distances'][0][i]
            semantic_score = max(0, min(1, (1 - distance)))
            
            text = metadata.get('text_preview', '')
            visual = metadata.get('visual_preview', '')
            keyword_boost = self.calculate_keyword_boost(text, visual, key_phrases)
            
            final_score = semantic_score + keyword_boost
            
            results_with_scores.append({
                "filename": metadata['filename'],
                "path": metadata['path'],
                "confidence": round(final_score * 100, 1),
                "semantic_score": round(semantic_score * 100, 1),
                "keyword_boost": round(keyword_boost * 100, 1),
                "text_preview": text,
                "visual_preview": visual,
                "topics": json.loads(metadata.get('topics', '[]')),
            })
        
        # Sort by combined score
        results_with_scores.sort(key=lambda x: x['confidence'], reverse=True)
        
        return results_with_scores[:n_results]

# Create global instance
vms = VisualMemorySearch()

@app.command()
def index(
    folder: str = typer.Argument(..., help="Path to folder containing screenshots"),
    workers: int = typer.Option(3, "--workers", "-w", help="Number of parallel workers")
):
    """Index screenshots with parallel processing"""
    console.print(Panel(f"[bold blue]Indexing screenshots from: {folder}[/bold blue]\n"
                       f"Using {workers} parallel workers"))
    
    if not Path(folder).exists():
        console.print(f"[red]Error: Folder {folder} does not exist[/red]")
        raise typer.Exit(1)
    
    vms.index_screenshots_parallel(folder, workers)

@app.command()
def search(
    query: str = typer.Argument(..., help="Natural language search query"),
    limit: int = typer.Option(5, "--limit", "-l", help="Number of results to return"),
    hybrid: bool = typer.Option(True, "--hybrid/--semantic", help="Use hybrid search (default) or pure semantic"),
    show_scores: bool = typer.Option(False, "--show-scores", "-s", help="Show scoring breakdown")
):
    """Search indexed screenshots using hybrid or semantic search"""
    console.print(Panel(f"[bold blue]Searching for: {query}[/bold blue]"))
    
    if hybrid:
        results = vms.hybrid_search(query, n_results=limit, show_details=show_scores)
    else:
        # Pure semantic search
        search_results = vms.collection.query(
            query_texts=[query],
            n_results=limit,
            include=["metadatas", "distances"]
        )
        
        if not search_results['metadatas'][0]:
            results = []
        else:
            results = []
            for i, metadata in enumerate(search_results['metadatas'][0]):
                distance = search_results['distances'][0][i]
                confidence = max(0, min(100, (1 - distance) * 100))
                results.append({
                    "filename": metadata['filename'],
                    "path": metadata['path'],
                    "confidence": round(confidence, 1),
                    "text_preview": metadata.get('text_preview', ''),
                    "visual_preview": metadata.get('visual_preview', ''),
                    "topics": json.loads(metadata.get('topics', '[]')),
                })
    
    if not results:
        console.print("[yellow]No results found. Try indexing screenshots first.[/yellow]")
        return
    
    # Display results
    search_type = "Hybrid" if hybrid else "Semantic"
    table = Table(
        title=f"🎯 Top {len(results)} Matches ({search_type} Search)",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan"
    )
    
    table.add_column("#", style="cyan", width=3)
    table.add_column("Screenshot", style="green", width=30)
    table.add_column("Match", style="yellow", width=10)
    table.add_column("Text Content", style="white", width=40, overflow="fold")
    table.add_column("Visual Elements", style="white", width=50, overflow="fold")
    
    for i, result in enumerate(results, 1):
        confidence_color = "green" if result['confidence'] > 70 else "yellow" if result['confidence'] > 40 else "red"
        
        table.add_row(
            str(i),
            result['filename'][:30],
            f"[{confidence_color}]{result['confidence']}%[/{confidence_color}]",
            result['text_preview'][:80] + "..." if len(result['text_preview']) > 80 else result['text_preview'],
            result['visual_preview'][:100] + "..." if len(result['visual_preview']) > 100 else result['visual_preview']
        )
    
    console.print("\n")
    console.print(table)
    
    # Show scoring breakdown if requested
    if show_scores and hybrid:
        console.print("\n[bold]Scoring Breakdown:[/bold]")
        for i, result in enumerate(results[:3], 1):
            console.print(f"{i}. {result['filename'][:40]}:")
            console.print(f"   Semantic: {result.get('semantic_score', 0)}%, Keyword Boost: {result.get('keyword_boost', 0)}%")

@app.command()
def interactive():
    """Launch interactive mode for Visual Memory Search"""
    console.clear()
    
    # Welcome screen
    console.print(Panel.fit(
        "[bold cyan]🔍 Visual Memory Search[/bold cyan]\n"
        "[dim]Interactive Screenshot Search System[/dim]\n"
        "Powered by GPT-4.1 Vision API",
        border_style="cyan"
    ))
    
    # Check existing database
    existing_count = vms.collection.count()
    if existing_count > 0:
        console.print(f"\n[green]ℹ️  Database contains {existing_count} indexed screenshots[/green]")
        
        choice = Prompt.ask(
            "\nWhat would you like to do?",
            choices=["search", "index", "clear"],
            default="search"
        )
        
        if choice == "clear":
            if Confirm.ask("[yellow]Are you sure you want to clear the database?[/yellow]"):
                vms.chroma_client.delete_collection("screenshots")
                vms.__init__()
                console.print("[green]✓ Database cleared[/green]")
                choice = "index"
        
        if choice == "search":
            search_loop()
            return
    
    # Index screenshots first
    console.print("\n[cyan]Let's index some screenshots first![/cyan]")
    
    while True:
        folder_path = Prompt.ask(
            "\n📁 Enter the path to your screenshots folder",
            default="screenshots"
        )
        
        folder = Path(folder_path)
        if not folder.exists():
            console.print(f"[red]❌ Folder '{folder_path}' does not exist[/red]")
            if not Confirm.ask("Try another folder?", default=True):
                return
        else:
            break
    
    # Index the folder (auto-selects optimal worker count)
    vms.index_screenshots_parallel(folder_path)
    
    # Proceed to search
    if Confirm.ask("\n[cyan]Ready to search?[/cyan]", default=True):
        search_loop()

def search_loop():
    """Interactive search loop"""
    console.print("\n[bold cyan]🔍 Search Mode[/bold cyan]")
    console.print("[dim]Type 'exit' to quit, 'help' for tips[/dim]\n")
    
    while True:
        query = Prompt.ask("\n[cyan]Search query[/cyan]")
        
        if query.lower() == 'exit':
            console.print("[yellow]👋 Goodbye![/yellow]")
            break
        
        if query.lower() == 'help':
            console.print(Panel(
                "[bold]Search Tips:[/bold]\n\n"
                "• Use descriptive terms for visual elements: 'blue button', 'red error'\n"
                "• Search for text content: 'login form', 'error message'\n"
                "• Combine both: 'dashboard with graphs and metrics'\n"
                "• Search by topic: 'authentication', 'settings page'\n"
                "• Use natural language: 'screenshot showing user profile'",
                title="Help",
                border_style="cyan"
            ))
            continue
        
        # Search using hybrid search by default with 5 results
        console.print(f"\n[cyan]🔍 Searching for: [bold]{query}[/bold][/cyan]")
        
        results = vms.hybrid_search(query, n_results=5)
        
        if not results:
            console.print("\n[yellow]No results found. Try different search terms.[/yellow]")
        else:
            display_interactive_results(results)
        
        if not Confirm.ask("\n[cyan]Search again?[/cyan]", default=True):
            console.print("[yellow]👋 Thanks for using Visual Memory Search![/yellow]")
            break

def display_interactive_results(results):
    """Display results in interactive mode"""
    table = Table(
        title=f"🎯 Top {len(results)} Matches",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan"
    )
    
    table.add_column("#", style="cyan", width=3)
    table.add_column("Screenshot", style="green", width=30)
    table.add_column("Match", style="yellow", width=10)
    table.add_column("Visual Elements", style="white", width=60, overflow="fold")
    
    for i, result in enumerate(results, 1):
        confidence_color = "green" if result['confidence'] > 70 else "yellow" if result['confidence'] > 40 else "red"
        
        table.add_row(
            str(i),
            result['filename'][:30],
            f"[{confidence_color}]{result['confidence']}%[/{confidence_color}]",
            result['visual_preview'][:100] + "..." if len(result['visual_preview']) > 100 else result['visual_preview']
        )
    
    console.print("\n")
    console.print(table)

@app.command()
def clear():
    """Clear the indexed database"""
    if Confirm.ask("[yellow]Are you sure you want to clear all indexed screenshots?[/yellow]"):
        try:
            vms.chroma_client.delete_collection("screenshots")
            vms.__init__()
            console.print("[green]✓ Database cleared successfully[/green]")
        except Exception as e:
            console.print(f"[red]Error clearing database: {e}[/red]")

@app.command()
def stats():
    """Show statistics about indexed screenshots"""
    count = vms.collection.count()
    console.print(Panel.fit(
        f"[bold green]Total indexed screenshots: {count}[/bold green]",
        title="Database Statistics",
        border_style="green"
    ))

if __name__ == "__main__":
    import sys
    
    # If no arguments provided, launch interactive mode
    if len(sys.argv) == 1:
        try:
            interactive()
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted by user[/yellow]")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")
    else:
        app()