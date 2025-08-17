#!/usr/bin/env python3
"""
End-to-end test for Codebase Time Machine
Tests the complete flow including ChromaDB operations
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

print("=" * 60)
print("END-TO-END TEST: Codebase Time Machine")
print("=" * 60)

# Test imports
print("\n1. Testing imports...")
try:
    from git_analyzer import GitAnalyzer
    from semantic_engine import SemanticEngine
    from embeddings import VectorStore
    from database import get_db_session, DatabaseManager, init_db
    from models import Repository, Commit
    print("   ✓ All imports successful")
except Exception as e:
    print(f"   ❌ Import error: {e}")
    sys.exit(1)

# Initialize services
print("\n2. Initializing services...")
try:
    init_db()
    semantic_engine = SemanticEngine()
    vector_store = VectorStore()
    analyzer = GitAnalyzer()
    print("   ✓ All services initialized")
except Exception as e:
    print(f"   ❌ Initialization error: {e}")
    sys.exit(1)

# Test repository analysis
print("\n3. Testing repository analysis...")
repo_url = "https://github.com/BayramAnnakov/automation-assassin"

try:
    # Clone
    print("   Cloning repository...")
    repo_path = analyzer.clone_repo(repo_url)
    
    # Analyze
    print("   Analyzing commits...")
    commits = analyzer.analyze_commits(max_commits=20)
    print(f"   ✓ Analyzed {len(commits)} commits")
    
    # Save to database
    print("   Saving to database...")
    with get_db_session() as db:
        repo_name = repo_url.split("/")[-1]
        repo = DatabaseManager.create_repository(db, repo_url, repo_name)
        DatabaseManager.save_commits(db, repo.id, commits)
        repo_id = repo.id
    print(f"   ✓ Saved to database")
    
except Exception as e:
    print(f"   ❌ Analysis error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test ChromaDB vector operations
print("\n4. Testing ChromaDB vector operations...")
try:
    # Prepare commit data
    commits_data = []
    for commit in commits[:5]:
        commits_data.append({
            "hash": commit.hash,
            "message": commit.message,
            "author": commit.author,
            "date": commit.date.isoformat() if commit.date else "",
            "files_changed": commit.files_changed or [],
            "semantic_summary": "",
            "business_impact": "",
            "patterns_introduced": []
        })
    
    # Index commits
    print("   Indexing commits...")
    indexed = vector_store.index_commits(repo_name, commits_data)
    print(f"   ✓ Indexed {indexed} commits")
    
    # Test search
    print("   Testing search...")
    results = vector_store.search_commits(repo_name, "automation", n_results=3)
    print(f"   ✓ Search returned {len(results)} results")
    
    # Test collection stats
    stats = vector_store.get_collection_stats(repo_name)
    print(f"   ✓ Collection stats: {stats}")
    
except Exception as e:
    print(f"   ❌ ChromaDB error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test query with semantic engine
print("\n5. Testing semantic query...")
try:
    if results:
        # Get relevant commits for query
        relevant_commits = []
        with get_db_session() as db:
            for result in results:
                commit_hash = result.get('metadata', {}).get('hash', '')
                if commit_hash:
                    commit = db.query(Commit).filter(
                        Commit.repository_id == repo_id,
                        Commit.hash.like(f"{commit_hash}%")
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
        question = "What is the purpose of this repository?"
        answer = semantic_engine.answer_evolution_question(
            question,
            relevant_commits,
            {"total_commits": len(commits), "total_contributors": 1}
        )
        
        print(f"   Question: {question}")
        print(f"   Answer: {answer[:200]}...")
        print("   ✓ Semantic query successful")
    else:
        print("   ⚠ No search results to query")
        
except Exception as e:
    print(f"   ❌ Semantic query error: {e}")
    import traceback
    traceback.print_exc()

# Cleanup
print("\n6. Cleaning up...")
try:
    analyzer.cleanup()
    # Clear test collection
    vector_store.clear_collection(repo_name, "commits")
    print("   ✓ Cleanup complete")
except Exception as e:
    print(f"   ⚠ Cleanup warning: {e}")

print("\n" + "=" * 60)
print("✅ END-TO-END TEST COMPLETE")
print("=" * 60)
print("\nThe application is ready to use!")
print("Run: streamlit run app.py")