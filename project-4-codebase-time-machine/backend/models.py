from sqlalchemy import Column, String, Integer, DateTime, Text, Float, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Repository(Base):
    __tablename__ = 'repositories'
    
    id = Column(Integer, primary_key=True)
    url = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    analyzed_at = Column(DateTime, default=datetime.utcnow)
    total_commits = Column(Integer, default=0)
    total_contributors = Column(Integer, default=0)
    
    # Relationships
    commits = relationship("Commit", back_populates="repository", cascade="all, delete-orphan")
    insights = relationship("Insight", back_populates="repository", cascade="all, delete-orphan")
    queries = relationship("Query", back_populates="repository", cascade="all, delete-orphan")

class Commit(Base):
    __tablename__ = 'commits'
    
    id = Column(Integer, primary_key=True)
    repository_id = Column(Integer, ForeignKey('repositories.id'))
    hash = Column(String, nullable=False)
    message = Column(Text)
    author = Column(String)
    author_email = Column(String)
    date = Column(DateTime)
    files_changed = Column(JSON)  # List of file paths
    additions = Column(Integer, default=0)
    deletions = Column(Integer, default=0)
    parents = Column(JSON)  # List of parent commit hashes
    branch = Column(String)
    semantic_summary = Column(Text)  # AI-generated summary
    business_impact = Column(Text)  # AI-identified business impact
    patterns_introduced = Column(JSON)  # List of patterns/techniques
    
    # Relationships
    repository = relationship("Repository", back_populates="commits")

class FileHistory(Base):
    __tablename__ = 'file_histories'
    
    id = Column(Integer, primary_key=True)
    repository_id = Column(Integer, ForeignKey('repositories.id'))
    filepath = Column(String, nullable=False)
    current_lines = Column(Integer, default=0)
    total_changes = Column(Integer, default=0)
    main_contributors = Column(JSON)  # List of top contributors
    complexity_score = Column(Float, default=0.0)
    last_modified = Column(DateTime)
    
class Insight(Base):
    __tablename__ = 'insights'
    
    id = Column(Integer, primary_key=True)
    repository_id = Column(Integer, ForeignKey('repositories.id'))
    type = Column(String)  # 'pattern', 'architecture', 'complexity', 'ownership'
    title = Column(String)
    description = Column(Text)
    data = Column(JSON)  # Additional data for visualization
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    repository = relationship("Repository", back_populates="insights")

class Query(Base):
    __tablename__ = 'queries'
    
    id = Column(Integer, primary_key=True)
    repository_id = Column(Integer, ForeignKey('repositories.id'))
    question = Column(Text, nullable=False)
    answer = Column(Text)
    relevant_commits = Column(JSON)  # List of commit hashes
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    repository = relationship("Repository", back_populates="queries")

class EmbeddingCache(Base):
    __tablename__ = 'embedding_cache'
    
    id = Column(Integer, primary_key=True)
    content_hash = Column(String, unique=True, nullable=False)
    content_type = Column(String)  # 'commit', 'file', 'diff'
    embedding_model = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)