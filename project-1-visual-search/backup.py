#!/usr/bin/env python3
"""
Backup and Export Module for Visual Memory Search
Handles database export/import and backup operations
"""

import json
import csv
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List
import typer
from rich.console import Console
from rich.progress import Progress
import zipfile
from visual_memory import VisualMemorySearch

app = typer.Typer()
console = Console()

class BackupManager:
    """Manages backup and restore operations for Visual Memory Search"""
    
    def __init__(self, vms: Optional[VisualMemorySearch] = None):
        """Initialize with existing VMS instance or create new one"""
        self.vms = vms or VisualMemorySearch()
    
    def export_to_json(self, output_path: str, include_embeddings: bool = False) -> bool:
        """Export database to JSON format"""
        try:
            console.print("[cyan]Exporting to JSON...[/cyan]")
            
            # Get all data
            include_fields = ['metadatas', 'documents']
            if include_embeddings:
                include_fields.append('embeddings')
            
            data = self.vms.collection.get(limit=100000, include=include_fields)
            
            # Prepare export data
            export_data = {
                'version': '2.0',
                'export_date': datetime.now().isoformat(),
                'total_screenshots': len(data.get('metadatas', [])),
                'screenshots': []
            }
            
            for i, metadata in enumerate(data.get('metadatas', [])):
                screenshot_data = {
                    'metadata': metadata,
                    'document': data['documents'][i] if i < len(data.get('documents', [])) else None
                }
                
                if include_embeddings and 'embeddings' in data:
                    screenshot_data['embedding'] = data['embeddings'][i] if i < len(data['embeddings']) else None
                
                export_data['screenshots'].append(screenshot_data)
            
            # Write to file
            with open(output_path, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            console.print(f"[green]✓ Exported {len(export_data['screenshots'])} screenshots to {output_path}[/green]")
            return True
            
        except Exception as e:
            console.print(f"[red]Export failed: {e}[/red]")
            return False
    
    def export_to_csv(self, output_path: str) -> bool:
        """Export metadata to CSV format"""
        try:
            console.print("[cyan]Exporting to CSV...[/cyan]")
            
            data = self.vms.collection.get(limit=100000, include=['metadatas'])
            
            if not data.get('metadatas'):
                console.print("[yellow]No data to export[/yellow]")
                return False
            
            # Prepare CSV data
            with open(output_path, 'w', newline='') as f:
                # Get all unique keys from metadata
                all_keys = set()
                for metadata in data['metadatas']:
                    all_keys.update(metadata.keys())
                
                fieldnames = sorted(list(all_keys))
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                
                writer.writeheader()
                for metadata in data['metadatas']:
                    writer.writerow(metadata)
            
            console.print(f"[green]✓ Exported {len(data['metadatas'])} records to {output_path}[/green]")
            return True
            
        except Exception as e:
            console.print(f"[red]Export failed: {e}[/red]")
            return False
    
    def import_from_json(self, input_path: str) -> bool:
        """Import database from JSON format"""
        try:
            console.print("[cyan]Importing from JSON...[/cyan]")
            
            with open(input_path, 'r') as f:
                import_data = json.load(f)
            
            # Validate format
            if 'screenshots' not in import_data:
                console.print("[red]Invalid import file format[/red]")
                return False
            
            screenshots = import_data['screenshots']
            console.print(f"[cyan]Found {len(screenshots)} screenshots to import[/cyan]")
            
            # Import in batches
            batch_size = 10
            documents = []
            metadatas = []
            ids = []
            embeddings = []
            
            with Progress() as progress:
                task = progress.add_task("Importing...", total=len(screenshots))
                
                for i, screenshot in enumerate(screenshots):
                    documents.append(screenshot.get('document', ''))
                    metadatas.append(screenshot.get('metadata', {}))
                    
                    # Generate ID
                    filename = screenshot.get('metadata', {}).get('filename', f'import_{i}')
                    ids.append(f"img_{filename}_{hash(filename)}")
                    
                    if 'embedding' in screenshot:
                        embeddings.append(screenshot['embedding'])
                    
                    # Add batch when full
                    if len(documents) >= batch_size:
                        if embeddings:
                            self.vms.collection.add(
                                documents=documents,
                                metadatas=metadatas,
                                ids=ids,
                                embeddings=embeddings
                            )
                        else:
                            self.vms.collection.add(
                                documents=documents,
                                metadatas=metadatas,
                                ids=ids
                            )
                        
                        documents = []
                        metadatas = []
                        ids = []
                        embeddings = []
                    
                    progress.advance(task)
                
                # Add remaining
                if documents:
                    if embeddings:
                        self.vms.collection.add(
                            documents=documents,
                            metadatas=metadatas,
                            ids=ids,
                            embeddings=embeddings
                        )
                    else:
                        self.vms.collection.add(
                            documents=documents,
                            metadatas=metadatas,
                            ids=ids
                        )
            
            console.print(f"[green]✓ Successfully imported {len(screenshots)} screenshots[/green]")
            return True
            
        except Exception as e:
            console.print(f"[red]Import failed: {e}[/red]")
            return False
    
    def backup_database(self, backup_dir: str = "./backups") -> str:
        """Create a full backup of the database"""
        try:
            console.print("[cyan]Creating database backup...[/cyan]")
            
            # Create backup directory
            backup_path = Path(backup_dir)
            backup_path.mkdir(exist_ok=True)
            
            # Generate backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"visual_memory_backup_{timestamp}"
            backup_file = backup_path / f"{backup_name}.zip"
            
            # Create temporary directory for backup files
            temp_dir = backup_path / backup_name
            temp_dir.mkdir(exist_ok=True)
            
            # Export data
            self.export_to_json(str(temp_dir / "data.json"), include_embeddings=True)
            self.export_to_csv(str(temp_dir / "metadata.csv"))
            
            # Copy ChromaDB files if they exist
            chroma_path = Path("./chroma_db")
            if chroma_path.exists():
                shutil.copytree(chroma_path, temp_dir / "chroma_db")
            
            # Create zip archive
            with zipfile.ZipFile(backup_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in temp_dir.rglob('*'):
                    if file_path.is_file():
                        arcname = file_path.relative_to(temp_dir)
                        zipf.write(file_path, arcname)
            
            # Clean up temp directory
            shutil.rmtree(temp_dir)
            
            console.print(f"[green]✓ Backup created: {backup_file}[/green]")
            return str(backup_file)
            
        except Exception as e:
            console.print(f"[red]Backup failed: {e}[/red]")
            return ""
    
    def restore_database(self, backup_file: str) -> bool:
        """Restore database from backup"""
        try:
            console.print("[cyan]Restoring from backup...[/cyan]")
            
            if not Path(backup_file).exists():
                console.print(f"[red]Backup file not found: {backup_file}[/red]")
                return False
            
            # Extract backup
            temp_dir = Path("./temp_restore")
            temp_dir.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(backup_file, 'r') as zipf:
                zipf.extractall(temp_dir)
            
            # Restore ChromaDB if present
            chroma_backup = temp_dir / "chroma_db"
            if chroma_backup.exists():
                chroma_dest = Path("./chroma_db")
                if chroma_dest.exists():
                    shutil.rmtree(chroma_dest)
                shutil.copytree(chroma_backup, chroma_dest)
                console.print("[green]✓ ChromaDB restored[/green]")
            
            # Import JSON data
            json_file = temp_dir / "data.json"
            if json_file.exists():
                self.import_from_json(str(json_file))
            
            # Clean up
            shutil.rmtree(temp_dir)
            
            console.print(f"[green]✓ Database restored from {backup_file}[/green]")
            return True
            
        except Exception as e:
            console.print(f"[red]Restore failed: {e}[/red]")
            return False

@app.command()
def export(
    output: str = typer.Argument(..., help="Output file path"),
    format: str = typer.Option("json", help="Export format: json/csv"),
    embeddings: bool = typer.Option(False, help="Include embeddings (JSON only)")
):
    """Export database to file"""
    manager = BackupManager()
    
    if format == "json":
        manager.export_to_json(output, embeddings)
    elif format == "csv":
        manager.export_to_csv(output)
    else:
        console.print(f"[red]Unknown format: {format}[/red]")

@app.command()
def import_data(
    input: str = typer.Argument(..., help="Input file path")
):
    """Import database from file"""
    manager = BackupManager()
    
    if input.endswith('.json'):
        manager.import_from_json(input)
    else:
        console.print("[red]Only JSON import is supported[/red]")

@app.command()
def backup(
    dir: str = typer.Option("./backups", help="Backup directory")
):
    """Create full database backup"""
    manager = BackupManager()
    backup_file = manager.backup_database(dir)
    
    if backup_file:
        console.print(f"[cyan]Backup size: {Path(backup_file).stat().st_size / 1024 / 1024:.2f} MB[/cyan]")

@app.command()
def restore(
    backup_file: str = typer.Argument(..., help="Backup file to restore")
):
    """Restore database from backup"""
    manager = BackupManager()
    manager.restore_database(backup_file)

@app.command()
def list_backups(
    dir: str = typer.Option("./backups", help="Backup directory")
):
    """List available backups"""
    backup_path = Path(dir)
    
    if not backup_path.exists():
        console.print("[yellow]No backup directory found[/yellow]")
        return
    
    backups = list(backup_path.glob("visual_memory_backup_*.zip"))
    
    if not backups:
        console.print("[yellow]No backups found[/yellow]")
        return
    
    console.print("[cyan]Available backups:[/cyan]")
    for backup in sorted(backups, reverse=True):
        size = backup.stat().st_size / 1024 / 1024
        modified = datetime.fromtimestamp(backup.stat().st_mtime)
        console.print(f"  • {backup.name} ({size:.2f} MB) - {modified.strftime('%Y-%m-%d %H:%M')}")

if __name__ == "__main__":
    app()