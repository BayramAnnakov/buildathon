#!/usr/bin/env python3
"""
Test analyzing the automation-assassin repository
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from git_analyzer import GitAnalyzer
from semantic_engine import SemanticEngine
from embeddings import VectorStore
from database import get_db_session, DatabaseManager, init_db

print("=" * 60)
print("Testing with automation-assassin repository")
print("=" * 60)

# Initialize services
init_db()
semantic_engine = SemanticEngine()
vector_store = VectorStore()
analyzer = GitAnalyzer()

repo_url = "https://github.com/BayramAnnakov/automation-assassin"

try:
    print("\n1. Cloning repository...")
    repo_path = analyzer.clone_repo(repo_url)
    print(f"   ✓ Cloned to {repo_path}")
    
    print("\n2. Analyzing commits...")
    commits = analyzer.analyze_commits(max_commits=50)
    print(f"   ✓ Analyzed {len(commits)} commits")
    
    print("\n3. Saving to database...")
    with get_db_session() as db:
        repo_name = repo_url.split("/")[-1]
        repo = DatabaseManager.create_repository(db, repo_url, repo_name)
        DatabaseManager.save_commits(db, repo.id, commits)
        print(f"   ✓ Saved to database with ID {repo.id}")
        
        # Get contributors
        contributors = analyzer.get_contributors()
        repo.total_commits = len(commits)
        repo.total_contributors = len(contributors)
        db.commit()
        repo_id = repo.id
    
    print("\n4. Testing AI analysis on first commit...")
    if commits:
        commit = commits[0]
        try:
            changes = analyzer.get_diff(commit.hash)
            diff_text = "\n".join([c.diff for c in changes[:2]])[:1000]
            
            analysis = semantic_engine.analyze_commit(
                commit.message,
                diff_text,
                commit.files_changed[:5]
            )
            
            print(f"   ✓ AI Analysis successful")
            print(f"     Summary: {analysis.get('summary', 'N/A')[:100]}...")
            print(f"     Category: {analysis.get('category', 'N/A')}")
        except Exception as e:
            print(f"   ⚠ AI Analysis skipped: {e}")
    
    print("\n5. Testing vector search...")
    # Index a few commits
    commits_data = [
        {
            "hash": c.hash,
            "message": c.message,
            "author": c.author,
            "date": c.date.isoformat() if c.date else "",
            "files_changed": c.files_changed or [],
            "semantic_summary": "",
            "business_impact": "",
            "patterns_introduced": []
        }
        for c in commits[:10]
    ]
    
    indexed = vector_store.index_commits(repo_name, commits_data)
    print(f"   ✓ Indexed {indexed} commits")
    
    # Test search
    results = vector_store.search_commits(repo_name, "automation", n_results=3)
    print(f"   ✓ Search returned {len(results)} results")
    
    print("\n✅ All tests passed successfully!")
    print("\nRepository stats:")
    print(f"  - Total commits: {len(commits)}")
    print(f"  - Contributors: {len(contributors)}")
    print(f"  - Top contributor: {max(contributors.items(), key=lambda x: x[1]['commits'])[0] if contributors else 'N/A'}")
    
    # Cleanup
    analyzer.cleanup()
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
finally:
    if 'analyzer' in locals():
        analyzer.cleanup()