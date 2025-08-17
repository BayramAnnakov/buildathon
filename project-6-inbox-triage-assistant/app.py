import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
import os
from dotenv import load_dotenv

# Import our modules
from gmail_auth import get_gmail_service
from email_processor import fetch_emails, parse_email_metadata, batch_archive_emails
from clustering_engine import cluster_emails, get_cluster_statistics

# Load environment variables
load_dotenv()

# Page config
st.set_page_config(
    page_title="Inbox Triage Assistant",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
<style>
    .stButton > button {
        width: 100%;
        background-color: #4CAF50;
        color: white;
        font-weight: bold;
    }
    .archive-button > button {
        background-color: #ff6b6b;
    }
    .cluster-card {
        padding: 20px;
        border-radius: 10px;
        background-color: #f0f2f6;
        margin-bottom: 20px;
    }
    .metric-card {
        background-color: white;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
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

def main():
    # Header
    st.title("🎯 Inbox Triage Assistant")
    st.markdown("**Intelligently cluster and manage your emails with AI**")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Controls")
        
        if not st.session_state.authenticated:
            st.info("👋 Welcome! Click below to connect your Gmail account.")
            if st.button("🔐 Connect Gmail", key="auth_btn"):
                with st.spinner("Authenticating..."):
                    service = get_gmail_service()
                    if service:
                        st.session_state.gmail_service = service
                        st.session_state.authenticated = True
                        st.success("✅ Successfully connected to Gmail!")
                        st.rerun()
                    else:
                        st.error("❌ Authentication failed. Please check credentials.json")
        else:
            st.success("✅ Gmail Connected")
            
            # Fetch emails button
            if st.button("📥 Fetch & Analyze Emails", key="fetch_btn"):
                fetch_and_process_emails()
            
            # Settings
            st.markdown("---")
            st.subheader("📊 Settings")
            num_emails = st.slider("Number of emails to fetch", 50, 200, 200, 50)
            num_clusters = st.slider("Number of clusters", 3, 8, 5, 1)
            
            if st.session_state.emails_df is not None:
                st.markdown("---")
                st.subheader("📈 Stats")
                st.metric("Total Emails", len(st.session_state.emails_df))
                if st.session_state.cluster_insights:
                    st.metric("Clusters Created", len(st.session_state.cluster_insights))
    
    # Main content area
    if not st.session_state.authenticated:
        # Welcome screen
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("""
            ### 🚀 Welcome to Inbox Triage Assistant
            
            This AI-powered tool helps you:
            - 📊 **Cluster** similar emails together
            - 🤖 **Analyze** email patterns with GPT-4.1
            - 🗂️ **Archive** emails in bulk with one click
            - ⏱️ **Save time** managing your inbox
            
            **Get started by connecting your Gmail account using the sidebar →**
            """)
    
    elif st.session_state.processing_complete and st.session_state.cluster_insights:
        display_clusters()
    
    elif st.session_state.authenticated and not st.session_state.processing_complete:
        st.info("📧 Click 'Fetch & Analyze Emails' in the sidebar to start processing your inbox.")

def fetch_and_process_emails():
    """Fetch emails and process them with clustering"""
    progress_container = st.container()
    
    with progress_container:
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Step 1: Fetch emails
        status_text.text("📥 Fetching emails from Gmail...")
        progress_bar.progress(10)
        
        emails = fetch_emails(st.session_state.gmail_service, max_results=200)
        
        if not emails:
            st.error("❌ No emails found or error fetching emails.")
            return
        
        progress_bar.progress(30)
        status_text.text(f"✅ Fetched {len(emails)} emails. Parsing metadata...")
        
        # Step 2: Parse emails
        df = parse_email_metadata(emails)
        st.session_state.emails_df = df
        
        progress_bar.progress(40)
        status_text.text("🧠 Generating AI embeddings...")
        
        # Step 3: Cluster emails
        df_clustered, insights = cluster_emails(df)
        
        progress_bar.progress(80)
        status_text.text("🎨 Finalizing clusters and generating insights...")
        
        st.session_state.emails_df = df_clustered
        st.session_state.cluster_insights = insights
        st.session_state.processing_complete = True
        
        progress_bar.progress(100)
        status_text.text("✅ Processing complete!")
        time.sleep(1)
        
        # Show summary
        st.success(f"""
        🎉 **Successfully processed {len(emails)} emails!**
        - Created {len(insights)} intelligent clusters
        - Ready for one-click management
        """)
        
        st.rerun()

def display_clusters():
    """Display clustered emails with insights and actions"""
    st.header("📊 Email Clusters")
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    
    total_emails = len(st.session_state.emails_df)
    total_clusters = len(st.session_state.cluster_insights)
    total_time_saved = sum(c.get('time_saved', 0) for c in st.session_state.cluster_insights)
    high_priority = sum(1 for c in st.session_state.cluster_insights if c.get('priority') == 'high')
    
    with col1:
        st.metric("📧 Total Emails", total_emails)
    with col2:
        st.metric("🎯 Clusters", total_clusters)
    with col3:
        st.metric("⏱️ Time Saved", f"{total_time_saved} min")
    with col4:
        st.metric("🔥 High Priority", high_priority)
    
    st.markdown("---")
    
    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["🎯 Clusters", "📊 Analytics", "📋 Export"])
    
    with tab1:
        display_cluster_cards()
    
    with tab2:
        display_analytics()
    
    with tab3:
        export_data()

def display_cluster_cards():
    """Display individual cluster cards with actions"""
    for insight in st.session_state.cluster_insights:
        cluster_id = insight['cluster_id']
        cluster_df = st.session_state.emails_df[st.session_state.emails_df['cluster'] == cluster_id]
        
        # Create an expander for each cluster
        with st.expander(
            f"**{insight['theme']}** - {insight['email_count']} emails | Priority: {insight['priority'].upper()}",
            expanded=(insight['priority'] == 'high')
        ):
            # Cluster description and action
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown(f"**📝 Description:** {insight['description']}")
                st.markdown(f"**💡 Recommended Action:** {insight['action']}")
                st.markdown(f"**🏷️ Category:** {insight['category']}")
                st.markdown(f"**⏱️ Time Saved:** {insight['time_saved']} minutes")
            
            with col2:
                if st.button(f"🗂️ Archive All", key=f"archive_{cluster_id}"):
                    archive_cluster(cluster_id)
            
            # Show sample emails
            st.markdown("**📧 Sample Emails:**")
            sample_df = cluster_df[['subject', 'sender_name', 'date', 'snippet']].head(5)
            st.dataframe(sample_df, use_container_width=True, hide_index=True)
            
            # Cluster statistics
            stats = get_cluster_statistics(st.session_state.emails_df, cluster_id)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown("**Top Senders:**")
                for sender, count in list(stats['top_senders'].items())[:3]:
                    st.text(f"• {sender[:30]}... ({count})")
            
            with col2:
                if stats['date_range']['oldest']:
                    st.markdown("**Date Range:**")
                    st.text(f"From: {stats['date_range']['oldest']:%Y-%m-%d}")
                    st.text(f"To: {stats['date_range']['newest']:%Y-%m-%d}")
            
            with col3:
                st.markdown("**Common Words:**")
                for word, count in stats['common_words'][:3]:
                    st.text(f"• {word} ({count})")

def archive_cluster(cluster_id):
    """Archive all emails in a cluster"""
    cluster_df = st.session_state.emails_df[st.session_state.emails_df['cluster'] == cluster_id]
    email_ids = cluster_df['id'].tolist()
    
    with st.spinner(f"Archiving {len(email_ids)} emails..."):
        archived, failed = batch_archive_emails(st.session_state.gmail_service, email_ids)
        
        if archived > 0:
            st.success(f"✅ Successfully archived {archived} emails!")
            # Remove archived emails from dataframe
            st.session_state.emails_df = st.session_state.emails_df[
                ~st.session_state.emails_df['id'].isin(email_ids)
            ]
        
        if failed:
            st.warning(f"⚠️ Failed to archive {len(failed)} emails")

def display_analytics():
    """Display analytics dashboard"""
    df = st.session_state.emails_df
    
    # Email volume over time
    if 'date' in df.columns and df['date'].notna().any():
        st.subheader("📈 Email Volume Over Time")
        df_time = df[df['date'].notna()].copy()
        df_time['date_only'] = pd.to_datetime(df_time['date']).dt.date
        time_series = df_time.groupby('date_only').size().reset_index(name='count')
        
        fig = px.line(time_series, x='date_only', y='count', 
                     title='Daily Email Volume',
                     labels={'date_only': 'Date', 'count': 'Number of Emails'})
        st.plotly_chart(fig, use_container_width=True)
    
    # Cluster distribution
    st.subheader("🎯 Cluster Distribution")
    cluster_dist = df['cluster'].value_counts().reset_index()
    cluster_dist.columns = ['Cluster', 'Count']
    cluster_dist['Cluster Name'] = cluster_dist['Cluster'].apply(
        lambda x: st.session_state.cluster_insights[x]['theme'] if x < len(st.session_state.cluster_insights) else f"Cluster {x}"
    )
    
    fig = px.pie(cluster_dist, values='Count', names='Cluster Name',
                title='Email Distribution by Cluster')
    st.plotly_chart(fig, use_container_width=True)
    
    # Top senders
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("👥 Top Senders")
        top_senders = df['sender_email'].value_counts().head(10).reset_index()
        top_senders.columns = ['Sender', 'Count']
        st.dataframe(top_senders, use_container_width=True, hide_index=True)
    
    with col2:
        st.subheader("📊 Category Breakdown")
        categories = pd.DataFrame(st.session_state.cluster_insights)
        if 'category' in categories.columns:
            cat_dist = categories.groupby('category')['email_count'].sum().reset_index()
            fig = px.bar(cat_dist, x='category', y='email_count',
                        title='Emails by Category',
                        labels={'email_count': 'Number of Emails', 'category': 'Category'})
            st.plotly_chart(fig, use_container_width=True)

def export_data():
    """Export clustered data"""
    st.subheader("📋 Export Your Data")
    
    # Prepare export data
    export_df = st.session_state.emails_df.copy()
    
    # Add cluster names
    cluster_names = {i: insight['theme'] for i, insight in enumerate(st.session_state.cluster_insights)}
    export_df['cluster_name'] = export_df['cluster'].map(cluster_names)
    
    # CSV export
    csv = export_df.to_csv(index=False)
    st.download_button(
        label="📥 Download as CSV",
        data=csv,
        file_name=f"email_clusters_{datetime.now():%Y%m%d_%H%M%S}.csv",
        mime="text/csv"
    )
    
    # JSON export with insights
    export_json = {
        'metadata': {
            'processed_at': datetime.now().isoformat(),
            'total_emails': len(export_df),
            'total_clusters': len(st.session_state.cluster_insights)
        },
        'clusters': st.session_state.cluster_insights,
        'emails': export_df.to_dict('records')
    }
    
    st.download_button(
        label="📥 Download as JSON (with insights)",
        data=json.dumps(export_json, indent=2, default=str),
        file_name=f"email_insights_{datetime.now():%Y%m%d_%H%M%S}.json",
        mime="application/json"
    )
    
    st.info("💡 **Tip:** Use the exported data to create Gmail filters or train your own email classification model!")

if __name__ == "__main__":
    main()