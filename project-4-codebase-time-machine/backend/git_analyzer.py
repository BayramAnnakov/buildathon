import git
import os
import shutil
import tempfile
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import hashlib
import json

@dataclass
class CommitInfo:
    hash: str
    message: str
    author: str
    author_email: str
    date: datetime
    files_changed: List[str]
    additions: int
    deletions: int
    parents: List[str]
    branch: str = "main"

@dataclass 
class FileChange:
    filename: str
    additions: int
    deletions: int
    status: str  # 'A' for added, 'M' for modified, 'D' for deleted
    diff: str

class GitAnalyzer:
    def __init__(self, repo_path: Optional[str] = None):
        self.repo_path = repo_path or tempfile.mkdtemp()
        self.repo = None
        self.commits: List[CommitInfo] = []
        
    def clone_repo(self, repo_url: str, progress_callback=None) -> str:
        """Clone a repository from URL"""
        # Clean up existing repo if exists
        if os.path.exists(self.repo_path):
            shutil.rmtree(self.repo_path)
        
        # Clone the repository
        if progress_callback:
            progress_callback("Cloning repository...")
            
        self.repo = git.Repo.clone_from(
            repo_url, 
            self.repo_path,
            progress=progress_callback
        )
        
        if progress_callback:
            progress_callback(f"Repository cloned to {self.repo_path}")
            
        return self.repo_path
    
    def analyze_commits(self, max_commits: int = 1000, progress_callback=None) -> List[CommitInfo]:
        """Analyze all commits in the repository"""
        if not self.repo:
            self.repo = git.Repo(self.repo_path)
        
        commits = []
        total_commits = 0
        
        # Get all branches
        branches = [ref.name for ref in self.repo.refs if 'refs/remotes/origin' in ref.path]
        
        for branch in branches:
            branch_name = branch.split('/')[-1]
            if branch_name == 'HEAD':
                continue
                
            try:
                for commit in self.repo.iter_commits(branch, max_count=max_commits):
                    if progress_callback and total_commits % 10 == 0:
                        progress_callback(f"Analyzing commit {total_commits}...")
                    
                    # Get files changed
                    files_changed = []
                    additions = 0
                    deletions = 0
                    
                    # For the first commit, compare with empty tree
                    if not commit.parents:
                        for item in commit.tree.traverse():
                            if item.type == 'blob':
                                files_changed.append(item.path)
                    else:
                        # Compare with first parent
                        for diff in commit.diff(commit.parents[0]):
                            files_changed.append(diff.a_path or diff.b_path)
                            additions += diff.a_blob.size if diff.a_blob else 0
                            deletions += diff.b_blob.size if diff.b_blob else 0
                    
                    commit_info = CommitInfo(
                        hash=commit.hexsha,
                        message=commit.message.strip(),
                        author=commit.author.name,
                        author_email=commit.author.email,
                        date=datetime.fromtimestamp(commit.committed_date),
                        files_changed=files_changed[:50],  # Limit to 50 files
                        additions=additions,
                        deletions=deletions,
                        parents=[p.hexsha for p in commit.parents],
                        branch=branch_name
                    )
                    
                    commits.append(commit_info)
                    total_commits += 1
                    
                    if total_commits >= max_commits:
                        break
                        
            except Exception as e:
                if progress_callback:
                    progress_callback(f"Error analyzing branch {branch_name}: {str(e)}")
                continue
        
        self.commits = commits
        
        if progress_callback:
            progress_callback(f"Analyzed {len(commits)} commits")
            
        return commits
    
    def get_file_history(self, filepath: str) -> List[CommitInfo]:
        """Get commit history for a specific file"""
        if not self.repo:
            self.repo = git.Repo(self.repo_path)
        
        file_commits = []
        
        try:
            for commit in self.repo.iter_commits(paths=filepath):
                files_changed = []
                
                if not commit.parents:
                    files_changed = [filepath]
                else:
                    for diff in commit.diff(commit.parents[0], paths=filepath):
                        files_changed.append(diff.a_path or diff.b_path)
                
                commit_info = CommitInfo(
                    hash=commit.hexsha,
                    message=commit.message.strip(),
                    author=commit.author.name,
                    author_email=commit.author.email,
                    date=datetime.fromtimestamp(commit.committed_date),
                    files_changed=files_changed,
                    additions=0,
                    deletions=0,
                    parents=[p.hexsha for p in commit.parents],
                    branch="main"
                )
                
                file_commits.append(commit_info)
                
        except Exception as e:
            print(f"Error getting file history: {str(e)}")
        
        return file_commits
    
    def get_diff(self, commit_hash: str) -> List[FileChange]:
        """Get the diff for a specific commit"""
        if not self.repo:
            self.repo = git.Repo(self.repo_path)
        
        commit = self.repo.commit(commit_hash)
        changes = []
        
        if not commit.parents:
            # First commit - everything is new
            for item in commit.tree.traverse():
                if item.type == 'blob':
                    changes.append(FileChange(
                        filename=item.path,
                        additions=len(item.data_stream.read().decode('utf-8', errors='ignore').splitlines()),
                        deletions=0,
                        status='A',
                        diff=""
                    ))
        else:
            # Compare with first parent
            for diff in commit.diff(commit.parents[0], create_patch=True):
                changes.append(FileChange(
                    filename=diff.a_path or diff.b_path,
                    additions=diff.diff.count(b'\n+'),
                    deletions=diff.diff.count(b'\n-'),
                    status=diff.change_type[0].upper(),
                    diff=diff.diff.decode('utf-8', errors='ignore')[:5000]  # Limit diff size
                ))
        
        return changes
    
    def get_file_content_at_commit(self, commit_hash: str, filepath: str) -> str:
        """Get file content at a specific commit"""
        if not self.repo:
            self.repo = git.Repo(self.repo_path)
        
        try:
            commit = self.repo.commit(commit_hash)
            file_content = commit.tree[filepath].data_stream.read().decode('utf-8', errors='ignore')
            return file_content
        except Exception as e:
            return f"Error reading file: {str(e)}"
    
    def get_contributors(self) -> Dict[str, Dict[str, Any]]:
        """Get contributor statistics"""
        if not self.commits:
            self.analyze_commits()
        
        contributors = {}
        
        for commit in self.commits:
            author = commit.author
            
            if author not in contributors:
                contributors[author] = {
                    "email": commit.author_email,
                    "commits": 0,
                    "additions": 0,
                    "deletions": 0,
                    "files_touched": set(),
                    "first_commit": commit.date,
                    "last_commit": commit.date
                }
            
            contributors[author]["commits"] += 1
            contributors[author]["additions"] += commit.additions
            contributors[author]["deletions"] += commit.deletions
            contributors[author]["files_touched"].update(commit.files_changed)
            
            if commit.date < contributors[author]["first_commit"]:
                contributors[author]["first_commit"] = commit.date
            if commit.date > contributors[author]["last_commit"]:
                contributors[author]["last_commit"] = commit.date
        
        # Convert sets to lists for JSON serialization
        for author in contributors:
            contributors[author]["files_touched"] = list(contributors[author]["files_touched"])
            contributors[author]["first_commit"] = contributors[author]["first_commit"].isoformat()
            contributors[author]["last_commit"] = contributors[author]["last_commit"].isoformat()
        
        return contributors
    
    def get_file_complexity_over_time(self, filepath: str) -> List[Dict[str, Any]]:
        """Track file complexity (size) over time"""
        history = self.get_file_history(filepath)
        complexity_data = []
        
        for commit_info in history:
            try:
                content = self.get_file_content_at_commit(commit_info.hash, filepath)
                lines = content.splitlines()
                
                complexity_data.append({
                    "date": commit_info.date.isoformat(),
                    "commit": commit_info.hash[:8],
                    "lines": len(lines),
                    "size": len(content),
                    "author": commit_info.author
                })
            except:
                continue
        
        return complexity_data
    
    def cleanup(self):
        """Clean up temporary repository"""
        if self.repo_path and os.path.exists(self.repo_path):
            shutil.rmtree(self.repo_path)