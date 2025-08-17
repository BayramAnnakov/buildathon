import os
import hashlib
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class VectorStore:
    def __init__(self, api_key: Optional[str] = None, persist_directory: str = "./chroma_db"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key is required for embeddings")
        
        # Initialize ChromaDB client with error handling
        try:
            self.client = chromadb.PersistentClient(
                path=persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
        except Exception as e:
            print(f"Warning: ChromaDB initialization error: {e}")
            print("Attempting to reset ChromaDB...")
            # Remove corrupted database
            import shutil
            if os.path.exists(persist_directory):
                shutil.rmtree(persist_directory)
            # Try again
            self.client = chromadb.PersistentClient(
                path=persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
        
        # Initialize OpenAI embeddings
        self.embeddings = OpenAIEmbeddings(api_key=self.api_key)
        
        # Create embedding function for ChromaDB
        self.embedding_function = embedding_functions.OpenAIEmbeddingFunction(
            api_key=self.api_key,
            model_name="text-embedding-3-small"
        )
        
        # Initialize collections
        self.collections = {}
    
    def get_or_create_collection(self, repo_name: str, collection_type: str = "commits") -> chromadb.Collection:
        """Get or create a collection for a repository"""
        collection_name = f"{repo_name}_{collection_type}".replace("/", "_").replace("-", "_")[:63]
        
        if collection_name not in self.collections:
            try:
                self.collections[collection_name] = self.client.get_collection(
                    name=collection_name,
                    embedding_function=self.embedding_function
                )
            except Exception as e:
                # Create collection without metadata to avoid schema issues
                try:
                    self.collections[collection_name] = self.client.create_collection(
                        name=collection_name,
                        embedding_function=self.embedding_function
                    )
                except Exception as create_error:
                    print(f"Error creating collection {collection_name}: {create_error}")
                    # Try to reset and create again
                    try:
                        self.client.delete_collection(name=collection_name)
                    except:
                        pass
                    self.collections[collection_name] = self.client.create_collection(
                        name=collection_name,
                        embedding_function=self.embedding_function
                    )
        
        return self.collections[collection_name]
    
    def index_commits(self, repo_name: str, commits: List[Dict]) -> int:
        """Index commits for semantic search"""
        collection = self.get_or_create_collection(repo_name, "commits")
        
        documents = []
        metadatas = []
        ids = []
        
        for commit in commits:
            # Create searchable document from commit
            doc_text = f"""
Commit: {commit.get('hash', '')}
Date: {commit.get('date', '')}
Author: {commit.get('author', '')}
Message: {commit.get('message', '')}
Files Changed: {', '.join(commit.get('files_changed', [])[:20])}
Summary: {commit.get('semantic_summary', '')}
Business Impact: {commit.get('business_impact', '')}
Patterns: {', '.join(commit.get('patterns_introduced', []))}
            """.strip()
            
            documents.append(doc_text)
            
            # Prepare metadata
            metadata = {
                "hash": commit.get('hash', '')[:8],
                "author": commit.get('author', ''),
                "date": str(commit.get('date', '')),
                "message": commit.get('message', '')[:500],
                "files_count": len(commit.get('files_changed', [])),
                "branch": commit.get('branch', 'main')
            }
            metadatas.append(metadata)
            
            # Use commit hash as ID
            ids.append(commit.get('hash', hashlib.md5(doc_text.encode()).hexdigest()))
        
        # Add to collection in batches
        batch_size = 100
        added_count = 0
        
        for i in range(0, len(documents), batch_size):
            batch_docs = documents[i:i+batch_size]
            batch_metas = metadatas[i:i+batch_size]
            batch_ids = ids[i:i+batch_size]
            
            try:
                collection.add(
                    documents=batch_docs,
                    metadatas=batch_metas,
                    ids=batch_ids
                )
                added_count += len(batch_docs)
            except Exception as e:
                print(f"Error indexing batch: {str(e)}")
        
        return added_count
    
    def search_commits(self, repo_name: str, query: str, n_results: int = 10) -> List[Dict]:
        """Search for relevant commits using semantic search"""
        collection = self.get_or_create_collection(repo_name, "commits")
        
        try:
            results = collection.query(
                query_texts=[query],
                n_results=n_results
            )
            
            # Format results
            formatted_results = []
            if results['ids'] and len(results['ids'][0]) > 0:
                for i in range(len(results['ids'][0])):
                    formatted_results.append({
                        "id": results['ids'][0][i],
                        "score": 1 - results['distances'][0][i] if results['distances'] else 0,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "document": results['documents'][0][i] if results['documents'] else ""
                    })
            
            return formatted_results
        except Exception as e:
            print(f"Error searching commits: {str(e)}")
            return []
    
    def index_file_contents(self, repo_name: str, files: List[Dict]) -> int:
        """Index file contents for semantic search"""
        collection = self.get_or_create_collection(repo_name, "files")
        
        documents = []
        metadatas = []
        ids = []
        
        for file_data in files:
            # Create searchable document from file
            doc_text = f"""
File: {file_data.get('path', '')}
Content: {file_data.get('content', '')[:3000]}
Last Modified: {file_data.get('last_modified', '')}
Main Contributors: {', '.join(file_data.get('contributors', []))}
            """.strip()
            
            documents.append(doc_text)
            
            metadata = {
                "path": file_data.get('path', ''),
                "extension": os.path.splitext(file_data.get('path', ''))[1],
                "size": len(file_data.get('content', '')),
                "last_modified": str(file_data.get('last_modified', ''))
            }
            metadatas.append(metadata)
            
            # Use file path hash as ID
            ids.append(hashlib.md5(file_data.get('path', '').encode()).hexdigest())
        
        try:
            collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            return len(documents)
        except Exception as e:
            print(f"Error indexing files: {str(e)}")
            return 0
    
    def search_files(self, repo_name: str, query: str, n_results: int = 10) -> List[Dict]:
        """Search for relevant files using semantic search"""
        collection = self.get_or_create_collection(repo_name, "files")
        
        try:
            results = collection.query(
                query_texts=[query],
                n_results=n_results
            )
            
            formatted_results = []
            if results['ids'] and len(results['ids'][0]) > 0:
                for i in range(len(results['ids'][0])):
                    formatted_results.append({
                        "id": results['ids'][0][i],
                        "score": 1 - results['distances'][0][i] if results['distances'] else 0,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "document": results['documents'][0][i] if results['documents'] else ""
                    })
            
            return formatted_results
        except Exception as e:
            print(f"Error searching files: {str(e)}")
            return []
    
    def index_insights(self, repo_name: str, insights: List[Dict]) -> int:
        """Index repository insights for retrieval"""
        collection = self.get_or_create_collection(repo_name, "insights")
        
        documents = []
        metadatas = []
        ids = []
        
        for insight in insights:
            doc_text = f"""
Type: {insight.get('type', '')}
Title: {insight.get('title', '')}
Description: {insight.get('description', '')}
Data: {json.dumps(insight.get('data', {}))}
            """.strip()
            
            documents.append(doc_text)
            metadatas.append({
                "type": insight.get('type', ''),
                "title": insight.get('title', ''),
                "created_at": str(insight.get('created_at', datetime.now()))
            })
            ids.append(hashlib.md5(doc_text.encode()).hexdigest())
        
        try:
            collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            return len(documents)
        except Exception as e:
            print(f"Error indexing insights: {str(e)}")
            return 0
    
    def search_insights(self, repo_name: str, query: str, n_results: int = 5) -> List[Dict]:
        """Search for relevant insights"""
        collection = self.get_or_create_collection(repo_name, "insights")
        
        try:
            results = collection.query(
                query_texts=[query],
                n_results=n_results
            )
            
            formatted_results = []
            if results['ids'] and len(results['ids'][0]) > 0:
                for i in range(len(results['ids'][0])):
                    formatted_results.append({
                        "id": results['ids'][0][i],
                        "score": 1 - results['distances'][0][i] if results['distances'] else 0,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "document": results['documents'][0][i] if results['documents'] else ""
                    })
            
            return formatted_results
        except Exception as e:
            print(f"Error searching insights: {str(e)}")
            return []
    
    def hybrid_search(self, repo_name: str, query: str, search_types: List[str] = None) -> Dict[str, List[Dict]]:
        """Perform hybrid search across multiple collections"""
        if search_types is None:
            search_types = ["commits", "files", "insights"]
        
        results = {}
        
        if "commits" in search_types:
            results["commits"] = self.search_commits(repo_name, query, n_results=5)
        
        if "files" in search_types:
            results["files"] = self.search_files(repo_name, query, n_results=5)
        
        if "insights" in search_types:
            results["insights"] = self.search_insights(repo_name, query, n_results=3)
        
        return results
    
    def clear_collection(self, repo_name: str, collection_type: str = "commits"):
        """Clear a collection"""
        collection_name = f"{repo_name}_{collection_type}".replace("/", "_").replace("-", "_")[:63]
        
        try:
            self.client.delete_collection(name=collection_name)
            if collection_name in self.collections:
                del self.collections[collection_name]
            return True
        except Exception as e:
            print(f"Error clearing collection: {str(e)}")
            return False
    
    def get_collection_stats(self, repo_name: str) -> Dict[str, int]:
        """Get statistics about indexed data"""
        stats = {}
        
        for collection_type in ["commits", "files", "insights"]:
            try:
                collection = self.get_or_create_collection(repo_name, collection_type)
                stats[collection_type] = collection.count()
            except:
                stats[collection_type] = 0
        
        return stats