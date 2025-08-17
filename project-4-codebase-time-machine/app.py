import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import requests
import json
from datetime import datetime
import os
import sys
import time
import asyncio
import websocket
import threading
from typing import Dict, List, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
sys.path.append(os.path.join(os.path.dirname(__file__), 'components'))

from git_analyzer import GitAnalyzer
from semantic_engine import SemanticEngine
from embeddings import VectorStore
from database import get_db_session, DatabaseManager, init_db
from models import Repository, Commit, Insight, Query

# Import new components
try:
    from components.export_manager import ExportManager
    from components.visualizations_3d import Visualizations3D
except ImportError:
    ExportManager = None
    Visualizations3D = None

# Page configuration
st.set_page_config(
    page_title="Codebase Time Machine",
    page_icon="⏰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'first_visit' not in st.session_state:
    st.session_state.first_visit = True
    st.session_state.page = 'dashboard'
    st.session_state.show_welcome = True
    
if 'selected_repo' not in st.session_state:
    st.session_state.selected_repo = None

# Initialize services
@st.cache_resource
def init_services():
    """Initialize services"""
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        init_db()
        return SemanticEngine(api_key), VectorStore(api_key)
    return None, None

# Enhanced CSS with better UX
st.markdown("""
<style>
    /* Main app background */
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(135deg, #0f0f1e 0%, #1a1a2e 100%);
    }
    
    /* Sidebar background */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a0a14 0%, #141428 100%);
    }
    
    /* Welcome card */
    .welcome-card {
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.15), rgba(0, 102, 255, 0.15));
        border-radius: 15px;
        padding: 2rem;
        border: 2px solid rgba(0, 212, 255, 0.3);
        margin: 2rem 0;
        text-align: center;
    }
    
    .welcome-card h2 {
        color: #00d4ff;
        margin-bottom: 1rem;
    }
    
    .welcome-card p {
        color: #e0e0e0;
        font-size: 1.1rem;
        margin-bottom: 1.5rem;
    }
    
    /* Step cards */
    .step-card {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border-radius: 10px;
        padding: 1.5rem;
        border: 1px solid rgba(255, 255, 255, 0.1);
        margin: 1rem 0;
        transition: all 0.3s ease;
    }
    
    .step-card:hover {
        background: rgba(255, 255, 255, 0.08);
        transform: translateY(-2px);
        box-shadow: 0 5px 20px rgba(0, 212, 255, 0.2);
    }
    
    .step-number {
        display: inline-block;
        width: 30px;
        height: 30px;
        background: linear-gradient(90deg, #00d4ff, #0066ff);
        border-radius: 50%;
        color: white;
        text-align: center;
        line-height: 30px;
        font-weight: bold;
        margin-right: 1rem;
    }
    
    /* Empty state card */
    .empty-state {
        text-align: center;
        padding: 4rem 2rem;
        background: rgba(255, 255, 255, 0.03);
        border-radius: 15px;
        border: 1px dashed rgba(255, 255, 255, 0.2);
    }
    
    .empty-state-icon {
        font-size: 4rem;
        margin-bottom: 1rem;
    }
    
    .empty-state h3 {
        color: #ffffff;
        margin-bottom: 0.5rem;
    }
    
    .empty-state p {
        color: #a0a0a0;
        margin-bottom: 2rem;
    }
    
    /* Help tooltip */
    .help-tooltip {
        background: rgba(0, 212, 255, 0.1);
        border-left: 3px solid #00d4ff;
        padding: 0.75rem 1rem;
        margin: 1rem 0;
        border-radius: 5px;
    }
    
    .help-tooltip small {
        color: #00d4ff;
    }
    
    /* Success message */
    .success-message {
        background: linear-gradient(135deg, rgba(0, 255, 0, 0.1), rgba(0, 200, 0, 0.1));
        border: 1px solid rgba(0, 255, 0, 0.3);
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
        animation: slideIn 0.5s ease;
    }
    
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(-20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    /* Progress indicator */
    .progress-step {
        display: flex;
        align-items: center;
        margin: 1rem 0;
    }
    
    .progress-step.completed .step-circle {
        background: #00ff00;
    }
    
    .progress-step.active .step-circle {
        background: #00d4ff;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(0, 212, 255, 0.4); }
        70% { box-shadow: 0 0 0 10px rgba(0, 212, 255, 0); }
        100% { box-shadow: 0 0 0 0 rgba(0, 212, 255, 0); }
    }
    
    .step-circle {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.2);
        display: flex;
        align-items: center;
        justify-content: center;
        margin-right: 1rem;
        font-weight: bold;
        color: white;
    }
    
    /* All previous CSS styles from original app.py */
    .main-header {
        background: linear-gradient(90deg, #00d4ff, #0066ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    /* Keep all other existing styles... */
    
    /* Text colors for dark theme */
    .stMarkdown, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {
        color: #e0e0e0 !important;
    }
    
    /* All text elements */
    .element-container, .element-container * {
        color: #e0e0e0 !important;
    }
    
    /* Specific heading styles */
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
    }
    
    p, span, div {
        color: #e0e0e0 !important;
    }
    
    /* Input fields */
    .stTextInput > div > div > input {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }
    
    .stTextInput input::placeholder {
        color: rgba(255, 255, 255, 0.4) !important;
    }
    
    .stTextArea > div > div > textarea {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }
    
    .stTextArea textarea::placeholder {
        color: rgba(255, 255, 255, 0.4) !important;
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #00d4ff, #0066ff);
        color: white !important;
        border: none;
    }
    
    .stButton > button:hover {
        background: linear-gradient(90deg, #0066ff, #00d4ff);
    }
    
    /* Metrics */
    [data-testid="metric-container"] {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border-radius: 10px;
        padding: 1rem;
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    [data-testid="metric-container"] label {
        color: #a0a0a0 !important;
    }
    
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        color: #ffffff !important;
    }
    
    /* Select boxes */
    .stSelectbox > div > div {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
    }
    
    .stSelectbox [data-baseweb="select"] {
        background-color: rgba(20, 20, 30, 0.8) !important;
    }
    
    .stSelectbox label {
        color: #e0e0e0 !important;
    }
    
    /* Radio buttons */
    .stRadio > div {
        color: #e0e0e0 !important;
    }
    
    .stRadio label {
        color: #e0e0e0 !important;
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        background-color: rgba(255, 255, 255, 0.05);
        color: #00d4ff !important;
    }
    
    /* DataFrames */
    .dataframe {
        background-color: rgba(255, 255, 255, 0.05);
        color: #e0e0e0 !important;
    }
    
    .dataframe th {
        background-color: rgba(0, 212, 255, 0.1) !important;
        color: #ffffff !important;
    }
    
    .dataframe td {
        color: #e0e0e0 !important;
    }
    
    /* Progress bars */
    .stProgress > div > div > div {
        background-color: #00d4ff;
    }
    
    /* Success/Warning/Error messages */
    .stAlert {
        background-color: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.2);
        color: #e0e0e0 !important;
    }
    
    /* Plotly charts text */
    .js-plotly-plot .plotly text {
        fill: #e0e0e0 !important;
    }
    
    /* Number inputs */
    .stNumberInput label {
        color: #e0e0e0 !important;
    }
    
    .stNumberInput > div > div > input {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }
    
    /* Checkbox */
    .stCheckbox label {
        color: #e0e0e0 !important;
    }
    
    /* Caption text */
    .caption, .stCaption {
        color: #a0a0a0 !important;
    }
    
    /* Info, warning, error, success text */
    .stAlert > div {
        color: #e0e0e0 !important;
    }
    
    /* ========== COMPREHENSIVE BASEWEB COMPONENT FIXES ========== */
    
    /* BaseWeb Select Dropdown Popover */
    [data-baseweb="popover"] {
        background-color: rgba(20, 20, 30, 0.95) !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }
    
    /* Select dropdown list container */
    [role="listbox"] {
        background-color: rgba(20, 20, 30, 0.95) !important;
    }
    
    /* Select dropdown options */
    [role="option"] {
        background-color: rgba(20, 20, 30, 0.95) !important;
        color: #e0e0e0 !important;
    }
    
    [role="option"]:hover {
        background-color: rgba(0, 212, 255, 0.2) !important;
        color: #ffffff !important;
    }
    
    [role="option"][aria-selected="true"] {
        background-color: rgba(0, 212, 255, 0.3) !important;
        color: #ffffff !important;
    }
    
    /* BaseWeb Select Control */
    [data-baseweb="select"] > div {
        background-color: rgba(20, 20, 30, 0.8) !important;
        border-color: rgba(255, 255, 255, 0.2) !important;
        color: #ffffff !important;
    }
    
    [data-baseweb="select"] [data-baseweb="tag"] {
        background-color: rgba(0, 212, 255, 0.2) !important;
        color: #ffffff !important;
    }
    
    /* BaseWeb Input fields */
    [data-baseweb="input"] {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
        border-color: rgba(255, 255, 255, 0.2) !important;
    }
    
    [data-baseweb="input"] input {
        background-color: transparent !important;
        color: #ffffff !important;
    }
    
    /* BaseWeb Textarea */
    [data-baseweb="textarea"] {
        background-color: rgba(20, 20, 30, 0.8) !important;
        border-color: rgba(255, 255, 255, 0.2) !important;
    }
    
    [data-baseweb="textarea"] textarea {
        background-color: transparent !important;
        color: #ffffff !important;
    }
    
    /* More specific textarea targeting */
    textarea {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }
    
    textarea::placeholder {
        color: rgba(255, 255, 255, 0.4) !important;
    }
    
    /* BaseWeb focus states */
    [data-baseweb="input"]:focus-within,
    [data-baseweb="textarea"]:focus-within,
    [data-baseweb="select"]:focus-within {
        border-color: #00d4ff !important;
        box-shadow: 0 0 0 3px rgba(0, 212, 255, 0.1) !important;
    }
    
    /* Dropdown menu items text */
    [data-baseweb="menu"] [role="option"] {
        color: #e0e0e0 !important;
    }
    
    /* BaseWeb List items */
    [data-baseweb="list-item"] {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #e0e0e0 !important;
    }
    
    /* Ensure all text in selects is visible */
    .stSelectbox [data-baseweb="select"] span {
        color: #ffffff !important;
    }
    
    /* Dropdown arrow icon */
    .stSelectbox svg {
        fill: #e0e0e0 !important;
    }
    
    /* Multi-select tags */
    .stMultiSelect [data-baseweb="tag"] {
        background-color: rgba(0, 212, 255, 0.2) !important;
        color: #ffffff !important;
    }
    
    /* Date input */
    .stDateInput [data-baseweb="input"] {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
    }
    
    /* Time input */
    .stTimeInput [data-baseweb="input"] {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
    }
    
    /* Color picker */
    .stColorPicker > div > div {
        background-color: rgba(20, 20, 30, 0.8) !important;
    }
    
    /* File uploader */
    .stFileUploader > div > div {
        background-color: rgba(20, 20, 30, 0.8) !important;
        border-color: rgba(255, 255, 255, 0.2) !important;
        color: #e0e0e0 !important;
    }
    
    /* Slider */
    .stSlider > div > div {
        background-color: rgba(255, 255, 255, 0.1) !important;
    }
    
    .stSlider [data-baseweb="slider"] [role="slider"] {
        background-color: #00d4ff !important;
    }
    
    /* Additional textarea fixes with higher specificity */
    div[data-baseweb="textarea"] > div > textarea,
    .stTextArea textarea,
    div.stTextArea > div > div > textarea {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
    }
    
    /* Ensure dropdown menu container has dark background */
    div[data-baseweb="popover"] > div {
        background-color: rgba(20, 20, 30, 0.95) !important;
    }
    
    /* Fix for select dropdown text visibility */
    ul[role="listbox"] li {
        color: #e0e0e0 !important;
    }
    
    ul[role="listbox"] li:hover {
        background-color: rgba(0, 212, 255, 0.2) !important;
    }
    
    /* Additional improvements for the new components */
    .stat-card {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border-radius: 10px;
        padding: 1rem;
        border: 1px solid rgba(255, 255, 255, 0.1);
        color: #ffffff;
    }
    
    .stat-card h3, .stat-card h4 {
        color: #00d4ff;
    }
    
    .stat-card p {
        color: #e0e0e0;
    }
    
    .stat-card small {
        color: #e0e0e0 !important;
    }
    
    .commit-card {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(5px);
        border-left: 3px solid #00d4ff;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 5px;
        color: #e0e0e0;
    }
    
    .insight-card {
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.1), rgba(0, 102, 255, 0.1));
        backdrop-filter: blur(10px);
        border-radius: 10px;
        padding: 1.5rem;
        border: 1px solid rgba(0, 212, 255, 0.3);
        margin: 1rem 0;
        color: #ffffff;
    }
    
    .insight-card h3 {
        color: #00d4ff;
    }
    
    .insight-card p {
        color: #e0e0e0;
    }
    
    /* Fix for inline code and file paths in answers */
    .insight-card code {
        background-color: rgba(0, 212, 255, 0.1) !important;
        color: #00d4ff !important;
        padding: 2px 6px !important;
        border-radius: 3px !important;
        border: 1px solid rgba(0, 212, 255, 0.3) !important;
        font-family: 'Courier New', monospace !important;
    }
    
    /* Fix for code blocks in markdown */
    .stMarkdown code {
        background-color: rgba(0, 212, 255, 0.1) !important;
        color: #00d4ff !important;
        padding: 2px 6px !important;
        border-radius: 3px !important;
        border: 1px solid rgba(0, 212, 255, 0.3) !important;
    }
    
    /* Fix for pre-formatted code blocks */
    .stMarkdown pre {
        background-color: rgba(20, 20, 30, 0.8) !important;
        color: #e0e0e0 !important;
        border: 1px solid rgba(0, 212, 255, 0.3) !important;
        border-radius: 5px !important;
        padding: 10px !important;
    }
    
    .stMarkdown pre code {
        background-color: transparent !important;
        color: #e0e0e0 !important;
        border: none !important;
        padding: 0 !important;
    }
    
    /* Fix for inline elements that might appear as white boxes */
    .element-container code,
    .element-container pre {
        background-color: rgba(0, 212, 255, 0.1) !important;
        color: #00d4ff !important;
    }
</style>
""", unsafe_allow_html=True)

# Helper Functions
def has_repositories():
    """Check if any repositories exist"""
    with get_db_session() as db:
        return db.query(Repository).count() > 0

def get_relative_time(dt):
    """Get relative time string from datetime"""
    now = datetime.now()
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=now.tzinfo)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.tzinfo)
    
    delta = now - dt
    
    if delta.days > 365:
        return f"{delta.days // 365} year{'s' if delta.days // 365 > 1 else ''} ago"
    elif delta.days > 30:
        return f"{delta.days // 30} month{'s' if delta.days // 30 > 1 else ''} ago"
    elif delta.days > 0:
        return f"{delta.days} day{'s' if delta.days > 1 else ''} ago"
    elif delta.seconds > 3600:
        return f"{delta.seconds // 3600} hour{'s' if delta.seconds // 3600 > 1 else ''} ago"
    elif delta.seconds > 60:
        return f"{delta.seconds // 60} minute{'s' if delta.seconds // 60 > 1 else ''} ago"
    else:
        return "just now"

def render_help_tooltip(text):
    """Render a help tooltip"""
    st.markdown(f"""
    <div class="help-tooltip">
        <small>💡 {text}</small>
    </div>
    """, unsafe_allow_html=True)

def render_empty_state(icon="📭", title="No Data Yet", description="", action_label="Get Started", action_callback=None):
    """Render an empty state with CTA"""
    st.markdown(f"""
    <div class="empty-state">
        <div class="empty-state-icon">{icon}</div>
        <h3>{title}</h3>
        <p>{description}</p>
    </div>
    """, unsafe_allow_html=True)
    
    if action_callback:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button(action_label, use_container_width=True, type="primary"):
                action_callback()

def show_success_message(message):
    """Show a success message with animation"""
    placeholder = st.empty()
    placeholder.markdown(f"""
    <div class="success-message">
        <h4>🎉 {message}</h4>
    </div>
    """, unsafe_allow_html=True)
    
    if "first" in message.lower():
        st.balloons()
    
    # Auto-dismiss after 5 seconds
    time.sleep(5)
    placeholder.empty()

def analyze_demo_repo():
    """Analyze a demo repository for testing"""
    demo_repos = {
        "Streamlit": "https://github.com/streamlit/streamlit",
        "React": "https://github.com/facebook/react",
        "Vue.js": "https://github.com/vuejs/vue",
        "FastAPI": "https://github.com/tiangolo/fastapi",
        "Pandas": "https://github.com/pandas-dev/pandas"
    }
    
    # Show demo repo selector
    demo_choice = st.selectbox("Choose a demo repository:", list(demo_repos.keys()))
    if st.button("Analyze Demo Repository", type="primary"):
        demo_url = demo_repos[demo_choice]
        st.session_state.demo_mode = True
        st.session_state.page = 'analyze'
        st.session_state.demo_url = demo_url
        st.rerun()

# Smart Navigation
def render_smart_navigation():
    """Render progressive disclosure navigation"""
    with st.sidebar:
        st.markdown("## 🧭 Navigation")
        
        # Always available
        if st.button("🏠 Dashboard", use_container_width=True, 
                    type="primary" if st.session_state.page == 'dashboard' else "secondary"):
            st.session_state.page = 'dashboard'
            st.rerun()
            
        if st.button("🔍 Analyze Repository", use_container_width=True,
                    type="primary" if st.session_state.page == 'analyze' else "secondary"):
            st.session_state.page = 'analyze'
            st.rerun()
        
        # Only show if repositories exist
        if has_repositories():
            st.markdown("### 📊 Explore Data")
            
            # Repository selector
            with get_db_session() as db:
                repos = db.query(Repository).all()
                if repos:
                    repo_names = [r.name for r in repos]
                    selected_repo = st.selectbox(
                        "📦 Select Repository",
                        options=repo_names,
                        index=0 if st.session_state.selected_repo is None else 
                              repo_names.index(st.session_state.selected_repo.name) 
                              if st.session_state.selected_repo and st.session_state.selected_repo.name in repo_names else 0
                    )
                    
                    if selected_repo:
                        selected_repo_obj = next((r for r in repos if r.name == selected_repo), None)
                        if selected_repo_obj:
                            st.session_state.selected_repo = selected_repo_obj
                            
                            # Show mini stats
                            st.markdown(f"""
                            <div class="stat-card">
                                <small>📝 {selected_repo_obj.total_commits} commits</small><br>
                                <small>👥 {selected_repo_obj.total_contributors} contributors</small>
                            </div>
                            """, unsafe_allow_html=True)
            
            st.markdown("---")
            
            if st.button("💬 Query Interface", use_container_width=True,
                        type="primary" if st.session_state.page == 'query' else "secondary"):
                st.session_state.page = 'query'
                st.rerun()
                
            if st.button("📈 Visualizations", use_container_width=True,
                        type="primary" if st.session_state.page == 'visualize' else "secondary"):
                st.session_state.page = 'visualize'
                st.rerun()
                
            if st.button("💡 Insights", use_container_width=True,
                        type="primary" if st.session_state.page == 'insights' else "secondary"):
                st.session_state.page = 'insights'
                st.rerun()
        else:
            st.markdown("---")
            st.info("👆 Analyze a repository first to unlock exploration features")
            
        st.markdown("---")
        
        # API Key Status
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            st.success("✅ OpenAI API configured")
        else:
            st.warning("⚠️ OpenAI API key not found")
            render_help_tooltip("Add OPENAI_API_KEY to your .env file for AI features")

# Header
st.markdown('<h1 class="main-header">🕐 Codebase Time Machine</h1>', unsafe_allow_html=True)

# Welcome Message for First Visit
if st.session_state.first_visit and st.session_state.show_welcome:
    st.markdown("""
    <div class="welcome-card">
        <h2>👋 Welcome to Codebase Time Machine!</h2>
        <p>Navigate through your codebase history and understand how your project evolved over time.</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Getting Started Steps
    st.markdown("### 🚀 Getting Started in 3 Easy Steps")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="step-card">
            <span class="step-number">1</span>
            <h4>Analyze Repository</h4>
            <p>Add your GitHub repository URL and let our AI analyze its history</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="step-card">
            <span class="step-number">2</span>
            <h4>Explore Insights</h4>
            <p>View trends, patterns, and AI-generated insights about your code evolution</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="step-card">
            <span class="step-number">3</span>
            <h4>Ask Questions</h4>
            <p>Query your codebase history using natural language</p>
        </div>
        """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("🚀 Start Now", use_container_width=True, type="primary"):
                st.session_state.page = 'analyze'
                st.session_state.show_welcome = False
                st.rerun()
        with col_b:
            if st.button("📚 Try Demo", use_container_width=True):
                analyze_demo_repo()
                st.session_state.show_welcome = False
    
    st.session_state.first_visit = False

# Render Navigation
render_smart_navigation()

# Main Content Router
if st.session_state.page == 'dashboard':
    st.markdown("## 🏠 Dashboard")
    
    if has_repositories():
        # Repository Overview
        with get_db_session() as db:
            repos = db.query(Repository).all()
            
            if st.session_state.selected_repo:
                repo = st.session_state.selected_repo
                
                # Metrics
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("📝 Commits", repo.total_commits)
                with col2:
                    st.metric("👥 Contributors", repo.total_contributors)
                with col3:
                    insights_count = db.query(Insight).filter(Insight.repository_id == repo.id).count()
                    st.metric("💡 Insights", insights_count)
                with col4:
                    queries_count = db.query(Query).filter(Query.repository_id == repo.id).count()
                    st.metric("❓ Queries", queries_count)
                
                st.markdown("---")
                
                # Quick Actions
                st.markdown("### ⚡ Quick Actions")
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("💬 Ask a Question", use_container_width=True):
                        st.session_state.page = 'query'
                        st.rerun()
                        
                with col2:
                    if st.button("📈 View Trends", use_container_width=True):
                        st.session_state.page = 'visualize'
                        st.rerun()
                        
                with col3:
                    if st.button("💡 Generate Insights", use_container_width=True):
                        st.session_state.page = 'insights'
                        st.rerun()
                
                # Recent Activity
                st.markdown("### 📜 Recent Activity")
                recent_queries = db.query(Query).filter(
                    Query.repository_id == repo.id
                ).order_by(Query.created_at.desc()).limit(5).all()
                
                if recent_queries:
                    for query in recent_queries:
                        with st.expander(f"❓ {query.question[:80]}..."):
                            st.markdown(query.answer)
                            st.caption(f"Asked on {query.created_at.strftime('%Y-%m-%d %H:%M')}")
                else:
                    st.info("No queries yet. Start asking questions about your codebase!")
                
                # Export Options
                if ExportManager:
                    st.markdown("---")
                    ExportManager.show_export_options(repo, db)
            else:
                st.info("👆 Select a repository from the sidebar to view its dashboard")
    else:
        render_empty_state(
            icon="🚀",
            title="Welcome to Codebase Time Machine",
            description="Analyze your first repository to unlock powerful insights about your code evolution",
            action_label="Analyze Repository",
            action_callback=lambda: st.session_state.update({'page': 'analyze'}) or st.rerun()
        )

elif st.session_state.page == 'analyze':
    st.markdown("## 🔍 Analyze Repository")
    
    # Check for demo mode
    if hasattr(st.session_state, 'demo_mode') and st.session_state.demo_mode:
        st.info("📚 Demo Mode: Analyzing Streamlit repository as an example")
        repo_url = st.session_state.demo_url
        st.session_state.demo_mode = False
    else:
        render_help_tooltip("Enter a public GitHub repository URL (e.g., https://github.com/owner/repo)")
        repo_url = st.text_input("Repository URL", placeholder="https://github.com/owner/repo")
    
    col1, col2 = st.columns(2)
    with col1:
        max_commits = st.number_input("Max Commits to Analyze", min_value=10, max_value=5000, value=100)
    with col2:
        analyze_ai = st.checkbox("Enable AI Analysis", value=True, help="Perform semantic analysis using OpenAI")
    
    if st.button("🚀 Start Analysis", type="primary", use_container_width=True):
        if not repo_url:
            st.error("❌ Please enter a repository URL")
            render_help_tooltip("The URL should be a valid GitHub repository link")
        else:
            semantic_engine, vector_store = init_services()
            
            if analyze_ai and not semantic_engine:
                st.error("❌ Please set your OpenAI API key in the .env file to enable AI analysis")
                render_help_tooltip("Create a .env file with: OPENAI_API_KEY=your_key_here")
            else:
                # Progress tracking
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                analyzer = GitAnalyzer()
                
                try:
                    # Clone repository
                    status_text.text("📥 Cloning repository...")
                    progress_bar.progress(0.10)
                    repo_path = analyzer.clone_repo(repo_url)
                    
                    # Analyze commits
                    status_text.text("🔍 Analyzing commits...")
                    progress_bar.progress(0.30)
                    commits = analyzer.analyze_commits(max_commits=max_commits)
                    
                    # Save to database
                    status_text.text("💾 Saving to database...")
                    progress_bar.progress(0.50)
                    
                    with get_db_session() as db:
                        repo_name = repo_url.split("/")[-1].replace(".git", "")
                        repo = DatabaseManager.create_repository(db, repo_url, repo_name)
                        DatabaseManager.save_commits(db, repo.id, commits)
                        
                        # Update stats
                        contributors = analyzer.get_contributors()
                        repo.total_commits = len(commits)
                        repo.total_contributors = len(contributors)
                        db.commit()
                        repo_id = repo.id
                    
                    # AI Analysis
                    if analyze_ai and semantic_engine:
                        status_text.text("🤖 Performing AI analysis...")
                        progress_bar.progress(0.70)
                        
                        analyzed_count = 0
                        for i, commit in enumerate(commits[:30]):  # Analyze first 30
                            if i % 5 == 0:
                                progress_bar.progress((70 + (i / 30) * 20) / 100)
                                status_text.text(f"🤖 Analyzing commit {i+1}/30...")
                            
                            try:
                                changes = analyzer.get_diff(commit.hash)
                                diff_text = "\n".join([c.diff for c in changes[:3]])
                                
                                analysis = semantic_engine.analyze_commit(
                                    commit.message,
                                    diff_text,
                                    commit.files_changed
                                )
                                
                                with get_db_session() as db:
                                    db_commit = db.query(Commit).filter(
                                        Commit.repository_id == repo_id,
                                        Commit.hash == commit.hash
                                    ).first()
                                    
                                    if db_commit:
                                        DatabaseManager.update_commit_analysis(
                                            db,
                                            db_commit.id,
                                            analysis.get("summary", ""),
                                            analysis.get("business_impact", ""),
                                            analysis.get("patterns", [])
                                        )
                                analyzed_count += 1
                            except:
                                pass
                        
                        # Index in vector store
                        status_text.text("🔍 Building search index...")
                        progress_bar.progress(0.95)
                        
                        with get_db_session() as db:
                            commits_data = [
                                {
                                    "hash": c.hash,
                                    "message": c.message,
                                    "author": c.author,
                                    "date": c.date.isoformat() if c.date else "",
                                    "files_changed": c.files_changed or [],
                                    "semantic_summary": c.semantic_summary or "",
                                    "business_impact": c.business_impact or "",
                                    "patterns_introduced": c.patterns_introduced or []
                                }
                                for c in db.query(Commit).filter(Commit.repository_id == repo_id).all()
                            ]
                        
                        vector_store.index_commits(repo_name, commits_data)
                    
                    progress_bar.progress(1.0)
                    status_text.text("✅ Analysis complete!")
                    
                    # Show summary with animation
                    st.success(f"Successfully analyzed {repo_name}!")
                    if not has_repositories():
                        st.balloons()
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Commits", len(commits))
                    with col2:
                        st.metric("Contributors", len(contributors))
                    with col3:
                        st.metric("Files Analyzed", len(set(f for c in commits for f in (c.files_changed or []))))
                    with col4:
                        st.metric("AI Analyzed", analyzed_count if analyze_ai else 0)
                    
                    # Top contributors chart
                    st.markdown("### 👥 Top Contributors")
                    top_contributors = sorted(
                        [(name, data["commits"]) for name, data in contributors.items()],
                        key=lambda x: x[1],
                        reverse=True
                    )[:5]
                    
                    if top_contributors:
                        df_contributors = pd.DataFrame(top_contributors, columns=["Contributor", "Commits"])
                        fig = px.bar(df_contributors, x="Contributor", y="Commits", 
                                    title="Top 5 Contributors",
                                    color="Commits",
                                    color_continuous_scale="blues")
                        fig.update_layout(
                            plot_bgcolor='rgba(0,0,0,0)',
                            paper_bgcolor='rgba(0,0,0,0)',
                            font=dict(color='#e0e0e0'),
                            title_font=dict(color='#ffffff', size=20),
                            xaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0'),
                            yaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0')
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    
                    analyzer.cleanup()
                    
                    # Auto-navigate to dashboard after 3 seconds
                    time.sleep(3)
                    st.session_state.page = 'dashboard'
                    st.session_state.selected_repo = repo
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    render_help_tooltip("Make sure the repository URL is correct and accessible")
                    if analyzer:
                        analyzer.cleanup()

elif st.session_state.page == 'query':
    st.markdown("## 💬 Query Interface")
    
    if not st.session_state.selected_repo:
        render_empty_state(
            icon="🔍",
            title="No Repository Selected",
            description="Please select a repository from the sidebar to start querying",
            action_label="Go to Dashboard",
            action_callback=lambda: st.session_state.update({'page': 'dashboard'}) or st.rerun()
        )
    else:
        repo = st.session_state.selected_repo
        st.markdown(f"### Repository: {repo.name}")
        
        semantic_engine, vector_store = init_services()
        
        if not semantic_engine:
            st.error("❌ OpenAI API key required for queries")
            render_help_tooltip("Add OPENAI_API_KEY to your .env file to enable AI-powered queries")
        else:
            # Query interface with better UX
            render_help_tooltip("Ask questions like: 'How did the authentication system evolve?' or 'What patterns were adopted over time?'")
            
            question = st.text_area(
                "Ask a question about the codebase evolution",
                placeholder="e.g., How did the authentication system evolve? Why was Redux introduced?",
                height=100
            )
            
            if st.button("🔍 Get Answer", type="primary", use_container_width=True):
                if question:
                    with st.spinner("🤔 Thinking..."):
                        # Search for relevant commits
                        search_results = vector_store.search_commits(repo.name, question, n_results=10)
                        
                        if not search_results:
                            st.warning("No relevant commits found. Make sure the repository was analyzed with AI enabled.")
                        else:
                            # Get commit details
                            with get_db_session() as db:
                                relevant_commits = []
                                for result in search_results:
                                    commit = db.query(Commit).filter(
                                        Commit.repository_id == repo.id,
                                        Commit.hash.like(f"{result['metadata'].get('hash', '')}%")
                                    ).first()
                                    
                                    if commit:
                                        relevant_commits.append({
                                            "hash": commit.hash,
                                            "date": commit.date.isoformat() if commit.date else "",
                                            "author": commit.author,
                                            "message": commit.message,
                                            "files_changed": commit.files_changed or [],
                                            "semantic_summary": commit.semantic_summary or ""
                                        })
                                
                                # Generate answer
                                repo_context = {
                                    "total_commits": repo.total_commits,
                                    "total_contributors": repo.total_contributors
                                }
                                
                                answer = semantic_engine.answer_evolution_question(
                                    question,
                                    relevant_commits,
                                    repo_context
                                )
                                
                                # Save query
                                DatabaseManager.save_query(
                                    db,
                                    repo.id,
                                    question,
                                    answer,
                                    [c["hash"] for c in relevant_commits[:5]]
                                )
                            
                            # Display answer with success animation
                            st.success("✅ Answer generated!")
                            
                            # Display the actual answer
                            st.markdown("### 📝 Answer")
                            st.markdown(f'<div class="insight-card">{answer}</div>', unsafe_allow_html=True)
                            
                            # Show relevant commits with enhanced timeline view
                            if relevant_commits:
                                st.markdown("### 🔗 Relevant Commits (Timeline)")
                                
                                # Sort commits by date for chronological order
                                sorted_commits = sorted(
                                    relevant_commits[:10],  # Show more commits for better evolution view
                                    key=lambda x: x["date"] if x["date"] else ""
                                )
                                
                                for i, commit in enumerate(sorted_commits):
                                    if commit["date"]:
                                        commit_datetime = datetime.fromisoformat(commit["date"])
                                        date_str = commit_datetime.strftime("%Y-%m-%d")
                                        time_str = commit_datetime.strftime("%H:%M:%S")
                                        relative_time = get_relative_time(commit_datetime)
                                    else:
                                        date_str = "Unknown"
                                        time_str = ""
                                        relative_time = ""
                                    
                                    # Add timeline indicator
                                    timeline_icon = "🔵" if i == 0 else "⚪"
                                    
                                    st.markdown(f"""
                                    <div class="commit-card" style="border-left-color: {'#00ff00' if i == 0 else '#00d4ff'};">
                                        <div style="display: flex; justify-content: space-between; align-items: center;">
                                            <div>
                                                <strong>{timeline_icon} {commit['hash'][:8]}</strong> by {commit['author']}
                                            </div>
                                            <div style="text-align: right;">
                                                <small style="color: #00d4ff;">{date_str} {time_str}</small><br>
                                                <small style="color: #888;">{relative_time}</small>
                                            </div>
                                        </div>
                                        <div style="margin-top: 0.5rem;">
                                            <em style="color: #a0a0a0;">{commit['message'][:200]}</em>
                                        </div>
                                        {f'<div style="margin-top: 0.5rem;"><small style="color: #00d4ff;">📁 {len(commit["files_changed"])} files changed</small></div>' if commit.get("files_changed") else ''}
                                    </div>
                                    """, unsafe_allow_html=True)
            
            # Recent queries section
            st.markdown("### 📜 Recent Queries")
            with get_db_session() as db:
                recent_queries = DatabaseManager.get_recent_queries(db, repo.id, limit=5)
                if recent_queries:
                    for query in recent_queries:
                        with st.expander(f"❓ {query.question[:100]}..."):
                            st.markdown(query.answer)
                            st.caption(f"Asked on {query.created_at.strftime('%Y-%m-%d %H:%M')}")
                else:
                    st.info("No queries yet. Ask your first question above!")

elif st.session_state.page == 'visualize':
    st.markdown("## 📈 Visualizations")
    
    if not st.session_state.selected_repo:
        render_empty_state(
            icon="📊",
            title="No Repository Selected",
            description="Select a repository to view its evolution visualizations",
            action_label="Go to Dashboard",
            action_callback=lambda: st.session_state.update({'page': 'dashboard'}) or st.rerun()
        )
    else:
        repo = st.session_state.selected_repo
        st.markdown(f"### Repository: {repo.name}")
        
        with get_db_session() as db:
            commits = db.query(Commit).filter(
                Commit.repository_id == repo.id
            ).order_by(Commit.date).all()
            
            if commits:
                # Complexity Trend
                st.markdown("### 📈 Complexity Trend Over Time")
                
                complexity_data = []
                cumulative_additions = 0
                cumulative_deletions = 0
                
                for commit in commits:
                    cumulative_additions += commit.additions or 0
                    cumulative_deletions += commit.deletions or 0
                    
                    complexity_data.append({
                        'Date': commit.date,
                        'Cumulative Lines': cumulative_additions - cumulative_deletions,
                        'Files Changed': len(commit.files_changed) if commit.files_changed else 0,
                        'Commit': commit.hash[:8]
                    })
                
                df_complexity = pd.DataFrame(complexity_data)
                
                fig = make_subplots(
                    rows=2, cols=1,
                    subplot_titles=("Code Size Evolution", "Files Changed per Commit"),
                    vertical_spacing=0.1
                )
                
                fig.add_trace(
                    go.Scatter(x=df_complexity['Date'], y=df_complexity['Cumulative Lines'],
                              mode='lines', name='Code Size',
                              line=dict(color='#00d4ff', width=2)),
                    row=1, col=1
                )
                
                fig.add_trace(
                    go.Bar(x=df_complexity['Date'], y=df_complexity['Files Changed'],
                          name='Files Changed',
                          marker_color='#0066ff'),
                    row=2, col=1
                )
                
                fig.update_layout(
                    height=600,
                    showlegend=True,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#e0e0e0'),
                    title_font=dict(color='#ffffff', size=16),
                    xaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0'),
                    yaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0'),
                    xaxis2=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0'),
                    yaxis2=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0')
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Contributor Activity
                st.markdown("### 👥 Contributor Activity")
                
                contributor_commits = {}
                for commit in commits:
                    month = commit.date.strftime('%Y-%m') if commit.date else 'Unknown'
                    author = commit.author
                    
                    if author not in contributor_commits:
                        contributor_commits[author] = {}
                    if month not in contributor_commits[author]:
                        contributor_commits[author][month] = 0
                    contributor_commits[author][month] += 1
                
                # Create heatmap data
                authors = list(contributor_commits.keys())[:10]  # Top 10 contributors
                months = sorted(set(m for a in contributor_commits.values() for m in a.keys()))
                
                heatmap_data = []
                for author in authors:
                    row = [contributor_commits[author].get(month, 0) for month in months]
                    heatmap_data.append(row)
                
                fig_heatmap = go.Figure(data=go.Heatmap(
                    z=heatmap_data,
                    x=months,
                    y=authors,
                    colorscale='Blues',
                    text=heatmap_data,
                    texttemplate="%{text}",
                    textfont={"size": 10}
                ))
                
                fig_heatmap.update_layout(
                    title="Contributor Activity Heatmap",
                    xaxis_title="Month",
                    yaxis_title="Contributor",
                    height=400,
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#e0e0e0'),
                    title_font=dict(color='#ffffff', size=20),
                    xaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0'),
                    yaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0')
                )
                
                st.plotly_chart(fig_heatmap, use_container_width=True)
                
                # Pattern Timeline
                st.markdown("### 🎯 Pattern Adoption Timeline")
                
                patterns_data = []
                seen_patterns = set()
                
                for commit in commits:
                    if commit.patterns_introduced:
                        for pattern in commit.patterns_introduced:
                            if pattern and pattern not in seen_patterns:
                                patterns_data.append({
                                    'Pattern': pattern,
                                    'Date': commit.date,
                                    'Author': commit.author,
                                    'Commit': commit.hash[:8]
                                })
                                seen_patterns.add(pattern)
                
                if patterns_data:
                    df_patterns = pd.DataFrame(patterns_data)
                    
                    fig_timeline = px.scatter(df_patterns, x='Date', y='Pattern',
                                             hover_data=['Author', 'Commit'],
                                             title="Technology & Pattern Adoption",
                                             color='Pattern',
                                             size_max=15)
                    
                    fig_timeline.update_traces(marker=dict(size=12))
                    fig_timeline.update_layout(
                        height=400,
                        showlegend=False,
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)',
                        font=dict(color='#e0e0e0'),
                        title_font=dict(color='#ffffff', size=20),
                        xaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0'),
                        yaxis=dict(gridcolor='rgba(255,255,255,0.1)', color='#e0e0e0')
                    )
                    
                    st.plotly_chart(fig_timeline, use_container_width=True)
                else:
                    st.info("No patterns detected. Run analysis with AI enabled to detect patterns.")
                
                # 3D Visualizations
                if Visualizations3D:
                    st.markdown("---")
                    Visualizations3D.show_3d_visualizations(commits)
            else:
                st.warning("No commits found for this repository")

elif st.session_state.page == 'insights':
    st.markdown("## 💡 Insights")
    
    if not st.session_state.selected_repo:
        render_empty_state(
            icon="💡",
            title="No Repository Selected",
            description="Select a repository to generate AI-powered insights",
            action_label="Go to Dashboard",
            action_callback=lambda: st.session_state.update({'page': 'dashboard'}) or st.rerun()
        )
    else:
        repo = st.session_state.selected_repo
        st.markdown(f"### Repository: {repo.name}")
        
        semantic_engine, _ = init_services()
        
        if st.button("🔮 Generate New Insights", type="primary"):
            if not semantic_engine:
                st.error("Please set your OpenAI API key to generate insights")
                render_help_tooltip("Add OPENAI_API_KEY to your .env file to enable AI-powered insights")
            else:
                with st.spinner("Analyzing repository patterns..."):
                    with get_db_session() as db:
                        commits = db.query(Commit).filter(
                            Commit.repository_id == repo.id
                        ).all()
                        
                        # Calculate stats
                        contributors = {}
                        file_changes = {}
                        
                        for commit in commits:
                            author = commit.author
                            if author not in contributors:
                                contributors[author] = 0
                            contributors[author] += 1
                            
                            if commit.files_changed:
                                for file in commit.files_changed:
                                    if file not in file_changes:
                                        file_changes[file] = 0
                                    file_changes[file] += 1
                        
                        repo_stats = {
                            "total_commits": len(commits),
                            "total_contributors": len(contributors),
                            "top_contributors": sorted(
                                [(name, count) for name, count in contributors.items()],
                                key=lambda x: x[1],
                                reverse=True
                            )[:5],
                            "most_changed_files": sorted(
                                [(file, count) for file, count in file_changes.items()],
                                key=lambda x: x[1],
                                reverse=True
                            )[:10]
                        }
                        
                        # Generate insights
                        ai_insights = semantic_engine.generate_insights(repo_stats)
                        
                        # Save insights
                        for insight in ai_insights:
                            DatabaseManager.save_insight(
                                db,
                                repo.id,
                                insight.get("type", "general"),
                                insight.get("title", ""),
                                insight.get("description", ""),
                                insight
                            )
                        
                        st.success(f"🎉 Generated {len(ai_insights)} new insights!")
        
        # Display insights
        with get_db_session() as db:
            insights = DatabaseManager.get_insights(db, repo.id)
            
            if insights:
                for insight in insights:
                    insight_type_icon = {
                        "ownership": "👥",
                        "collaboration": "🤝",
                        "complexity": "📊",
                        "evolution": "🔄",
                        "pattern": "🎯",
                        "general": "💡"
                    }.get(insight.type, "💡")
                    
                    st.markdown(f"""
                    <div class="insight-card">
                        <h3>{insight_type_icon} {insight.title}</h3>
                        <p>{insight.description}</p>
                        <small style="color: #888;">Generated on {insight.created_at.strftime('%Y-%m-%d %H:%M') if insight.created_at else 'Unknown'}</small>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No insights yet. Click 'Generate New Insights' to analyze the repository!")

# Footer with better styling
st.markdown("---")
st.markdown("""
<p style="text-align: center; color: #666;">
    Built with ❤️ for better developer experience | Powered by OpenAI & ChromaDB
</p>
""", unsafe_allow_html=True)