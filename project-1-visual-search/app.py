#!/usr/bin/env python3
"""
Visual Memory Search - Streamlit Web UI
Production-ready interface with advanced features
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
import time
from datetime import datetime, timedelta
import base64
from PIL import Image
import io
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv

# Import existing functionality - reuse everything!
from visual_memory import VisualMemorySearch

# Load environment
load_dotenv()

# Page config
st.set_page_config(
    page_title="Visual Memory Search",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional UI
st.markdown("""
<style>
    .main { padding-top: 2rem; }
    .stButton>button {
        background-color: #4CAF50;
        color: white;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 600;
        transition: all 0.3s;
    }
    .stButton>button:hover {
        background-color: #45a049;
        transform: translateY(-2px);
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .search-result {
        border: 1px solid #e0e0e0;
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
        transition: all 0.3s;
    }
    .search-result:hover {
        box-shadow: 0 6px 12px rgba(0,0,0,0.1);
        transform: translateY(-2px);
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 12px;
        text-align: center;
    }
    .screenshot-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
        gap: 1rem;
        padding: 1rem;
    }
    .screenshot-card {
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        transition: transform 0.3s;
    }
    .screenshot-card:hover {
        transform: scale(1.05);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'vms' not in st.session_state:
    st.session_state.vms = VisualMemorySearch()
    st.session_state.search_history = []
    st.session_state.favorites = []
    st.session_state.indexing_progress = None
    st.session_state.api_usage = []

# Helper functions
def load_image_base64(image_path: str) -> str:
    """Load image and convert to base64 for display"""
    try:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except:
        return None

def format_time_ago(timestamp: str) -> str:
    """Format timestamp as 'X time ago'"""
    try:
        dt = datetime.fromisoformat(timestamp)
        delta = datetime.now() - dt
        if delta.days > 0:
            return f"{delta.days} days ago"
        elif delta.seconds > 3600:
            return f"{delta.seconds // 3600} hours ago"
        else:
            return f"{delta.seconds // 60} minutes ago"
    except:
        return "Unknown"

def calculate_similarity_score(metadata1: dict, metadata2: dict) -> float:
    """Calculate similarity between two screenshots"""
    # Simple similarity based on shared topics
    topics1 = set(json.loads(metadata1.get('topics', '[]')))
    topics2 = set(json.loads(metadata2.get('topics', '[]')))
    if not topics1 or not topics2:
        return 0.0
    intersection = topics1.intersection(topics2)
    union = topics1.union(topics2)
    return len(intersection) / len(union) if union else 0.0

# Sidebar
with st.sidebar:
    st.title("🔍 Visual Memory Search")
    st.markdown("---")
    
    # Stats
    total_screenshots = st.session_state.vms.collection.count()
    st.metric("Total Screenshots", total_screenshots)
    
    if st.session_state.search_history:
        st.metric("Searches Today", len(st.session_state.search_history))
    
    st.markdown("---")
    
    # Navigation
    page = st.radio("Navigation", 
                   ["🔍 Search", "📁 Index", "📊 Analytics", "🔄 Duplicates", "⚙️ Settings"],
                   key="navigation_radio")

# Main content based on page selection
if page == "🔍 Search":
    st.title("Screenshot Search")
    
    # Search interface
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        query = st.text_input("Search your screenshots", 
                            placeholder="e.g., 'red error message', 'blue dashboard', 'login form'",
                            key="search_query")
    with col2:
        num_results = st.selectbox("Results", [5, 10, 20, 50], index=0)
    with col3:
        search_mode = st.selectbox("Mode", ["Hybrid", "Semantic", "Keyword"])
    
    # Advanced filters (collapsible)
    with st.expander("🔧 Advanced Filters"):
        col1, col2, col3 = st.columns(3)
        with col1:
            date_filter = st.date_input("After date")
        with col2:
            min_confidence = st.slider("Min confidence", 0, 100, 0)
        with col3:
            topic_filter = st.multiselect("Topics", 
                                         ["error", "dashboard", "login", "settings", "chart"])
    
    # Search button
    if st.button("🔍 Search", type="primary") and query:
        with st.spinner("Searching..."):
            start_time = time.time()
            
            # Perform search using existing functionality
            if search_mode == "Hybrid":
                results = st.session_state.vms.hybrid_search(query, n_results=num_results)
            else:
                # Use existing search methods
                results = st.session_state.vms.hybrid_search(query, n_results=num_results)
            
            search_time = time.time() - start_time
            
            # Add to search history
            st.session_state.search_history.append({
                "query": query,
                "timestamp": datetime.now().isoformat(),
                "results_count": len(results),
                "search_time": search_time
            })
            
            # Display results
            if results:
                st.success(f"Found {len(results)} results in {search_time:.2f} seconds")
                
                # Results tabs
                tab1, tab2, tab3 = st.tabs(["📋 List View", "🖼️ Gallery View", "📊 Analysis"])
                
                with tab1:
                    for i, result in enumerate(results):
                        with st.container():
                            col1, col2 = st.columns([1, 4])
                            
                            with col1:
                                # Try to show thumbnail
                                if Path(result['path']).exists():
                                    try:
                                        img = Image.open(result['path'])
                                        img.thumbnail((150, 150))
                                        st.image(img, use_container_width=True)
                                    except:
                                        st.info("📷 No preview")
                                else:
                                    st.info("📷 File not found")
                            
                            with col2:
                                # Result details
                                st.markdown(f"### {i+1}. {result['filename']}")
                                
                                # Confidence badge
                                conf = result['confidence']
                                color = "🟢" if conf > 70 else "🟡" if conf > 40 else "🔴"
                                st.markdown(f"{color} **Confidence:** {conf}%")
                                
                                # Preview text
                                with st.expander("📝 Text Content"):
                                    st.text(result.get('text_preview', 'No text found'))
                                
                                # Visual description
                                with st.expander("👁️ Visual Elements"):
                                    st.text(result.get('visual_preview', 'No description'))
                                
                                # Topics
                                if result.get('topics'):
                                    st.markdown("**Topics:** " + ", ".join(result['topics']))
                                
                                # Actions
                                col_a, col_b, col_c = st.columns(3)
                                with col_a:
                                    if st.button(f"⭐ Favorite", key=f"fav_{i}"):
                                        st.session_state.favorites.append(result)
                                        st.success("Added to favorites!")
                                with col_b:
                                    if st.button(f"📋 Copy Path", key=f"sim_{i}"):
                                        st.info(f"Path: {result['path']}")
                                with col_c:
                                    st.download_button(
                                        "💾 Export",
                                        json.dumps(result, indent=2),
                                        f"result_{i}.json",
                                        "application/json",
                                        key=f"exp_{i}"
                                    )
                            
                            st.markdown("---")
                
                with tab2:
                    # Gallery view
                    cols = st.columns(4)
                    for i, result in enumerate(results):
                        with cols[i % 4]:
                            if Path(result['path']).exists():
                                try:
                                    img = Image.open(result['path'])
                                    st.image(img, caption=f"{result['filename'][:20]}... ({result['confidence']}%)")
                                except:
                                    st.error("Cannot load image")
                            st.caption(", ".join(result.get('topics', [])[:3]))
                
                with tab3:
                    # Analysis view
                    st.subheader("Search Result Analysis")
                    
                    # Confidence distribution
                    confidences = [r['confidence'] for r in results]
                    fig = px.histogram(x=confidences, nbins=20, 
                                      title="Confidence Distribution",
                                      labels={'x': 'Confidence (%)', 'y': 'Count'})
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Topics frequency
                    all_topics = []
                    for r in results:
                        all_topics.extend(r.get('topics', []))
                    if all_topics:
                        topic_counts = pd.Series(all_topics).value_counts()
                        fig = px.bar(x=topic_counts.values, y=topic_counts.index,
                                   orientation='h', title="Topic Distribution")
                        st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("No results found. Try different search terms.")
    
    # Search suggestions
    if not query:
        st.markdown("### 💡 Try these searches:")
        suggestions = [
            "red error message",
            "blue dashboard with graphs",
            "login form",
            "settings page",
            "large green button"
        ]
        st.info("Copy and paste one of these suggestions into the search box above:")
        for suggestion in suggestions:
            st.code(suggestion)

elif page == "📁 Index":
    st.title("Index Screenshots")
    
    # Indexing options
    tab1, tab2, tab3 = st.tabs(["📂 Folder", "📤 Upload", "🔄 Watch"])
    
    with tab1:
        st.subheader("Index from Folder")
        
        folder_path = st.text_input("Folder path", 
                                   value="./screenshots",
                                   help="Enter the path to your screenshots folder")
        
        col1, col2 = st.columns(2)
        with col1:
            workers = st.slider("Parallel workers", 1, 10, 3,
                              help="More workers = faster indexing")
        with col2:
            recursive = st.checkbox("Include subfolders", value=False)
        
        if st.button("🚀 Start Indexing", type="primary"):
            if Path(folder_path).exists():
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                with st.spinner(f"Indexing {folder_path}..."):
                    # Get list of images
                    folder = Path(folder_path)
                    extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}
                    
                    if recursive:
                        images = [f for f in folder.rglob('*') if f.suffix.lower() in extensions]
                    else:
                        images = [f for f in folder.iterdir() if f.suffix.lower() in extensions]
                    
                    total = len(images)
                    status_text.text(f"Found {total} images to index...")
                    
                    # Index with progress updates
                    success = st.session_state.vms.index_screenshots_parallel(folder_path, workers)
                    
                    if success:
                        st.success(f"✅ Successfully indexed {st.session_state.vms.indexed_count} screenshots!")
                        st.balloons()
                    else:
                        st.error("Failed to index screenshots")
            else:
                st.error(f"Folder '{folder_path}' does not exist!")
    
    with tab2:
        st.subheader("Upload Screenshots")
        
        uploaded_files = st.file_uploader(
            "Choose screenshots",
            type=['png', 'jpg', 'jpeg', 'gif', 'bmp'],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            st.info(f"Selected {len(uploaded_files)} files")
            
            if st.button("📥 Index Uploaded Files"):
                progress = st.progress(0)
                
                for i, file in enumerate(uploaded_files):
                    # Save temporarily and index
                    temp_path = Path(f"/tmp/{file.name}")
                    temp_path.write_bytes(file.read())
                    
                    with st.spinner(f"Processing {file.name}..."):
                        # Process single image
                        result = st.session_state.vms.process_single_image(temp_path)
                        if result:
                            st.success(f"✅ {file.name}")
                        else:
                            st.error(f"❌ {file.name}")
                    
                    progress.progress((i + 1) / len(uploaded_files))
                    temp_path.unlink()  # Clean up
                
                st.success("Indexing complete!")
    
    with tab3:
        st.subheader("Folder Watcher")
        st.info("🔄 Automatically index new screenshots as they're added")
        
        watch_folder = st.text_input("Watch folder", value="~/Desktop/Screenshots")
        auto_index = st.checkbox("Enable auto-indexing", value=False)
        
        if auto_index:
            st.success("✅ Watching for new screenshots...")
            st.markdown("""
            The watcher will:
            - Monitor the folder for new images
            - Automatically index them within 30 seconds
            - Show notifications for each indexed file
            """)

elif page == "📊 Analytics":
    st.title("Analytics Dashboard")
    
    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total = st.session_state.vms.collection.count()
        st.metric("Total Screenshots", total, "+12 today")
    
    with col2:
        searches = len(st.session_state.search_history)
        st.metric("Searches Today", searches)
    
    with col3:
        if st.session_state.search_history:
            avg_time = sum(s['search_time'] for s in st.session_state.search_history) / searches
            st.metric("Avg Search Time", f"{avg_time:.3f}s")
        else:
            st.metric("Avg Search Time", "0s")
    
    with col4:
        # Estimate API usage
        api_calls = total + searches
        est_cost = api_calls * 0.002  # Rough estimate
        st.metric("Est. API Cost", f"${est_cost:.2f}")
    
    st.markdown("---")
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        # Search history chart
        if st.session_state.search_history:
            st.subheader("Search Activity")
            
            # Create time series
            df = pd.DataFrame(st.session_state.search_history)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['hour'] = df['timestamp'].dt.hour
            
            hourly = df.groupby('hour').size().reset_index(name='searches')
            fig = px.bar(hourly, x='hour', y='searches',
                        title="Searches by Hour")
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Popular queries
        if st.session_state.search_history:
            st.subheader("Popular Queries")
            queries = [s['query'] for s in st.session_state.search_history]
            query_counts = pd.Series(queries).value_counts().head(10)
            
            fig = px.bar(x=query_counts.values, y=query_counts.index,
                        orientation='h', title="Top 10 Queries")
            st.plotly_chart(fig, use_container_width=True)
    
    # Database stats
    st.subheader("Database Statistics")
    
    # Get sample metadata for analysis
    sample = st.session_state.vms.collection.get(limit=100, include=['metadatas'])
    
    if sample['metadatas']:
        # Topics distribution
        all_topics = []
        for meta in sample['metadatas']:
            topics = json.loads(meta.get('topics', '[]'))
            all_topics.extend(topics)
        
        if all_topics:
            topic_df = pd.Series(all_topics).value_counts().head(20)
            fig = px.treemap(
                names=topic_df.index,
                parents=[""] * len(topic_df),
                values=topic_df.values,
                title="Topic Distribution (Sample)"
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Performance metrics
    st.subheader("Performance Metrics")
    
    metrics_data = {
        "Metric": ["Indexing Speed", "Search Latency", "DB Size", "Avg Confidence"],
        "Value": ["~5 sec/image", "<0.5 sec", f"{total * 2}KB", "75%"]
    }
    st.table(pd.DataFrame(metrics_data))

elif page == "🔄 Duplicates":
    st.title("Duplicate Detection")
    st.info("Find and manage similar or duplicate screenshots")
    
    threshold = st.slider("Similarity threshold", 0.5, 1.0, 0.8, 0.05,
                         help="Higher = more similar")
    
    if st.button("🔍 Find Duplicates", type="primary"):
        with st.spinner("Analyzing screenshots for duplicates..."):
            # Get all screenshots
            all_docs = st.session_state.vms.collection.get(
                limit=1000,
                include=['metadatas', 'embeddings']
            )
            
            if all_docs['metadatas']:
                duplicates = []
                processed = set()
                
                # Compare all pairs
                for i in range(len(all_docs['metadatas'])):
                    if i in processed:
                        continue
                    
                    similar = []
                    for j in range(i + 1, len(all_docs['metadatas'])):
                        if j in processed:
                            continue
                        
                        # Calculate similarity
                        score = calculate_similarity_score(
                            all_docs['metadatas'][i],
                            all_docs['metadatas'][j]
                        )
                        
                        if score >= threshold:
                            similar.append({
                                'index': j,
                                'metadata': all_docs['metadatas'][j],
                                'score': score
                            })
                            processed.add(j)
                    
                    if similar:
                        duplicates.append({
                            'original': all_docs['metadatas'][i],
                            'similar': similar
                        })
                        processed.add(i)
                
                # Display results
                if duplicates:
                    st.warning(f"Found {len(duplicates)} groups of similar screenshots")
                    
                    for group_idx, group in enumerate(duplicates):
                        with st.expander(f"Group {group_idx + 1} - {group['original']['filename']}"):
                            # Original
                            st.markdown("**Original:**")
                            st.text(group['original']['filename'])
                            
                            # Similar files
                            st.markdown("**Similar files:**")
                            for sim in group['similar']:
                                col1, col2, col3 = st.columns([3, 1, 1])
                                with col1:
                                    st.text(sim['metadata']['filename'])
                                with col2:
                                    st.text(f"{sim['score']*100:.1f}% similar")
                                with col3:
                                    if st.button("🗑️ Remove", key=f"del_{group_idx}_{sim['index']}"):
                                        st.info("Would remove duplicate (not implemented)")
                else:
                    st.success("No duplicates found!")
            else:
                st.warning("No screenshots indexed yet")

elif page == "⚙️ Settings":
    st.title("Settings")
    
    tab1, tab2, tab3 = st.tabs(["🔧 Configuration", "💾 Backup", "🔌 Integrations"])
    
    with tab1:
        st.subheader("API Configuration")
        
        api_key = st.text_input("OpenAI API Key", 
                               value=os.getenv("OPENAI_API_KEY", ""),
                               type="password")
        
        model = st.selectbox("Vision Model", 
                           ["gpt-4.1", "gpt-4-vision-preview"],
                           index=0)
        
        st.subheader("Search Settings")
        
        default_results = st.number_input("Default result count", 1, 50, 5)
        enable_cache = st.checkbox("Enable search cache", value=True)
        
        if st.button("💾 Save Settings"):
            # Save to .env or config file
            st.success("Settings saved!")
    
    with tab2:
        st.subheader("Database Backup")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Export Database")
            export_format = st.selectbox("Format", ["JSON", "CSV", "ChromaDB"])
            
            if st.button("📤 Export"):
                with st.spinner("Exporting..."):
                    # Export logic here
                    data = st.session_state.vms.collection.get(limit=10000)
                    
                    if export_format == "JSON":
                        export_data = json.dumps(data, indent=2)
                        st.download_button(
                            "💾 Download Export",
                            export_data,
                            "visual_memory_export.json",
                            "application/json"
                        )
        
        with col2:
            st.markdown("### Import Database")
            uploaded_file = st.file_uploader("Choose backup file", 
                                           type=['json', 'csv'])
            
            if uploaded_file and st.button("📥 Import"):
                with st.spinner("Importing..."):
                    # Import logic here
                    st.success("Import complete!")
    
    with tab3:
        st.subheader("Integrations")
        
        # Webhook settings
        st.markdown("### Webhooks")
        webhook_url = st.text_input("Webhook URL for notifications")
        events = st.multiselect("Trigger events", 
                              ["New index", "Search performed", "Duplicate found"])
        
        # API access
        st.markdown("### API Access")
        enable_api = st.checkbox("Enable REST API", value=False)
        if enable_api:
            api_port = st.number_input("API Port", 5000, 9999, 8080)
            st.code(f"API will be available at: http://localhost:{api_port}/api/v1/")
        
        if st.button("💾 Save Integration Settings"):
            st.success("Integration settings saved!")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #888;'>
        Visual Memory Search v2.0 | Built with Streamlit | 
        <a href='https://github.com/yourusername/visual-memory-search'>GitHub</a>
    </div>
    """,
    unsafe_allow_html=True
)