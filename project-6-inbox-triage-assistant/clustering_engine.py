import os
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
import openai
from dotenv import load_dotenv
import json
import time
from collections import Counter

load_dotenv()

# Initialize OpenAI client
client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

def generate_embeddings(texts: List[str], batch_size: int = 100) -> np.ndarray:
    """Generate embeddings for a list of texts using OpenAI API"""
    embeddings = []
    
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        try:
            response = client.embeddings.create(
                input=batch,
                model="text-embedding-3-small"
            )
            batch_embeddings = [item.embedding for item in response.data]
            embeddings.extend(batch_embeddings)
            
            if i % 100 == 0 and i > 0:
                print(f"Generated embeddings for {i}/{len(texts)} emails...")
                time.sleep(0.1)  # Rate limiting
        except Exception as e:
            print(f"Error generating embeddings: {e}")
            # Return zeros for failed embeddings
            embeddings.extend([[0]*1536 for _ in range(len(batch))])
    
    return np.array(embeddings)

def prepare_email_text(df: pd.DataFrame) -> List[str]:
    """Prepare email text for embedding generation"""
    texts = []
    for _, row in df.iterrows():
        # Combine subject, sender, and snippet for better context
        text = f"Subject: {row['subject']}\nFrom: {row['sender_name']} ({row['sender_email']})\nContent: {row['snippet'][:500]}"
        texts.append(text)
    return texts

def perform_clustering(embeddings: np.ndarray, n_clusters: int = None, min_clusters: int = 3, max_clusters: int = 8) -> Tuple[np.ndarray, int]:
    """Perform clustering on embeddings"""
    if len(embeddings) < min_clusters:
        return np.zeros(len(embeddings)), 1
    
    # Normalize embeddings
    scaler = StandardScaler()
    normalized_embeddings = scaler.fit_transform(embeddings)
    
    if n_clusters is None:
        # Determine optimal number of clusters using elbow method
        inertias = []
        K_range = range(min_clusters, min(max_clusters + 1, len(embeddings)))
        
        for k in K_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(normalized_embeddings)
            inertias.append(kmeans.inertia_)
        
        # Find elbow point (simplified)
        if len(inertias) > 2:
            diffs = np.diff(inertias)
            diffs2 = np.diff(diffs)
            elbow = np.argmax(diffs2) + min_clusters + 1
            n_clusters = min(max(elbow, min_clusters), max_clusters)
        else:
            n_clusters = min_clusters
    
    # Perform final clustering
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(normalized_embeddings)
    
    return labels, n_clusters

def analyze_cluster_with_gpt(cluster_emails: pd.DataFrame, cluster_id: int) -> Dict[str, Any]:
    """Use GPT-4.1 to analyze a cluster and generate insights"""
    # Sample emails from cluster (max 10)
    sample_size = min(10, len(cluster_emails))
    sample = cluster_emails.sample(n=sample_size) if len(cluster_emails) > sample_size else cluster_emails
    
    # Prepare context for GPT
    email_summaries = []
    for _, email in sample.iterrows():
        email_summaries.append(f"- From: {email['sender_name']} | Subject: {email['subject']}")
    
    prompt = f"""Analyze this cluster of {len(cluster_emails)} emails and provide insights.

Sample emails from this cluster:
{chr(10).join(email_summaries)}

Common senders in cluster: {', '.join(cluster_emails['sender_email'].value_counts().head(3).index.tolist())}

Provide a JSON response with:
1. "theme": A short descriptive name for this cluster (2-4 words)
2. "description": A one-sentence description of what these emails are about
3. "action": Recommended action for these emails (e.g., "Archive old promotions", "Review and respond", "Unsubscribe from newsletters")
4. "priority": Priority level (high/medium/low)
5. "category": Category type (newsletters/promotions/work/personal/notifications/receipts/other)
6. "time_saved": Estimated minutes saved by bulk processing
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": "You are an email organization expert. Provide concise, actionable insights about email clusters."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        result = json.loads(response.choices[0].message.content)
        result['cluster_id'] = cluster_id
        result['email_count'] = len(cluster_emails)
        return result
    
    except Exception as e:
        print(f"Error analyzing cluster {cluster_id}: {e}")
        # Fallback analysis
        return {
            'cluster_id': cluster_id,
            'theme': f'Cluster {cluster_id + 1}',
            'description': f'Group of {len(cluster_emails)} similar emails',
            'action': 'Review these emails',
            'priority': 'medium',
            'category': 'other',
            'email_count': len(cluster_emails),
            'time_saved': max(1, len(cluster_emails) // 10)
        }

def cluster_emails(df: pd.DataFrame, n_clusters: int = None) -> Tuple[pd.DataFrame, List[Dict]]:
    """Main function to cluster emails and generate insights"""
    if df.empty:
        return df, []
    
    print("Preparing email text for embedding...")
    texts = prepare_email_text(df)
    
    print("Generating embeddings...")
    embeddings = generate_embeddings(texts)
    
    print("Performing clustering...")
    labels, n_clusters = perform_clustering(embeddings, n_clusters)
    
    # Add cluster labels to dataframe
    df['cluster'] = labels
    
    print(f"Analyzing {n_clusters} clusters with GPT-4.1...")
    cluster_insights = []
    
    for cluster_id in range(n_clusters):
        cluster_df = df[df['cluster'] == cluster_id]
        if not cluster_df.empty:
            insights = analyze_cluster_with_gpt(cluster_df, cluster_id)
            cluster_insights.append(insights)
    
    # Sort clusters by priority and email count
    priority_order = {'high': 0, 'medium': 1, 'low': 2}
    cluster_insights.sort(key=lambda x: (priority_order.get(x['priority'], 3), -x['email_count']))
    
    return df, cluster_insights

def get_cluster_statistics(df: pd.DataFrame, cluster_id: int) -> Dict:
    """Get detailed statistics for a cluster"""
    cluster_df = df[df['cluster'] == cluster_id]
    
    # Top senders
    top_senders = cluster_df['sender_email'].value_counts().head(5).to_dict()
    
    # Date range
    if 'date' in cluster_df.columns and cluster_df['date'].notna().any():
        date_range = {
            'oldest': cluster_df['date'].min(),
            'newest': cluster_df['date'].max()
        }
    else:
        date_range = {'oldest': None, 'newest': None}
    
    # Common words in subjects
    all_subjects = ' '.join(cluster_df['subject'].fillna('').tolist()).lower()
    words = [w for w in all_subjects.split() if len(w) > 4]
    common_words = Counter(words).most_common(5)
    
    return {
        'total_emails': len(cluster_df),
        'top_senders': top_senders,
        'date_range': date_range,
        'common_words': common_words,
        'avg_size': cluster_df['size'].mean() if 'size' in cluster_df.columns else 0
    }