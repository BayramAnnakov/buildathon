import os
import json
from typing import List, Dict, Any, Optional
from openai import OpenAI
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.schema import Document
import hashlib
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class SemanticEngine:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key is required")
        
        self.client = OpenAI(api_key=self.api_key)
        self.llm = ChatOpenAI(
            model="gpt-4o",
            temperature=0.3,
            api_key=self.api_key
        )
        self.embeddings = OpenAIEmbeddings(api_key=self.api_key)
    
    def analyze_commit(self, commit_message: str, diff: str, files_changed: List[str]) -> Dict[str, Any]:
        """Analyze a commit to extract semantic information"""
        
        # Truncate diff if too long
        max_diff_length = 3000
        if len(diff) > max_diff_length:
            diff = diff[:max_diff_length] + "\n... [truncated]"
        
        prompt = f"""Analyze this git commit and extract key information:

Commit Message: {commit_message}

Files Changed: {', '.join(files_changed[:20])}

Diff Sample:
{diff}

Please provide a JSON response with:
1. "summary": A brief technical summary of what changed (2-3 sentences)
2. "patterns": List of design patterns, techniques, or technologies introduced/modified
3. "business_impact": Potential business or user impact of this change
4. "category": One of [feature, bugfix, refactor, docs, test, performance, security, dependency]
5. "complexity": Rate complexity from 1-10
6. "key_changes": List of the most important changes made

Respond only with valid JSON."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a code analysis expert. Respond only with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
                max_tokens=500
            )
            
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return {
                "summary": commit_message,
                "patterns": [],
                "business_impact": "Unknown",
                "category": "unknown",
                "complexity": 5,
                "key_changes": [],
                "error": str(e)
            }
    
    def answer_evolution_question(self, question: str, relevant_commits: List[Dict], 
                                 repository_context: Dict = None) -> str:
        """Answer questions about code evolution"""
        
        # Build context from commits
        context_parts = []
        for commit in relevant_commits[:10]:  # Limit to 10 most relevant
            context_parts.append(f"""
Date: {commit.get('date', 'Unknown')}
Author: {commit.get('author', 'Unknown')}
Message: {commit.get('message', 'No message')}
Files: {', '.join(commit.get('files_changed', [])[:10])}
Summary: {commit.get('semantic_summary', 'Not analyzed')}
""")
        
        context = "\n---\n".join(context_parts)
        
        prompt = f"""Based on the following repository history, answer this question:

Question: {question}

Repository Context:
- Total Commits: {repository_context.get('total_commits', 'Unknown') if repository_context else 'Unknown'}
- Contributors: {repository_context.get('total_contributors', 'Unknown') if repository_context else 'Unknown'}

Relevant Commit History:
{context}

Please provide a comprehensive answer that:
1. Directly addresses the question
2. References specific commits and dates when relevant
3. Explains the evolution or reasoning behind changes
4. Identifies patterns or trends if applicable

Keep the answer concise but informative."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a codebase historian expert. Provide clear, accurate answers based on git history."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=800
            )
            
            return response.choices[0].message.content
        except Exception as e:
            return f"Error generating answer: {str(e)}"
    
    def identify_patterns(self, commits: List[Dict]) -> List[Dict[str, Any]]:
        """Identify patterns and trends across multiple commits"""
        
        # Group commits by time periods
        commits_summary = []
        for commit in commits[:50]:  # Analyze first 50 commits
            commits_summary.append({
                "date": commit.get('date', ''),
                "message": commit.get('message', ''),
                "files": commit.get('files_changed', [])
            })
        
        prompt = f"""Analyze these commits and identify key patterns:

Commits:
{json.dumps(commits_summary, indent=2)}

Identify and return JSON with:
1. "architectural_patterns": Major architectural decisions or patterns introduced
2. "technology_adoption": Timeline of when new technologies/libraries were adopted
3. "refactoring_trends": Major refactoring efforts or code reorganizations
4. "development_phases": Distinct phases in the project's development
5. "key_milestones": Important milestones or feature releases

Respond only with valid JSON."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a code pattern analysis expert. Respond only with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.4,
                max_tokens=1000
            )
            
            patterns = json.loads(response.choices[0].message.content)
            return patterns
        except Exception as e:
            return {
                "architectural_patterns": [],
                "technology_adoption": [],
                "refactoring_trends": [],
                "development_phases": [],
                "key_milestones": [],
                "error": str(e)
            }
    
    def generate_insights(self, repository_stats: Dict) -> List[Dict[str, str]]:
        """Generate insights about the repository"""
        
        prompt = f"""Based on these repository statistics, generate interesting insights:

Repository Stats:
- Total Commits: {repository_stats.get('total_commits', 0)}
- Contributors: {repository_stats.get('total_contributors', 0)}
- Top Contributors: {json.dumps(repository_stats.get('top_contributors', [])[:5])}
- Most Changed Files: {json.dumps(repository_stats.get('most_changed_files', [])[:10])}
- Commit Frequency: {repository_stats.get('commit_frequency', 'Unknown')}

Generate 5 interesting insights about this repository. Return JSON with:
[
  {{
    "type": "category (ownership/collaboration/complexity/evolution)",
    "title": "Brief title",
    "description": "Detailed insight",
    "recommendation": "Actionable recommendation if applicable"
  }}
]

Respond only with valid JSON array."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a repository analysis expert. Respond only with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.6,
                max_tokens=800
            )
            
            # Parse response and extract insights array
            result = json.loads(response.choices[0].message.content)
            if isinstance(result, dict) and 'insights' in result:
                return result['insights']
            elif isinstance(result, list):
                return result
            else:
                # Wrap in expected format
                return [{"type": "general", "title": "Analysis", "description": str(result), "recommendation": ""}]
                
        except Exception as e:
            return [{
                "type": "error",
                "title": "Analysis Error",
                "description": f"Failed to generate insights: {str(e)}",
                "recommendation": "Check the repository data and try again"
            }]
    
    def explain_file_evolution(self, file_path: str, file_history: List[Dict]) -> str:
        """Explain how and why a file evolved over time"""
        
        history_summary = []
        for entry in file_history[:20]:  # Last 20 changes
            history_summary.append({
                "date": entry.get('date', ''),
                "author": entry.get('author', ''),
                "message": entry.get('message', ''),
                "changes": f"+{entry.get('additions', 0)}/-{entry.get('deletions', 0)}"
            })
        
        prompt = f"""Explain the evolution of this file:

File: {file_path}

Change History:
{json.dumps(history_summary, indent=2)}

Provide a narrative explanation of:
1. The file's purpose and importance
2. Key evolutionary phases
3. Major refactorings or rewrites
4. Why changes were likely made
5. Current state and potential future direction

Keep it concise but insightful."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a code evolution expert. Explain file changes in a clear, narrative style."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=600
            )
            
            return response.choices[0].message.content
        except Exception as e:
            return f"Error explaining file evolution: {str(e)}"
    
    def link_to_business_context(self, commit_messages: List[str]) -> Dict[str, List[str]]:
        """Link technical commits to business context"""
        
        messages_text = "\n".join(commit_messages[:50])
        
        prompt = f"""Analyze these commit messages and identify business context:

Commit Messages:
{messages_text}

Categorize these commits by business impact. Return JSON with:
{{
  "new_features": ["list of feature-related commits"],
  "bug_fixes": ["list of bug fix commits"],
  "performance": ["list of performance improvements"],
  "security": ["list of security-related commits"],
  "user_experience": ["list of UX improvements"],
  "technical_debt": ["list of refactoring/debt reduction"],
  "infrastructure": ["list of infrastructure changes"]
}}

For each category, extract the business value or user impact.
Respond only with valid JSON."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a business analyst for software projects. Respond only with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.4,
                max_tokens=800
            )
            
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return {
                "new_features": [],
                "bug_fixes": [],
                "performance": [],
                "security": [],
                "user_experience": [],
                "technical_debt": [],
                "infrastructure": [],
                "error": str(e)
            }
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        try:
            return self.embeddings.embed_query(text)
        except Exception as e:
            print(f"Error generating embedding: {str(e)}")
            return []