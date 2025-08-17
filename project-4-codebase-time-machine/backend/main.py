from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import asyncio
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import our modules
from database import get_db, DatabaseManager
from git_analyzer import GitAnalyzer
from semantic_engine import SemanticEngine
from embeddings import VectorStore
from models import Repository, Commit, Insight, Query

# Initialize FastAPI app
app = FastAPI(
    title="Codebase Time Machine API",
    description="Navigate any codebase through time",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
semantic_engine = SemanticEngine()
vector_store = VectorStore()

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

manager = ConnectionManager()

# Pydantic models for requests/responses
class AnalyzeRepoRequest(BaseModel):
    url: str
    max_commits: int = 500

class QueryRequest(BaseModel):
    repository_id: int
    question: str

class InsightRequest(BaseModel):
    repository_id: int

class CommitAnalysisResponse(BaseModel):
    hash: str
    summary: str
    patterns: List[str]
    business_impact: str
    category: str
    complexity: int

class VisualizationDataRequest(BaseModel):
    repository_id: int
    visualization_type: str  # 'complexity', 'ownership', 'patterns', 'timeline'

# Root endpoint
@app.get("/")
async def root():
    return {"message": "Codebase Time Machine API", "version": "1.0.0"}

# Health check
@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

# Analyze repository endpoint
@app.post("/api/analyze-repo")
async def analyze_repository(
    request: AnalyzeRepoRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Clone and analyze a repository"""
    try:
        # Create repository record
        repo_name = request.url.split("/")[-1].replace(".git", "")
        repo = DatabaseManager.create_repository(db, request.url, repo_name)
        
        # Start analysis in background
        background_tasks.add_task(
            analyze_repo_task,
            repo.id,
            request.url,
            request.max_commits
        )
        
        return {
            "repository_id": repo.id,
            "name": repo.name,
            "status": "analysis_started",
            "message": "Repository analysis started. Connect to WebSocket for progress updates."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def analyze_repo_task(repo_id: int, repo_url: str, max_commits: int):
    """Background task to analyze repository"""
    analyzer = GitAnalyzer()
    
    try:
        # Send progress updates via WebSocket
        await manager.broadcast(json.dumps({
            "type": "progress",
            "repository_id": repo_id,
            "message": "Cloning repository...",
            "progress": 10
        }))
        
        # Clone repository
        repo_path = analyzer.clone_repo(repo_url)
        
        await manager.broadcast(json.dumps({
            "type": "progress",
            "repository_id": repo_id,
            "message": "Analyzing commits...",
            "progress": 30
        }))
        
        # Analyze commits
        commits = analyzer.analyze_commits(max_commits=max_commits)
        
        # Save to database
        from database import SessionLocal
        db = SessionLocal()
        try:
            DatabaseManager.save_commits(db, repo_id, commits)
            
            # Analyze commits with AI
            await manager.broadcast(json.dumps({
                "type": "progress",
                "repository_id": repo_id,
                "message": "Performing semantic analysis...",
                "progress": 50
            }))
            
            # Analyze subset of commits with AI
            for i, commit in enumerate(commits[:50]):  # Analyze first 50
                if i % 5 == 0:
                    await manager.broadcast(json.dumps({
                        "type": "progress",
                        "repository_id": repo_id,
                        "message": f"Analyzing commit {i+1}/50...",
                        "progress": 50 + (i / 50) * 30
                    }))
                
                # Get diff for the commit
                changes = analyzer.get_diff(commit.hash)
                diff_text = "\n".join([c.diff for c in changes[:3]])  # First 3 files
                
                # Analyze with AI
                analysis = semantic_engine.analyze_commit(
                    commit.message,
                    diff_text,
                    commit.files_changed
                )
                
                # Update commit in database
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
            
            # Index commits in vector store
            await manager.broadcast(json.dumps({
                "type": "progress",
                "repository_id": repo_id,
                "message": "Building search index...",
                "progress": 85
            }))
            
            repo = db.query(Repository).filter(Repository.id == repo_id).first()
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
            
            vector_store.index_commits(repo.name, commits_data)
            
            # Generate insights
            await manager.broadcast(json.dumps({
                "type": "progress",
                "repository_id": repo_id,
                "message": "Generating insights...",
                "progress": 90
            }))
            
            # Get repository stats
            contributors = analyzer.get_contributors()
            repo_stats = {
                "total_commits": len(commits),
                "total_contributors": len(contributors),
                "top_contributors": sorted(
                    [(name, data["commits"]) for name, data in contributors.items()],
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
            }
            
            # Generate AI insights
            insights = semantic_engine.generate_insights(repo_stats)
            
            for insight in insights:
                DatabaseManager.save_insight(
                    db,
                    repo_id,
                    insight.get("type", "general"),
                    insight.get("title", ""),
                    insight.get("description", ""),
                    insight
                )
            
            # Update repository stats
            repo.total_commits = len(commits)
            repo.total_contributors = len(contributors)
            db.commit()
            
            await manager.broadcast(json.dumps({
                "type": "complete",
                "repository_id": repo_id,
                "message": "Analysis complete!",
                "progress": 100,
                "stats": repo_stats
            }))
            
        finally:
            db.close()
            analyzer.cleanup()
            
    except Exception as e:
        await manager.broadcast(json.dumps({
            "type": "error",
            "repository_id": repo_id,
            "message": f"Error: {str(e)}",
            "progress": 0
        }))

# Query endpoint
@app.post("/api/query")
async def query_repository(request: QueryRequest, db: Session = Depends(get_db)):
    """Answer questions about the repository"""
    try:
        # Get repository
        repo = db.query(Repository).filter(Repository.id == request.repository_id).first()
        if not repo:
            raise HTTPException(status_code=404, detail="Repository not found")
        
        # Search for relevant commits
        search_results = vector_store.search_commits(repo.name, request.question, n_results=15)
        
        # Get commit details
        relevant_commits = []
        for result in search_results:
            commit = db.query(Commit).filter(
                Commit.repository_id == request.repository_id,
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
        
        answer = semantic_engine.answer_evolution_question(
            request.question,
            relevant_commits,
            repo_context
        )
        
        # Save query
        query = DatabaseManager.save_query(
            db,
            request.repository_id,
            request.question,
            answer,
            [c["hash"] for c in relevant_commits[:5]]
        )
        
        return {
            "query_id": query.id,
            "question": request.question,
            "answer": answer,
            "relevant_commits": relevant_commits[:5]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Get insights endpoint
@app.get("/api/insights/{repository_id}")
async def get_insights(repository_id: int, db: Session = Depends(get_db)):
    """Get insights for a repository"""
    insights = DatabaseManager.get_insights(db, repository_id)
    
    return {
        "repository_id": repository_id,
        "insights": [
            {
                "id": i.id,
                "type": i.type,
                "title": i.title,
                "description": i.description,
                "data": i.data,
                "created_at": i.created_at.isoformat() if i.created_at else ""
            }
            for i in insights
        ]
    }

# Generate new insights
@app.post("/api/insights/generate")
async def generate_insights(request: InsightRequest, db: Session = Depends(get_db)):
    """Generate new insights for a repository"""
    try:
        repo = db.query(Repository).filter(Repository.id == request.repository_id).first()
        if not repo:
            raise HTTPException(status_code=404, detail="Repository not found")
        
        # Get commits
        commits = db.query(Commit).filter(
            Commit.repository_id == request.repository_id
        ).all()
        
        # Identify patterns
        commits_data = [
            {
                "date": c.date.isoformat() if c.date else "",
                "message": c.message,
                "files_changed": c.files_changed or []
            }
            for c in commits[:100]
        ]
        
        patterns = semantic_engine.identify_patterns(commits_data)
        
        # Save patterns as insights
        for pattern_type, pattern_list in patterns.items():
            if pattern_list and isinstance(pattern_list, list):
                for pattern in pattern_list[:3]:  # Top 3 per category
                    DatabaseManager.save_insight(
                        db,
                        request.repository_id,
                        "pattern",
                        f"{pattern_type}: {pattern if isinstance(pattern, str) else pattern.get('title', 'Pattern')}",
                        pattern if isinstance(pattern, str) else pattern.get('description', ''),
                        {"type": pattern_type, "data": pattern}
                    )
        
        return {"status": "success", "patterns_found": len(patterns)}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Visualization data endpoints
@app.post("/api/visualizations/complexity-trend")
async def get_complexity_trend(request: VisualizationDataRequest, db: Session = Depends(get_db)):
    """Get complexity trend data"""
    commits = db.query(Commit).filter(
        Commit.repository_id == request.repository_id
    ).order_by(Commit.date).all()
    
    # Calculate complexity over time
    complexity_data = []
    cumulative_additions = 0
    cumulative_deletions = 0
    
    for commit in commits:
        cumulative_additions += commit.additions or 0
        cumulative_deletions += commit.deletions or 0
        
        complexity_data.append({
            "date": commit.date.isoformat() if commit.date else "",
            "commit": commit.hash[:8],
            "additions": commit.additions or 0,
            "deletions": commit.deletions or 0,
            "cumulative_lines": cumulative_additions - cumulative_deletions,
            "files_changed": len(commit.files_changed) if commit.files_changed else 0
        })
    
    return {"data": complexity_data}

@app.post("/api/visualizations/contributor-network")
async def get_contributor_network(request: VisualizationDataRequest, db: Session = Depends(get_db)):
    """Get contributor network data"""
    commits = db.query(Commit).filter(
        Commit.repository_id == request.repository_id
    ).all()
    
    # Build contributor graph
    contributors = {}
    file_ownership = {}
    
    for commit in commits:
        author = commit.author
        if author not in contributors:
            contributors[author] = {
                "name": author,
                "commits": 0,
                "files_touched": set()
            }
        
        contributors[author]["commits"] += 1
        
        if commit.files_changed:
            for file in commit.files_changed:
                contributors[author]["files_touched"].add(file)
                
                if file not in file_ownership:
                    file_ownership[file] = {}
                
                if author not in file_ownership[file]:
                    file_ownership[file][author] = 0
                file_ownership[file][author] += 1
    
    # Format for visualization
    nodes = []
    links = []
    
    for author, data in contributors.items():
        nodes.append({
            "id": author,
            "name": author,
            "commits": data["commits"],
            "files": len(data["files_touched"])
        })
    
    # Create links based on shared file modifications
    authors = list(contributors.keys())
    for i, author1 in enumerate(authors):
        for author2 in authors[i+1:]:
            shared_files = contributors[author1]["files_touched"].intersection(
                contributors[author2]["files_touched"]
            )
            if shared_files:
                links.append({
                    "source": author1,
                    "target": author2,
                    "value": len(shared_files)
                })
    
    return {
        "nodes": nodes,
        "links": links
    }

@app.post("/api/visualizations/pattern-timeline")
async def get_pattern_timeline(request: VisualizationDataRequest, db: Session = Depends(get_db)):
    """Get pattern adoption timeline"""
    commits = db.query(Commit).filter(
        Commit.repository_id == request.repository_id,
        Commit.patterns_introduced.isnot(None)
    ).order_by(Commit.date).all()
    
    patterns_timeline = []
    seen_patterns = set()
    
    for commit in commits:
        if commit.patterns_introduced:
            for pattern in commit.patterns_introduced:
                if pattern and pattern not in seen_patterns:
                    patterns_timeline.append({
                        "pattern": pattern,
                        "introduced_date": commit.date.isoformat() if commit.date else "",
                        "introduced_by": commit.author,
                        "commit": commit.hash[:8]
                    })
                    seen_patterns.add(pattern)
    
    return {"data": patterns_timeline}

# Repository list endpoint
@app.get("/api/repositories")
async def list_repositories(db: Session = Depends(get_db)):
    """List all analyzed repositories"""
    repos = db.query(Repository).all()
    
    return {
        "repositories": [
            {
                "id": r.id,
                "name": r.name,
                "url": r.url,
                "analyzed_at": r.analyzed_at.isoformat() if r.analyzed_at else "",
                "total_commits": r.total_commits,
                "total_contributors": r.total_contributors
            }
            for r in repos
        ]
    }

# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            await manager.send_message(f"Echo: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)