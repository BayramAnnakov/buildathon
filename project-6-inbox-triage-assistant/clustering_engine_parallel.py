import os
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple, Callable, Optional
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score
import openai
from dotenv import load_dotenv
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import asyncio
from functools import partial
import threading
from queue import Queue

load_dotenv()

# Initialize OpenAI client
client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

class ParallelClusteringEngine:
    def __init__(self, progress_callback: Optional[Callable] = None):
        """
        Initialize the parallel clustering engine
        
        Args:
            progress_callback: Function to call with progress updates
        """
        self.progress_callback = progress_callback or (lambda x, y: None)
        self.embedding_cache = {}
        self.progress_queue = Queue()
        
    def update_progress(self, message: str, percentage: float):
        """Send progress update to callback"""
        self.progress_callback(message, percentage)
        
    def generate_embeddings_parallel(self, texts: List[str], batch_size: int = 25, max_workers: int = 5) -> np.ndarray:
        """Generate embeddings in parallel for faster processing"""
        total_texts = len(texts)
        embeddings = [None] * total_texts
        completed = 0
        
        def process_batch(batch_data: Tuple[int, List[str]]) -> Tuple[int, List[List[float]]]:
            """Process a single batch of texts"""
            start_idx, batch_texts = batch_data
            try:
                # Check cache first
                cached_embeddings = []
                texts_to_process = []
                indices_to_process = []
                
                for i, text in enumerate(batch_texts):
                    text_hash = hash(text)
                    if text_hash in self.embedding_cache:
                        cached_embeddings.append((start_idx + i, self.embedding_cache[text_hash]))
                    else:
                        texts_to_process.append(text)
                        indices_to_process.append(start_idx + i)
                
                # Process uncached texts
                if texts_to_process:
                    response = client.embeddings.create(
                        input=texts_to_process,
                        model="text-embedding-3-small"
                    )
                    
                    new_embeddings = []
                    for idx, item in enumerate(response.data):
                        embedding = item.embedding
                        text_hash = hash(texts_to_process[idx])
                        self.embedding_cache[text_hash] = embedding
                        new_embeddings.append((indices_to_process[idx], embedding))
                    
                    return cached_embeddings + new_embeddings
                
                return cached_embeddings
                
            except Exception as e:
                print(f"Error in batch {start_idx}: {e}")
                # Return zero embeddings for failed batch
                return [(start_idx + i, [0]*1536) for i in range(len(batch_texts))]
        
        # Prepare batches
        batches = []
        for i in range(0, total_texts, batch_size):
            batch = texts[i:i+batch_size]
            batches.append((i, batch))
        
        self.update_progress("🚀 Starting parallel embedding generation...", 0)
        
        # Process batches in parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(process_batch, batch): batch for batch in batches}
            
            for future in as_completed(futures):
                batch_embeddings = future.result()
                for idx, embedding in batch_embeddings:
                    embeddings[idx] = embedding
                
                completed += len(batch_embeddings)
                progress = (completed / total_texts) * 100
                self.update_progress(
                    f"🧠 Generating embeddings: {completed}/{total_texts} emails processed",
                    progress * 0.3  # Embeddings are 30% of total progress
                )
        
        return np.array(embeddings)
    
    def perform_clustering_with_visualization(self, embeddings: np.ndarray, n_clusters: int = None,
                                             min_clusters: int = 3, max_clusters: int = 8) -> Tuple[np.ndarray, int, np.ndarray]:
        """
        Perform clustering and generate visualization coordinates
        
        Returns:
            labels: Cluster labels for each email
            n_clusters: Number of clusters created
            coords_2d: 2D coordinates for visualization
        """
        if len(embeddings) < min_clusters:
            return np.zeros(len(embeddings)), 1, np.zeros((len(embeddings), 2))
        
        self.update_progress("🔍 Normalizing embeddings...", 30)
        
        # Normalize embeddings
        scaler = StandardScaler()
        normalized_embeddings = scaler.fit_transform(embeddings)
        
        # Determine optimal number of clusters if not specified
        if n_clusters is None:
            self.update_progress("📊 Finding optimal number of clusters...", 35)
            n_clusters = self._find_optimal_clusters(normalized_embeddings, min_clusters, max_clusters)
        
        self.update_progress(f"🎯 Creating {n_clusters} clusters...", 40)
        
        # Perform clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(normalized_embeddings)
        
        self.update_progress("🎨 Generating visualization coordinates...", 45)
        
        # Generate 2D coordinates for visualization using t-SNE
        coords_2d = self._generate_tsne_coords(normalized_embeddings)
        
        return labels, n_clusters, coords_2d
    
    def _find_optimal_clusters(self, embeddings: np.ndarray, min_clusters: int, max_clusters: int) -> int:
        """Find optimal number of clusters using elbow method + silhouette score"""
        
        # Limit range based on data size
        max_possible = min(max_clusters, len(embeddings) - 1)
        K_range = range(min_clusters, max_possible + 1)
        
        if len(K_range) < 2:
            return min_clusters
        
        inertias = []
        silhouette_scores = []
        
        self.update_progress("🔍 Finding optimal number of clusters...", 35)
        
        for k in K_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(embeddings)
            
            # Calculate inertia for elbow method
            inertias.append(kmeans.inertia_)
            
            # Calculate silhouette score
            if k > 1:  # Silhouette score requires at least 2 clusters
                score = silhouette_score(embeddings, labels, sample_size=min(5000, len(embeddings)))
                silhouette_scores.append(score)
            else:
                silhouette_scores.append(0)
        
        # Method 1: Elbow method
        elbow_k = min_clusters
        if len(inertias) > 2:
            diffs = np.diff(inertias)
            diffs2 = np.diff(diffs)
            if len(diffs2) > 0:
                elbow_k = np.argmax(diffs2) + min_clusters + 1
        
        # Method 2: Best silhouette score
        silhouette_k = min_clusters
        if silhouette_scores:
            best_silhouette_idx = np.argmax(silhouette_scores)
            silhouette_k = list(K_range)[best_silhouette_idx]
        
        # Combine methods: prefer silhouette if it's close to elbow
        if abs(silhouette_k - elbow_k) <= 1:
            optimal_k = silhouette_k
        else:
            # Weight both methods
            optimal_k = int((elbow_k + silhouette_k) / 2)
        
        # Ensure within bounds
        optimal_k = min(max(optimal_k, min_clusters), max_possible)
        
        print(f"📊 Optimal clusters detected: {optimal_k}")
        print(f"   - Elbow method suggested: {elbow_k}")
        print(f"   - Silhouette score suggested: {silhouette_k}")
        
        return optimal_k
    
    def _generate_tsne_coords(self, embeddings: np.ndarray) -> np.ndarray:
        """Generate 2D coordinates using t-SNE for visualization"""
        try:
            # Use fewer components for speed
            tsne = TSNE(n_components=2, random_state=42, perplexity=min(30, len(embeddings)-1))
            coords = tsne.fit_transform(embeddings)
            
            # Normalize coordinates to [0, 1] range
            coords_normalized = (coords - coords.min(axis=0)) / (coords.max(axis=0) - coords.min(axis=0))
            return coords_normalized
        except Exception as e:
            print(f"Error generating t-SNE coordinates: {e}")
            # Return random coordinates as fallback
            return np.random.rand(len(embeddings), 2)
    
    def analyze_clusters_parallel(self, df: pd.DataFrame, n_clusters: int, max_workers: int = 3) -> List[Dict]:
        """Analyze clusters in parallel using GPT-4.1"""
        cluster_insights = []
        
        def analyze_single_cluster(cluster_data: Tuple[int, pd.DataFrame]) -> Dict:
            """Analyze a single cluster"""
            cluster_id, cluster_df = cluster_data
            
            # Sample emails from cluster
            sample_size = min(10, len(cluster_df))
            sample = cluster_df.sample(n=sample_size) if len(cluster_df) > sample_size else cluster_df
            
            # Prepare context
            email_summaries = []
            for _, email in sample.iterrows():
                email_summaries.append(f"- From: {email['sender_name']} | Subject: {email['subject']}")
            
            # Check for important keywords
            important_keywords = ['submission', 'urgent', 'deadline', 'important', 'action required', 
                                 'reply', 'response needed', 'follow up', 'meeting', 'interview',
                                 'payment', 'invoice', 'confirmation', 'verify']
            
            has_important = any(keyword in ' '.join(email_summaries).lower() for keyword in important_keywords)
            
            prompt = f"""Analyze this cluster of {len(cluster_df)} emails and provide insights.

Sample emails from this cluster:
{chr(10).join(email_summaries)}

Common senders: {', '.join(cluster_df['sender_email'].value_counts().head(3).index.tolist())}

IMPORTANT: Look for action items, questions, or requests that need responses. 
Emails containing words like "submission", "did you", questions, or requests should be marked as HIGH priority.
{"NOTE: This cluster contains potentially important/actionable emails!" if has_important else ""}

Provide a JSON response with:
1. "theme": A short descriptive name (2-4 words) - be specific about the content
2. "description": One-sentence description of what these emails are about
3. "action": Specific recommended action (e.g., "Reply to questions", "Review submissions", "Archive newsletters")
4. "priority": Priority level - use "high" for emails needing responses or containing questions/requests, "medium" for work-related, "low" for newsletters/promotions
5. "category": Category type (action_required/work/personal/newsletters/promotions/notifications/receipts/social)
6. "time_saved": Estimated minutes saved by bulk processing
7. "emoji": An emoji representing this cluster (use 🔴 for high priority, 🟡 for medium, 🟢 for low)

Remember: Emails with questions (containing "?"), requests for action, or from work colleagues should typically be HIGH priority.
"""
            
            try:
                response = client.chat.completions.create(
                    model="gpt-4.1",
                    messages=[
                        {"role": "system", "content": "You are an email organization expert."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    response_format={"type": "json_object"}
                )
                
                result = json.loads(response.choices[0].message.content)
                result['cluster_id'] = cluster_id
                result['email_count'] = len(cluster_df)
                
                # Add visualization data
                cluster_coords = df[df['cluster'] == cluster_id][['x', 'y']].values if 'x' in df.columns else None
                if cluster_coords is not None:
                    result['center_x'] = float(cluster_coords[:, 0].mean())
                    result['center_y'] = float(cluster_coords[:, 1].mean())
                
                return result
                
            except Exception as e:
                print(f"Error analyzing cluster {cluster_id}: {e}")
                return {
                    'cluster_id': cluster_id,
                    'theme': f'Cluster {cluster_id + 1}',
                    'description': f'Group of {len(cluster_df)} emails',
                    'action': 'Review these emails',
                    'priority': 'medium',
                    'category': 'other',
                    'email_count': len(cluster_df),
                    'time_saved': max(1, len(cluster_df) // 10),
                    'emoji': '📧'
                }
        
        self.update_progress("🤖 Analyzing clusters with GPT-4.1...", 50)
        
        # Prepare cluster data
        cluster_data = [(i, df[df['cluster'] == i]) for i in range(n_clusters)]
        
        # Analyze clusters in parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(analyze_single_cluster, data): data for data in cluster_data}
            
            completed = 0
            for future in as_completed(futures):
                result = future.result()
                cluster_insights.append(result)
                
                completed += 1
                progress = 50 + (completed / n_clusters) * 40  # 50-90% progress
                self.update_progress(
                    f"🎨 Analyzing clusters: {completed}/{n_clusters} completed",
                    progress
                )
        
        # Sort by priority
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        cluster_insights.sort(key=lambda x: (priority_order.get(x['priority'], 3), -x['email_count']))
        
        return cluster_insights
    
    def cluster_emails_parallel(self, df: pd.DataFrame, n_clusters: int = None,
                               progress_callback: Optional[Callable] = None) -> Tuple[pd.DataFrame, List[Dict], Dict]:
        """
        Main function to cluster emails with parallel processing
        
        Returns:
            df: DataFrame with cluster assignments and visualization coordinates
            insights: List of cluster insights
            stats: Processing statistics
        """
        if progress_callback:
            self.progress_callback = progress_callback
        
        start_time = time.time()
        stats = {}
        
        if df.empty:
            return df, [], stats
        
        # Prepare email text
        self.update_progress("📝 Preparing email text...", 5)
        texts = self._prepare_email_text(df)
        
        # Generate embeddings in parallel
        embedding_start = time.time()
        embeddings = self.generate_embeddings_parallel(texts)
        stats['embedding_time'] = time.time() - embedding_start
        
        # Perform clustering with visualization
        clustering_start = time.time()
        labels, n_clusters, coords_2d = self.perform_clustering_with_visualization(embeddings, n_clusters)
        stats['clustering_time'] = time.time() - clustering_start
        
        # Add results to dataframe
        df['cluster'] = labels
        df['x'] = coords_2d[:, 0]
        df['y'] = coords_2d[:, 1]
        
        # Analyze clusters in parallel
        analysis_start = time.time()
        cluster_insights = self.analyze_clusters_parallel(df, n_clusters)
        stats['analysis_time'] = time.time() - analysis_start
        
        # Final statistics
        stats['total_time'] = time.time() - start_time
        stats['emails_processed'] = len(df)
        stats['clusters_created'] = n_clusters
        stats['embeddings_cached'] = len(self.embedding_cache)
        
        self.update_progress("✅ Processing complete!", 100)
        
        return df, cluster_insights, stats
    
    def _prepare_email_text(self, df: pd.DataFrame) -> List[str]:
        """Prepare email text for embedding generation"""
        texts = []
        for _, row in df.iterrows():
            text = f"Subject: {row['subject']}\nFrom: {row['sender_name']} ({row['sender_email']})\nContent: {row['snippet'][:500]}"
            texts.append(text)
        return texts