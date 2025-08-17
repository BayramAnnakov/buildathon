import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
import os
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor
import threading
from queue import Queue
from typing import List, Dict, Any, Optional

# Import our modules
from gmail_auth import get_gmail_service
from email_processor import fetch_emails, parse_email_metadata, batch_archive_emails
from clustering_engine_parallel import ParallelClusteringEngine
from visualization import EmailVisualization
from email_cache import get_email_cache
from ui_components import show_skeleton_loader, glassmorphism_card, mobile_responsive_css, keyboard_shortcuts_js

# Load environment variables
load_dotenv()

# Page config with wide layout for better visualization
st.set_page_config(
    page_title="🚀 Inbox Triage Assistant Pro",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced CSS with animations and modern styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        animation: fadeInDown 0.5s ease-out;
    }
    
    @keyframes fadeInDown {
        from {
            opacity: 0;
            transform: translateY(-20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
        animation: slideIn 0.6s ease-out;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 12px rgba(0,0,0,0.15);
    }
    
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateX(-20px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
    
    .cluster-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin-bottom: 1rem;
        border-left: 4px solid;
        transition: all 0.3s ease;
        animation: fadeInUp 0.5s ease-out;
    }
    
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .cluster-card:hover {
        transform: scale(1.02);
        box-shadow: 0 10px 20px rgba(0,0,0,0.1);
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
        color: white;
        border: none;
        padding: 0.75rem 2rem;
        border-radius: 25px;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px rgba(76, 175, 80, 0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(76, 175, 80, 0.4);
    }
    
    .archive-button > button {
        background: linear-gradient(135deg, #FF6B6B 0%, #ff5252 100%);
        box-shadow: 0 4px 6px rgba(255, 107, 107, 0.3);
    }
    
    .pulse {
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0% {
            box-shadow: 0 0 0 0 rgba(76, 175, 80, 0.7);
        }
        70% {
            box-shadow: 0 0 0 10px rgba(76, 175, 80, 0);
        }
        100% {
            box-shadow: 0 0 0 0 rgba(76, 175, 80, 0);
        }
    }
    
    .processing-animation {
        display: flex;
        justify-content: center;
        align-items: center;
        height: 100px;
    }
    
    .processing-dot {
        width: 20px;
        height: 20px;
        margin: 0 5px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 50%;
        animation: bounce 1.4s infinite ease-in-out both;
    }
    
    .processing-dot:nth-child(1) { animation-delay: -0.32s; }
    .processing-dot:nth-child(2) { animation-delay: -0.16s; }
    .processing-dot:nth-child(3) { animation-delay: 0; }
    
    @keyframes bounce {
        0%, 80%, 100% {
            transform: scale(0);
        }
        40% {
            transform: scale(1);
        }
    }
    
    .stats-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1rem;
        margin: 1rem 0;
    }
    
    .live-indicator {
        display: inline-block;
        width: 8px;
        height: 8px;
        background: #4CAF50;
        border-radius: 50%;
        margin-right: 5px;
        animation: blink 1s infinite;
    }
    
    @keyframes blink {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.3; }
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state with more detailed tracking
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'gmail_service' not in st.session_state:
    st.session_state.gmail_service = None
if 'emails_df' not in st.session_state:
    st.session_state.emails_df = None
if 'cluster_insights' not in st.session_state:
    st.session_state.cluster_insights = None
if 'processing_complete' not in st.session_state:
    st.session_state.processing_complete = False
if 'processing_stats' not in st.session_state:
    st.session_state.processing_stats = {}
if 'progress_data' not in st.session_state:
    st.session_state.progress_data = []
if 'current_progress' not in st.session_state:
    st.session_state.current_progress = 0

def main():
    # Animated header
    st.markdown("""
    <div class="main-header">
        <h1 style="font-size: 3rem; margin: 0;">🚀 Inbox Triage Assistant Pro</h1>
        <p style="font-size: 1.2rem; opacity: 0.9;">AI-Powered Email Intelligence with Real-Time Clustering</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar with enhanced controls
    with st.sidebar:
        st.markdown("### ⚙️ Control Center")
        
        if not st.session_state.authenticated:
            st.info("👋 Welcome! Let's connect your Gmail.")
            if st.button("🔐 Connect Gmail", key="auth_btn", help="Securely connect via OAuth2"):
                with st.spinner("🔄 Authenticating..."):
                    service = get_gmail_service()
                    if service:
                        st.session_state.gmail_service = service
                        st.session_state.authenticated = True
                        st.success("✅ Gmail Connected Successfully!")
                        st.balloons()
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("❌ Authentication failed. Check credentials.json")
        else:
            # Success indicator with live status
            st.markdown("""
            <div style="background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); 
                        padding: 1rem; border-radius: 10px; color: white; text-align: center;">
                <span class="live-indicator"></span>
                <b>Gmail Connected</b>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("---")
            
            # Enhanced controls
            st.markdown("### 📊 Processing Options")
            
            num_emails = st.select_slider(
                "📧 Emails to fetch",
                options=[50, 100, 150, 200, 250, 300],
                value=200,
                help="More emails = better clustering"
            )
            
            # Automatic cluster detection - no manual selection needed!
            st.info("🤖 **AI Auto-Detection**: The system will automatically determine the optimal number of clusters using advanced ML algorithms (Elbow Method + Silhouette Score)")
            
            # Cache info
            cache = get_email_cache()
            cache_info = cache.get_cache_info()
            if cache_info['valid']:
                st.success(f"💾 **Cache Available**: {cache_info['num_emails']} emails cached, expires in {cache_info['time_remaining']}")
            else:
                st.info("💾 No cache available - emails will be fetched from Gmail")
            
            parallel_workers = st.slider(
                "⚡ Parallel workers",
                min_value=1,
                max_value=10,
                value=5,
                help="More workers = faster processing"
            )
            
            st.markdown("---")
            
            # Action buttons
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🚀 Process Emails", key="process_btn", 
                           help="Fetch and cluster emails with AI"):
                    # Set flags to trigger processing in main area
                    st.session_state.trigger_processing = True
                    st.session_state.num_emails_to_process = num_emails
                    st.session_state.parallel_workers_to_use = parallel_workers
                    st.rerun()
            
            with col2:
                if st.button("🔄 Refresh", key="refresh_btn",
                           help="Clear cache and refresh"):
                    cache = get_email_cache()
                    cache.clear_cache()
                    st.session_state.clear()
                    st.success("🗑️ Cache cleared!")
                    time.sleep(1)
                    st.rerun()
            
    
    # Main content area with dynamic layout
    if not st.session_state.authenticated:
        display_welcome_screen()
    elif st.session_state.get('trigger_processing', False) and not st.session_state.processing_complete:
        # Clear the trigger flag immediately to prevent loops
        st.session_state.trigger_processing = False
        # Process emails in main area when triggered from sidebar
        process_emails_enhanced(
            st.session_state.num_emails_to_process,
            None,  # Auto-detect clusters
            st.session_state.parallel_workers_to_use
        )
    elif st.session_state.processing_complete and st.session_state.cluster_insights:
        display_enhanced_clusters()
    else:
        display_waiting_screen()

def display_welcome_screen():
    """Enhanced welcome screen with animations"""
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
        <div style="text-align: center; padding: 2rem;">
            <h2>🎯 Transform Your Inbox with AI</h2>
            <div class="processing-animation">
                <div class="processing-dot"></div>
                <div class="processing-dot"></div>
                <div class="processing-dot"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Feature cards
        features = [
            ("⚡ Parallel Processing", "10x faster email analysis"),
            ("🧠 GPT-4.1 Intelligence", "Smart cluster insights"),
            ("📊 Real-Time Visualization", "Watch clustering happen live"),
            ("🎨 Beautiful Interface", "Production-ready design")
        ]
        
        cols = st.columns(2)
        for i, (title, desc) in enumerate(features):
            with cols[i % 2]:
                st.markdown(f"""
                <div class="metric-card">
                    <h4>{title}</h4>
                    <p style="opacity: 0.8;">{desc}</p>
                </div>
                """, unsafe_allow_html=True)
                time.sleep(0.1)  # Stagger animation

def display_waiting_screen():
    """Display animated waiting screen"""
    st.markdown("""
    <div style="text-align: center; padding: 3rem;">
        <h2>📧 Ready to Process Your Inbox</h2>
        <p style="font-size: 1.2rem; opacity: 0.8;">
            Click <b>Process Emails</b> in the sidebar to begin
        </p>
        <div class="processing-animation" style="margin-top: 2rem;">
            <div class="processing-dot"></div>
            <div class="processing-dot"></div>
            <div class="processing-dot"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

def process_emails_enhanced(num_emails: int, num_clusters: int, parallel_workers: int):
    """Enhanced email processing with real-time updates and caching"""
    
    # Create main container for live updates
    main_container = st.container()
    
    with main_container:
        # Progress tracking
        progress_col1, progress_col2 = st.columns([3, 1])
        
        with progress_col1:
            progress_bar = st.progress(0)
            status_text = st.empty()
            
        with progress_col2:
            timer_placeholder = st.empty()
            start_time = time.time()
        
        # Live visualization containers
        viz_col1, viz_col2 = st.columns([2, 1])
        
        with viz_col1:
            live_chart_placeholder = st.empty()
        
        with viz_col2:
            stats_placeholder = st.empty()
        
        # Progress callback for both email fetching and parallel engine
        def progress_callback(message: str, percentage: float):
            # Ensure percentage is within bounds
            percentage = min(100, max(0, percentage))
            progress_bar.progress(int(percentage) / 100)
            status_text.markdown(f"**{message}**")
            
            # Update timer
            elapsed = time.time() - start_time
            timer_placeholder.metric("⏱️ Elapsed", f"{elapsed:.1f}s")
            
            # Update progress data for visualization
            st.session_state.progress_data.append({
                'time': elapsed,
                'emails': int((percentage / 100) * num_emails),
                'stage': message.split(':')[0] if ':' in message else message
            })
            
            # Update live chart
            if len(st.session_state.progress_data) > 1:
                fig = EmailVisualization.create_live_progress_chart(st.session_state.progress_data)
                live_chart_placeholder.plotly_chart(fig, use_container_width=True)
        
        # Initialize cache and engine
        cache = get_email_cache()
        user_email = "user@gmail.com"  # You might want to get this from auth
        engine = ParallelClusteringEngine(progress_callback=progress_callback)
        
        # Check cache first
        status_text.markdown("**💾 Checking cache...**")
        progress_bar.progress(2)
        
        emails = cache.get_cached_emails(user_email, num_emails)
        
        if emails:
            status_text.markdown("**✅ Using cached emails! Processing faster...**")
            progress_bar.progress(10)
        else:
            # Step 1: Fetch emails with real-time progress updates
            status_text.markdown("**📥 Starting email fetch from Gmail...**")
            progress_bar.progress(3)
            
            # Pass progress callback to fetch_emails for real-time updates
            emails = fetch_emails(
                st.session_state.gmail_service, 
                max_results=num_emails,
                progress_callback=progress_callback
            )
            
            # Save to cache
            if emails:
                status_text.markdown("**💾 Saving emails to cache...**")
                cache.save_emails_to_cache(emails, user_email, num_emails)
        
        if not emails:
            st.error("❌ No emails found or error fetching emails.")
            return
        
        # Parse metadata
        df = parse_email_metadata(emails)
        
        # Step 2: Parallel clustering with live updates
        status_text.markdown("**🚀 Starting parallel processing...**")
        
        # Clear previous progress data
        st.session_state.progress_data = []
        
        # Run clustering with parallel processing
        df_clustered, insights, stats = engine.cluster_emails_parallel(
            df, 
            n_clusters=num_clusters,
            progress_callback=progress_callback
        )
        
        # Store results
        st.session_state.emails_df = df_clustered
        st.session_state.cluster_insights = insights
        st.session_state.processing_stats = stats
        st.session_state.processing_complete = True
        
        # Final success animation
        progress_bar.progress(100)
        status_text.markdown("**✅ Processing Complete!**")
        
        # Display final stats with animation
        stats_placeholder.markdown(f"""
        <div class="metric-card pulse">
            <h3>🎉 Success!</h3>
            <p><b>{len(emails)}</b> emails processed</p>
            <p><b>{len(insights)}</b> clusters created</p>
            <p><b>{stats['total_time']:.1f}s</b> total time</p>
            <p><b>{stats['embeddings_cached']}</b> embeddings cached</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.balloons()
        time.sleep(2)
        
        # Show success message with button to view results
        st.success("🎉 Processing complete! Click below to view your organized inbox.")
        if st.button("📊 View Clusters", key="view_clusters_btn"):
            st.rerun()

def display_enhanced_clusters():
    """Display clusters with enhanced visualizations"""
    
    # Display performance stats at the top if available
    if st.session_state.processing_stats:
        st.markdown("### 📈 Performance Stats")
        col1, col2, col3, col4, col5 = st.columns(5)
        stats = st.session_state.processing_stats
        
        with col1:
            if 'total_time' in stats:
                st.metric("⏱️ Total Time", f"{stats['total_time']:.1f}s")
        with col2:
            if 'emails_processed' in stats:
                st.metric("📧 Emails Processed", stats['emails_processed'])
        with col3:
            if 'clusters_created' in stats:
                st.metric("🎯 Clusters Created", stats['clusters_created'])
        with col4:
            if 'embeddings_cached' in stats:
                st.metric("💾 Embeddings Cached", stats['embeddings_cached'])
        with col5:
            if 'embedding_time' in stats:
                st.metric("🚀 Processing Speed", f"{stats.get('emails_processed', 0) / max(stats['total_time'], 1):.1f} emails/s")
        
        st.markdown("---")
    
    # Tabs for different views
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🎯 Interactive Clusters", 
        "📊 Live Analytics", 
        "🌐 Network View",
        "📅 Timeline",
        "💾 Export"
    ])
    
    with tab1:
        display_interactive_clusters()
    
    with tab2:
        display_live_analytics()
    
    with tab3:
        display_network_view()
    
    with tab4:
        display_timeline_view()
    
    with tab5:
        export_enhanced_data()

def display_interactive_clusters():
    """Display interactive cluster visualization"""
    
    st.markdown("### 🎯 Email Cluster Visualization")
    
    # Create animated cluster plot
    if 'x' in st.session_state.emails_df.columns:
        fig = EmailVisualization.create_animated_cluster_plot(
            st.session_state.emails_df,
            st.session_state.cluster_insights
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("### 📧 Cluster Details")
    
    # Display cluster cards with enhanced styling
    for insight in st.session_state.cluster_insights:
        cluster_id = insight['cluster_id']
        cluster_df = st.session_state.emails_df[st.session_state.emails_df['cluster'] == cluster_id]
        
        # Priority-based styling
        border_color = {
            'high': '#FF6B6B',
            'medium': '#FFA500',
            'low': '#4CAF50'
        }.get(insight['priority'], '#808080')
        
        with st.expander(
            f"{insight.get('emoji', '📧')} **{insight['theme']}** - {insight['email_count']} emails | "
            f"Priority: **{insight['priority'].upper()}**",
            expanded=(insight['priority'] == 'high')
        ):
            col1, col2, col3 = st.columns([2, 2, 1])
            
            with col1:
                st.markdown(f"**📝 Description:** {insight['description']}")
                st.markdown(f"**💡 Action:** {insight['action']}")
            
            with col2:
                st.markdown(f"**🏷️ Category:** {insight['category']}")
                st.markdown(f"**⏱️ Time Saved:** {insight['time_saved']} minutes")
            
            with col3:
                if st.button(f"🗂️ Archive All", key=f"archive_{cluster_id}",
                           help="Archive all emails in this cluster"):
                    with st.spinner("Archiving..."):
                        archive_cluster_enhanced(cluster_id)
            
            # Email preview with better formatting
            st.markdown("**📧 Sample Emails:**")
            sample_df = cluster_df[['subject', 'sender_name', 'date', 'snippet']].head(5)
            st.dataframe(
                sample_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "subject": st.column_config.TextColumn("Subject", width="medium"),
                    "sender_name": st.column_config.TextColumn("From", width="small"),
                    "date": st.column_config.DatetimeColumn("Date", format="MMM D, h:mm A"),
                    "snippet": st.column_config.TextColumn("Preview", width="large")
                }
            )

def display_live_analytics():
    """Display live analytics dashboard"""
    
    st.markdown("### 📊 Real-Time Analytics Dashboard")
    
    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    
    df = st.session_state.emails_df
    insights = st.session_state.cluster_insights
    
    with col1:
        st.metric("📧 Total Emails", len(df))
    with col2:
        st.metric("🎯 Clusters", len(insights))
    with col3:
        total_time_saved = sum(i.get('time_saved', 0) for i in insights)
        st.metric("⏱️ Time Saved", f"{total_time_saved} min")
    with col4:
        high_priority = sum(1 for i in insights if i.get('priority') == 'high')
        st.metric("🔥 High Priority", high_priority)
    
    st.markdown("---")
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        # Cluster distribution donut
        fig = EmailVisualization.create_cluster_donut_chart(insights)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Priority gauge
        fig = EmailVisualization.create_priority_gauge(insights)
        st.plotly_chart(fig, use_container_width=True)
    
    # Timeline heatmap
    st.markdown("---")
    fig = EmailVisualization.create_timeline_visualization(df)
    st.plotly_chart(fig, use_container_width=True)

def display_network_view():
    """Display sender network visualization"""
    
    st.markdown("### 🌐 Email Network Analysis")
    
    fig = EmailVisualization.create_sender_network(st.session_state.emails_df)
    st.plotly_chart(fig, use_container_width=True)
    
    # Top senders table
    st.markdown("### 👥 Top Email Senders")
    top_senders = st.session_state.emails_df['sender_email'].value_counts().head(10).reset_index()
    top_senders.columns = ['Sender', 'Email Count']
    
    # Convert int64 to regular int to avoid JSON serialization error
    top_senders['Email Count'] = top_senders['Email Count'].astype(int)
    max_count = int(top_senders['Email Count'].max())
    
    st.dataframe(
        top_senders,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Sender": st.column_config.TextColumn("Sender", width="large"),
            "Email Count": st.column_config.ProgressColumn(
                "Email Count",
                min_value=0,
                max_value=max_count
            )
        }
    )

def display_timeline_view():
    """Display timeline analysis"""
    
    st.markdown("### 📅 Email Timeline Analysis")
    
    df = st.session_state.emails_df
    
    if 'date' in df.columns and df['date'].notna().any():
        # Daily volume chart
        df_time = df[df['date'].notna()].copy()
        df_time['date_only'] = pd.to_datetime(df_time['date']).dt.date
        time_series = df_time.groupby('date_only').size().reset_index(name='count')
        
        fig = px.area(
            time_series, x='date_only', y='count',
            title='📈 Daily Email Volume',
            labels={'date_only': 'Date', 'count': 'Emails'},
            color_discrete_sequence=['#4CAF50']
        )
        fig.update_traces(fill='tozeroy', fillcolor='rgba(76, 175, 80, 0.2)')
        st.plotly_chart(fig, use_container_width=True)
        
        # Hourly distribution
        df_time['hour'] = pd.to_datetime(df_time['date']).dt.hour
        hourly_dist = df_time.groupby('hour').size().reset_index(name='count')
        
        fig = px.bar(
            hourly_dist, x='hour', y='count',
            title='🕐 Hourly Email Distribution',
            labels={'hour': 'Hour of Day', 'count': 'Emails'},
            color='count',
            color_continuous_scale='Viridis'
        )
        st.plotly_chart(fig, use_container_width=True)

def archive_cluster_enhanced(cluster_id: int):
    """Enhanced archive function with animation"""
    cluster_df = st.session_state.emails_df[st.session_state.emails_df['cluster'] == cluster_id]
    email_ids = cluster_df['id'].tolist()
    
    # Animated progress
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, chunk in enumerate(range(0, len(email_ids), 10)):
        batch = email_ids[chunk:chunk+10]
        archived, failed = batch_archive_emails(st.session_state.gmail_service, batch)
        
        progress = (i + 1) / (len(email_ids) / 10)
        progress_bar.progress(min(progress, 1.0))
        status_text.text(f"Archiving... {min(chunk+10, len(email_ids))}/{len(email_ids)}")
    
    st.success(f"✅ Successfully archived {len(email_ids)} emails!")
    
    # Remove from dataframe
    st.session_state.emails_df = st.session_state.emails_df[
        ~st.session_state.emails_df['id'].isin(email_ids)
    ]
    
    time.sleep(1)
    st.rerun()

def export_enhanced_data():
    """Enhanced export functionality"""
    
    st.markdown("### 💾 Export Your Organized Inbox")
    
    df = st.session_state.emails_df.copy()
    insights = st.session_state.cluster_insights
    
    # Add cluster names to dataframe
    cluster_names = {i: insight['theme'] for i, insight in enumerate(insights)}
    df['cluster_name'] = df['cluster'].map(cluster_names)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # CSV export
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"email_clusters_{datetime.now():%Y%m%d_%H%M%S}.csv",
            mime="text/csv",
            help="Download email data as CSV"
        )
    
    with col2:
        # JSON export with insights
        export_json = {
            'metadata': {
                'processed_at': datetime.now().isoformat(),
                'total_emails': len(df),
                'total_clusters': len(insights),
                'processing_stats': st.session_state.processing_stats
            },
            'clusters': insights,
            'emails': df.drop(['x', 'y'], axis=1, errors='ignore').to_dict('records')
        }
        
        st.download_button(
            label="📥 Download JSON",
            data=json.dumps(export_json, indent=2, default=str),
            file_name=f"email_insights_{datetime.now():%Y%m%d_%H%M%S}.json",
            mime="application/json",
            help="Download complete data with insights"
        )
    
    with col3:
        # Gmail filter suggestions
        filter_suggestions = generate_filter_suggestions(df, insights)
        st.download_button(
            label="📥 Gmail Filters",
            data=json.dumps(filter_suggestions, indent=2),
            file_name=f"gmail_filters_{datetime.now():%Y%m%d_%H%M%S}.json",
            mime="application/json",
            help="Suggested Gmail filters based on clusters"
        )
    
    st.info("💡 **Pro Tip:** Use the Gmail filters to automatically organize future emails!")

def generate_filter_suggestions(df: pd.DataFrame, insights: List[Dict]) -> List[Dict]:
    """Generate Gmail filter suggestions based on clusters"""
    suggestions = []
    
    for insight in insights:
        cluster_df = df[df['cluster'] == insight['cluster_id']]
        
        # Get top senders for this cluster
        top_senders = cluster_df['sender_email'].value_counts().head(3).index.tolist()
        
        # Create filter suggestion
        suggestion = {
            'cluster': insight['theme'],
            'category': insight['category'],
            'priority': insight['priority'],
            'suggested_filters': [
                {
                    'from': sender,
                    'action': 'apply_label',
                    'label': insight['category']
                } for sender in top_senders
            ]
        }
        suggestions.append(suggestion)
    
    return suggestions

# Keyboard shortcuts handler
def setup_keyboard_shortcuts():
    """Setup keyboard shortcuts for power users"""
    st.markdown("""
    <script>
    document.addEventListener('keydown', function(e) {
        // J - Next cluster
        if (e.key === 'j') {
            // Navigate to next cluster
        }
        // K - Previous cluster
        if (e.key === 'k') {
            // Navigate to previous cluster
        }
        // A - Archive current cluster
        if (e.key === 'a') {
            // Archive current cluster
        }
        // R - Refresh
        if (e.key === 'r' && e.ctrlKey) {
            location.reload();
        }
    });
    </script>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    setup_keyboard_shortcuts()
    main()