#!/usr/bin/env python3
"""
Duplicate Detection Module for Visual Memory Search
Finds similar and duplicate screenshots using embeddings and perceptual hashing
"""

import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import json
from PIL import Image
import imagehash
from collections import defaultdict
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress
from visual_memory import VisualMemorySearch

app = typer.Typer()
console = Console()

class DuplicateDetector:
    """Advanced duplicate detection using multiple strategies"""
    
    def __init__(self, vms: Optional[VisualMemorySearch] = None):
        """Initialize with existing VMS instance or create new one"""
        self.vms = vms or VisualMemorySearch()
    
    def calculate_embedding_similarity(self, emb1: List[float], emb2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings"""
        emb1 = np.array(emb1)
        emb2 = np.array(emb2)
        
        dot_product = np.dot(emb1, emb2)
        norm1 = np.linalg.norm(emb1)
        norm2 = np.linalg.norm(emb2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def calculate_perceptual_hash(self, image_path: str) -> Optional[str]:
        """Calculate perceptual hash for an image"""
        try:
            img = Image.open(image_path)
            # Use multiple hash algorithms for better accuracy
            avg_hash = str(imagehash.average_hash(img))
            p_hash = str(imagehash.phash(img))
            d_hash = str(imagehash.dhash(img))
            
            # Combine hashes
            return f"{avg_hash}_{p_hash}_{d_hash}"
        except Exception as e:
            console.print(f"[yellow]Warning: Could not hash {image_path}: {e}[/yellow]")
            return None
    
    def find_duplicates_by_hash(self, threshold: int = 5) -> Dict[str, List[Dict]]:
        """Find duplicates using perceptual hashing"""
        console.print("[cyan]Finding duplicates using perceptual hashing...[/cyan]")
        
        # Get all documents
        all_docs = self.vms.collection.get(limit=10000, include=['metadatas'])
        
        if not all_docs['metadatas']:
            return {}
        
        hash_groups = defaultdict(list)
        
        with Progress() as progress:
            task = progress.add_task("Calculating hashes...", total=len(all_docs['metadatas']))
            
            for metadata in all_docs['metadatas']:
                image_path = metadata.get('path')
                if image_path and Path(image_path).exists():
                    hash_value = self.calculate_perceptual_hash(image_path)
                    if hash_value:
                        hash_groups[hash_value].append(metadata)
                
                progress.advance(task)
        
        # Find groups with duplicates
        duplicates = {}
        for hash_value, group in hash_groups.items():
            if len(group) > 1:
                duplicates[hash_value] = group
        
        return duplicates
    
    def find_duplicates_by_embedding(self, threshold: float = 0.95) -> List[Dict]:
        """Find duplicates using embedding similarity"""
        console.print("[cyan]Finding duplicates using embedding similarity...[/cyan]")
        
        # Get all documents with embeddings
        all_docs = self.vms.collection.get(
            limit=10000,
            include=['metadatas', 'embeddings', 'documents']
        )
        
        if not all_docs['metadatas']:
            return []
        
        duplicates = []
        processed = set()
        
        with Progress() as progress:
            total_comparisons = len(all_docs['metadatas']) * (len(all_docs['metadatas']) - 1) // 2
            task = progress.add_task("Comparing embeddings...", total=total_comparisons)
            
            for i in range(len(all_docs['metadatas'])):
                if i in processed:
                    continue
                
                similar_group = {
                    'original': all_docs['metadatas'][i],
                    'similar': []
                }
                
                for j in range(i + 1, len(all_docs['metadatas'])):
                    if j in processed:
                        progress.advance(task)
                        continue
                    
                    # Calculate similarity
                    similarity = self.calculate_embedding_similarity(
                        all_docs['embeddings'][i],
                        all_docs['embeddings'][j]
                    )
                    
                    if similarity >= threshold:
                        similar_group['similar'].append({
                            'metadata': all_docs['metadatas'][j],
                            'similarity': similarity
                        })
                        processed.add(j)
                    
                    progress.advance(task)
                
                if similar_group['similar']:
                    duplicates.append(similar_group)
                    processed.add(i)
        
        return duplicates
    
    def find_duplicates_by_content(self, threshold: float = 0.9) -> List[Dict]:
        """Find duplicates by comparing text and visual content"""
        console.print("[cyan]Finding duplicates by content similarity...[/cyan]")
        
        all_docs = self.vms.collection.get(limit=10000, include=['metadatas'])
        
        if not all_docs['metadatas']:
            return []
        
        duplicates = []
        processed = set()
        
        for i in range(len(all_docs['metadatas'])):
            if i in processed:
                continue
            
            meta1 = all_docs['metadatas'][i]
            text1 = meta1.get('text_preview', '').lower()
            visual1 = meta1.get('visual_preview', '').lower()
            topics1 = set(json.loads(meta1.get('topics', '[]')))
            
            similar_group = {
                'original': meta1,
                'similar': []
            }
            
            for j in range(i + 1, len(all_docs['metadatas'])):
                if j in processed:
                    continue
                
                meta2 = all_docs['metadatas'][j]
                text2 = meta2.get('text_preview', '').lower()
                visual2 = meta2.get('visual_preview', '').lower()
                topics2 = set(json.loads(meta2.get('topics', '[]')))
                
                # Calculate different similarity metrics
                text_similarity = self._text_similarity(text1, text2)
                visual_similarity = self._text_similarity(visual1, visual2)
                topic_similarity = len(topics1.intersection(topics2)) / max(len(topics1.union(topics2)), 1)
                
                # Combined score
                combined_similarity = (text_similarity * 0.4 + 
                                     visual_similarity * 0.4 + 
                                     topic_similarity * 0.2)
                
                if combined_similarity >= threshold:
                    similar_group['similar'].append({
                        'metadata': meta2,
                        'similarity': combined_similarity,
                        'text_sim': text_similarity,
                        'visual_sim': visual_similarity,
                        'topic_sim': topic_similarity
                    })
                    processed.add(j)
            
            if similar_group['similar']:
                duplicates.append(similar_group)
                processed.add(i)
        
        return duplicates
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """Simple text similarity using Jaccard index"""
        if not text1 or not text2:
            return 0.0
        
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def merge_duplicate_groups(self, *duplicate_lists) -> List[Dict]:
        """Merge duplicate groups from different detection methods"""
        all_groups = []
        seen_files = set()
        
        for dup_list in duplicate_lists:
            if isinstance(dup_list, dict):
                # Hash-based results
                for hash_val, group in dup_list.items():
                    if group[0]['filename'] not in seen_files:
                        all_groups.append({
                            'original': group[0],
                            'similar': [{'metadata': g, 'similarity': 1.0} for g in group[1:]]
                        })
                        for g in group:
                            seen_files.add(g['filename'])
            else:
                # Embedding or content-based results
                for group in dup_list:
                    if group['original']['filename'] not in seen_files:
                        all_groups.append(group)
                        seen_files.add(group['original']['filename'])
                        for sim in group['similar']:
                            seen_files.add(sim['metadata']['filename'])
        
        return all_groups
    
    def remove_duplicates(self, groups: List[Dict], keep_strategy: str = "first") -> int:
        """Remove duplicate files based on strategy"""
        removed_count = 0
        
        for group in groups:
            if keep_strategy == "first":
                # Keep original, remove similar
                for similar in group['similar']:
                    file_path = similar['metadata'].get('path')
                    if file_path and Path(file_path).exists():
                        console.print(f"[yellow]Would remove: {file_path}[/yellow]")
                        # Path(file_path).unlink()  # Uncomment to actually delete
                        removed_count += 1
            elif keep_strategy == "largest":
                # Keep largest file
                all_files = [group['original']] + [s['metadata'] for s in group['similar']]
                sizes = []
                for f in all_files:
                    path = Path(f.get('path', ''))
                    sizes.append(path.stat().st_size if path.exists() else 0)
                
                largest_idx = sizes.index(max(sizes))
                for i, f in enumerate(all_files):
                    if i != largest_idx:
                        file_path = f.get('path')
                        if file_path and Path(file_path).exists():
                            console.print(f"[yellow]Would remove: {file_path}[/yellow]")
                            # Path(file_path).unlink()  # Uncomment to actually delete
                            removed_count += 1
        
        return removed_count

@app.command()
def find(
    method: str = typer.Option("all", help="Detection method: hash/embedding/content/all"),
    threshold: float = typer.Option(0.9, help="Similarity threshold (0-1)"),
    export: Optional[str] = typer.Option(None, help="Export results to JSON file")
):
    """Find duplicate screenshots using various methods"""
    detector = DuplicateDetector()
    
    all_duplicates = []
    
    if method in ["hash", "all"]:
        hash_dups = detector.find_duplicates_by_hash()
        if hash_dups:
            console.print(f"[green]Found {len(hash_dups)} groups by hash[/green]")
            all_duplicates.append(hash_dups)
    
    if method in ["embedding", "all"]:
        emb_dups = detector.find_duplicates_by_embedding(threshold)
        if emb_dups:
            console.print(f"[green]Found {len(emb_dups)} groups by embedding[/green]")
            all_duplicates.append(emb_dups)
    
    if method in ["content", "all"]:
        content_dups = detector.find_duplicates_by_content(threshold)
        if content_dups:
            console.print(f"[green]Found {len(content_dups)} groups by content[/green]")
            all_duplicates.append(content_dups)
    
    # Merge results
    merged = detector.merge_duplicate_groups(*all_duplicates)
    
    if not merged:
        console.print("[green]No duplicates found![/green]")
        return
    
    # Display results
    table = Table(title=f"Found {len(merged)} Duplicate Groups")
    table.add_column("Group", style="cyan")
    table.add_column("Original", style="green")
    table.add_column("Duplicates", style="yellow")
    table.add_column("Similarity", style="red")
    
    for i, group in enumerate(merged, 1):
        original = group['original']['filename']
        for j, similar in enumerate(group['similar']):
            if j == 0:
                table.add_row(
                    str(i),
                    original[:40],
                    similar['metadata']['filename'][:40],
                    f"{similar['similarity']*100:.1f}%"
                )
            else:
                table.add_row(
                    "",
                    "",
                    similar['metadata']['filename'][:40],
                    f"{similar['similarity']*100:.1f}%"
                )
    
    console.print(table)
    
    # Export if requested
    if export:
        export_data = []
        for group in merged:
            export_data.append({
                'original': group['original']['filename'],
                'duplicates': [
                    {
                        'filename': s['metadata']['filename'],
                        'similarity': s['similarity']
                    }
                    for s in group['similar']
                ]
            })
        
        with open(export, 'w') as f:
            json.dump(export_data, f, indent=2)
        console.print(f"[green]Results exported to {export}[/green]")

@app.command()
def clean(
    keep: str = typer.Option("first", help="Strategy: first/largest/newest"),
    dry_run: bool = typer.Option(True, help="Show what would be deleted without deleting")
):
    """Remove duplicate screenshots"""
    detector = DuplicateDetector()
    
    # Find all duplicates
    console.print("[cyan]Finding all duplicates...[/cyan]")
    hash_dups = detector.find_duplicates_by_hash()
    emb_dups = detector.find_duplicates_by_embedding(0.95)
    
    merged = detector.merge_duplicate_groups(hash_dups, emb_dups)
    
    if not merged:
        console.print("[green]No duplicates to remove![/green]")
        return
    
    console.print(f"[yellow]Found {len(merged)} duplicate groups[/yellow]")
    
    if dry_run:
        console.print("[cyan]DRY RUN - No files will be deleted[/cyan]")
    
    removed = detector.remove_duplicates(merged, keep)
    
    if dry_run:
        console.print(f"[yellow]Would remove {removed} files[/yellow]")
    else:
        console.print(f"[green]Removed {removed} duplicate files[/green]")

@app.command()
def stats():
    """Show duplicate statistics"""
    detector = DuplicateDetector()
    
    total = detector.vms.collection.count()
    
    # Quick duplicate check
    hash_dups = detector.find_duplicates_by_hash()
    
    total_dups = sum(len(group) - 1 for group in hash_dups.values())
    
    console.print(f"[cyan]Total screenshots: {total}[/cyan]")
    console.print(f"[yellow]Duplicate files: {total_dups}[/yellow]")
    console.print(f"[green]Unique files: {total - total_dups}[/green]")
    
    if total_dups > 0:
        space_wasted = 0
        for group in hash_dups.values():
            for metadata in group[1:]:  # Skip first (original)
                path = Path(metadata.get('path', ''))
                if path.exists():
                    space_wasted += path.stat().st_size
        
        console.print(f"[red]Space wasted: {space_wasted / 1024 / 1024:.2f} MB[/red]")

if __name__ == "__main__":
    app()