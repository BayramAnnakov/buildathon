import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from typing import Generator
from models import Base, Repository, Commit, FileHistory, Insight, Query, EmbeddingCache
from datetime import datetime
import json

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./time_machine.db")

# Create engine with connection pooling
if "sqlite" in DATABASE_URL:
    # SQLite specific settings
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )
else:
    # PostgreSQL or other databases
    engine = create_engine(DATABASE_URL, echo=False)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initialize the database with tables"""
    Base.metadata.create_all(bind=engine)

def get_db() -> Generator[Session, None, None]:
    """Get database session for dependency injection"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@contextmanager
def get_db_session():
    """Context manager for database sessions"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class DatabaseManager:
    """Manager class for database operations"""
    
    @staticmethod
    def create_repository(db: Session, url: str, name: str) -> Repository:
        """Create or get a repository"""
        repo = db.query(Repository).filter(Repository.url == url).first()
        
        if not repo:
            repo = Repository(url=url, name=name)
            db.add(repo)
            db.commit()
            db.refresh(repo)
        
        return repo
    
    @staticmethod
    def save_commits(db: Session, repository_id: int, commits: list):
        """Save commits to database"""
        for commit_data in commits:
            # Check if commit already exists
            existing = db.query(Commit).filter(
                Commit.repository_id == repository_id,
                Commit.hash == commit_data.hash
            ).first()
            
            if not existing:
                commit = Commit(
                    repository_id=repository_id,
                    hash=commit_data.hash,
                    message=commit_data.message,
                    author=commit_data.author,
                    author_email=commit_data.author_email,
                    date=commit_data.date,
                    files_changed=commit_data.files_changed,
                    additions=commit_data.additions,
                    deletions=commit_data.deletions,
                    parents=commit_data.parents,
                    branch=commit_data.branch
                )
                db.add(commit)
        
        db.commit()
    
    @staticmethod
    def get_repository_commits(db: Session, repository_id: int, limit: int = 100):
        """Get commits for a repository"""
        return db.query(Commit).filter(
            Commit.repository_id == repository_id
        ).order_by(Commit.date.desc()).limit(limit).all()
    
    @staticmethod
    def save_insight(db: Session, repository_id: int, type: str, title: str, 
                     description: str, data: dict = None):
        """Save an insight"""
        insight = Insight(
            repository_id=repository_id,
            type=type,
            title=title,
            description=description,
            data=data or {}
        )
        db.add(insight)
        db.commit()
        return insight
    
    @staticmethod
    def get_insights(db: Session, repository_id: int):
        """Get insights for a repository"""
        return db.query(Insight).filter(
            Insight.repository_id == repository_id
        ).order_by(Insight.created_at.desc()).all()
    
    @staticmethod
    def save_query(db: Session, repository_id: int, question: str, answer: str,
                   relevant_commits: list = None):
        """Save a user query and its answer"""
        query = Query(
            repository_id=repository_id,
            question=question,
            answer=answer,
            relevant_commits=relevant_commits or []
        )
        db.add(query)
        db.commit()
        return query
    
    @staticmethod
    def get_recent_queries(db: Session, repository_id: int, limit: int = 10):
        """Get recent queries for a repository"""
        return db.query(Query).filter(
            Query.repository_id == repository_id
        ).order_by(Query.created_at.desc()).limit(limit).all()
    
    @staticmethod
    def update_commit_analysis(db: Session, commit_id: int, semantic_summary: str,
                              business_impact: str = None, patterns: list = None):
        """Update commit with AI analysis"""
        commit = db.query(Commit).filter(Commit.id == commit_id).first()
        
        if commit:
            commit.semantic_summary = semantic_summary
            commit.business_impact = business_impact
            commit.patterns_introduced = patterns or []
            db.commit()
        
        return commit
    
    @staticmethod
    def get_file_history(db: Session, repository_id: int, filepath: str):
        """Get or create file history"""
        file_hist = db.query(FileHistory).filter(
            FileHistory.repository_id == repository_id,
            FileHistory.filepath == filepath
        ).first()
        
        if not file_hist:
            file_hist = FileHistory(
                repository_id=repository_id,
                filepath=filepath
            )
            db.add(file_hist)
            db.commit()
        
        return file_hist
    
    @staticmethod
    def update_file_history(db: Session, file_history_id: int, **kwargs):
        """Update file history metrics"""
        file_hist = db.query(FileHistory).filter(
            FileHistory.id == file_history_id
        ).first()
        
        if file_hist:
            for key, value in kwargs.items():
                if hasattr(file_hist, key):
                    setattr(file_hist, key, value)
            db.commit()
        
        return file_hist

# Initialize database on module import
init_db()