import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import logging
import traceback
import time
import json
import numpy as np

# Import our modules
from slack_integration.client import SlackClient
from slack_integration.fetcher import MessageFetcher
from analysis.sentiment import SentimentAnalyzer
from analysis.trends import TrendAnalyzer
from analysis.insights import InsightsGenerator
from analysis.parallel_processor import ParallelProcessor, AsyncProgressUpdater
from database.cache import SentimentCache
from ui.progress import ProgressTracker, StreamingResults
from utils.logging_config import setup_logging, get_logger
from utils.export_handler import ExportHandler
from utils.retry_handler import APIRetryHandler, default_retry_handler

# Load environment variables
load_dotenv()

# Setup logging with file output
log_file, error_file = setup_logging()
logger = get_logger(__name__)

# Display log locations in sidebar
if 'log_files' not in st.session_state:
    st.session_state.log_files = {'main': log_file, 'error': error_file}

# Page config
st.set_page_config(
    page_title="Employee Engagement Pulse",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'slack_client' not in st.session_state:
    st.session_state.slack_client = None
if 'selected_channels' not in st.session_state:
    st.session_state.selected_channels = []
if 'analysis_data' not in st.session_state:
    st.session_state.analysis_data = None
if 'view_mode' not in st.session_state:
    st.session_state.view_mode = 'manager'  # 'manager' or 'analyst'
if 'dark_mode' not in st.session_state:
    st.session_state.dark_mode = False


def init_slack_client():
    try:
        token = os.environ.get("SLACK_BOT_TOKEN")
        if not token:
            st.error("❌ SLACK_BOT_TOKEN not found in environment variables")
            st.info("Please set your Slack Bot Token in the .env file")
            return None
        
        client = SlackClient(token)
        return client
    except Exception as e:
        st.error(f"❌ Failed to connect to Slack: {str(e)}")
        return None


def apply_dark_mode():
    """Apply dark mode CSS if enabled"""
    if st.session_state.dark_mode:
        st.markdown("""
        <style>
        /* Dark mode styles */
        .stApp {
            background-color: #1a1a1a;
            color: #e0e0e0;
        }
        .stSidebar {
            background-color: #2d2d2d;
        }
        .stButton>button {
            background-color: #4a4a4a;
            color: #e0e0e0;
        }
        .stSelectbox>div>div {
            background-color: #3a3a3a;
            color: #e0e0e0;
        }
        .stMetric {
            background-color: #2d2d2d;
            padding: 10px;
            border-radius: 5px;
        }
        h1, h2, h3 {
            color: #f0f0f0;
        }
        .stTabs [data-baseweb="tab-list"] {
            background-color: #2d2d2d;
        }
        .stTabs [data-baseweb="tab"] {
            color: #e0e0e0;
        }
        .stExpander {
            background-color: #2d2d2d;
        }
        </style>
        """, unsafe_allow_html=True)

def main():
    # Apply dark mode if enabled
    apply_dark_mode()
    
    # View mode toggle in header with responsive layout
    if st.session_state.get('mobile_view', False):
        # Mobile layout - stack vertically
        st.title("🎯 Employee Engagement Pulse")
        col1, col2 = st.columns(2)
        with col1:
            view_options = ['Manager View', 'Analyst View']
            selected_view = st.selectbox(
                "View Mode",
                view_options,
                index=0 if st.session_state.view_mode == 'manager' else 1,
                label_visibility="collapsed"
            )
            st.session_state.view_mode = 'manager' if selected_view == 'Manager View' else 'analyst'
        with col2:
            dark_mode = st.checkbox("🌙 Dark Mode", value=st.session_state.dark_mode)
            if dark_mode != st.session_state.dark_mode:
                st.session_state.dark_mode = dark_mode
                st.rerun()
    else:
        # Desktop layout
        col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
        with col1:
            st.title("🎯 Employee Engagement Pulse")
        with col2:
            st.write("")  # Spacer
        with col3:
            view_options = ['Manager View', 'Analyst View']
            selected_view = st.selectbox(
                "View Mode",
                view_options,
                index=0 if st.session_state.view_mode == 'manager' else 1,
                label_visibility="collapsed"
            )
            st.session_state.view_mode = 'manager' if selected_view == 'Manager View' else 'analyst'
        with col4:
            dark_mode = st.checkbox("🌙", value=st.session_state.dark_mode, help="Toggle Dark Mode")
            if dark_mode != st.session_state.dark_mode:
                st.session_state.dark_mode = dark_mode
                st.rerun()
    
    st.markdown("Real-time team sentiment analysis from Slack conversations")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Initialize Slack client
        if st.button("🔌 Connect to Slack"):
            with st.spinner("Connecting to Slack..."):
                st.session_state.slack_client = init_slack_client()
                if st.session_state.slack_client:
                    st.success("✅ Connected to Slack!")
        
        # Channel selection
        if st.session_state.slack_client:
            st.subheader("📢 Select Channels")
            
            # Add checkbox to include private channels
            include_private = st.checkbox("Include private channels", value=True)
            
            channels = st.session_state.slack_client.get_channels(include_private=include_private)
            
            if not channels:
                st.error("❌ Unable to fetch channels. Please check:")
                st.info("""
                1. Add required OAuth scopes to your Slack app:
                   - `channels:read` - List public channels
                   - `channels:history` - Read public channel messages
                   - `groups:read` - List private channels
                   - `groups:history` - Read private channel messages
                   - `reactions:read` - Read reactions
                   - `users:read` - Get user info
                
                2. Visit https://api.slack.com/apps
                3. Select your app → OAuth & Permissions
                4. Add the scopes above
                5. Reinstall the app to your workspace
                6. **Important:** Bot must be added to private channels to see them
                """)
            else:
                # Separate public and private channels for clarity
                public_channels = [ch for ch in channels if not ch.get('is_private', False)]
                private_channels = [ch for ch in channels if ch.get('is_private', False)]
                
                # Create channel options with labels
                channel_options = {}
                channel_display = []
                
                if public_channels:
                    for ch in public_channels:
                        display_name = f"# {ch['name']}"
                        channel_options[display_name] = ch['id']
                        channel_display.append(display_name)
                
                if private_channels:
                    for ch in private_channels:
                        display_name = f"🔒 {ch['name']}"
                        channel_options[display_name] = ch['id']
                        channel_display.append(display_name)
                
                st.info(f"Found {len(public_channels)} public and {len(private_channels)} private channels")
                
                selected_names = st.multiselect(
                    "Choose channels to analyze",
                    options=channel_display,
                    default=[]
                )
                
                st.session_state.selected_channels = [channel_options[name] for name in selected_names]
            
            # Analysis parameters
            st.subheader("📊 Analysis Settings")
            lookback_days = st.slider("Days to analyze", 1, 30, 14)
            
            # Include bot messages checkbox
            include_bots = st.checkbox(
                "Include bot messages",
                value=True,
                help="Include messages from bots (e.g., integration bots that forward human conversations)"
            )
            
            # LLM provider selection
            llm_provider = st.selectbox(
                "LLM Provider",
                ["openai", "anthropic"],
                index=0 if os.environ.get("OPENAI_API_KEY") else 1
            )
            
            # Run analysis button
            if st.button("🚀 Run Analysis", type="primary"):
                if not st.session_state.selected_channels:
                    st.warning("Please select at least one channel")
                else:
                    st.session_state.start_analysis = True
                    st.session_state.analysis_params = {
                        'lookback_days': lookback_days,
                        'llm_provider': llm_provider,
                        'include_bots': include_bots
                    }
            
            # Demo data section
            st.divider()
            st.subheader("🎭 Demo Mode")
            if st.button("📦 Load Demo Data", help="Load pre-generated realistic team data"):
                st.session_state.load_demo_data = True
        
        # Debug section
        with st.expander("🔧 Debug Information"):
            st.write("**Log Files:**")
            if 'log_files' in st.session_state:
                st.code(f"Main log: {st.session_state.log_files['main']}")
                st.code(f"Error log: {st.session_state.log_files['error']}")
            st.write("**Selected Channels:**", st.session_state.selected_channels)
            st.write("**Slack Connected:**", st.session_state.slack_client is not None)
    
    # Main dashboard area
    if st.session_state.get('load_demo_data', False):
        # Load and analyze demo data
        load_demo_data()
        # Note: load_demo_data() handles flag clearing and rerun internally
    elif st.session_state.get('start_analysis', False):
        # Run analysis in main area
        params = st.session_state.analysis_params
        run_analysis(params['lookback_days'], params['llm_provider'], params['include_bots'])
        # Reset the flag after analysis
        st.session_state.start_analysis = False
    elif st.session_state.analysis_data:
        if st.session_state.view_mode == 'manager':
            display_manager_dashboard()
        else:
            display_dashboard()
    else:
        # Welcome screen
        st.info("👈 Connect to Slack and select channels to begin analysis or load demo data")
        
        # Quick demo option
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🎬 Try with Demo Data", type="primary", use_container_width=True):
                st.session_state.load_demo_data = True
                st.rerun()


def run_analysis(lookback_days: int, llm_provider: str, include_bots: bool = False):
    # Initialize enhanced progress tracker
    progress_tracker = ProgressTracker()
    progress_ui = progress_tracker.create_progress_ui()
    
    # Initialize parallel processor
    parallel_processor = ParallelProcessor(max_workers=5)
    
    try:
        logger.info(f"Starting analysis: lookback_days={lookback_days}, llm_provider={llm_provider}, include_bots={include_bots}")
        
        # Stage 1: Initialize components
        progress_tracker.update_stage('init', 0.2)
        progress_tracker.add_activity("Initializing analysis components", "info")
        
        logger.debug("Initializing components...")
        fetcher = MessageFetcher(st.session_state.slack_client)
        sentiment_analyzer = SentimentAnalyzer(llm_provider)
        trend_analyzer = TrendAnalyzer()
        insights_generator = InsightsGenerator(llm_provider)
        cache = SentimentCache()
        
        progress_tracker.update_stage('init', 1.0)
        progress_tracker.add_activity("Components initialized", "success")
        time.sleep(0.5)  # Brief pause for UI update
        
        # Stage 2: Fetch messages
        progress_tracker.update_stage('fetch', 0.1)
        progress_tracker.add_activity(f"Fetching messages from {len(st.session_state.selected_channels)} channel(s)", "progress")
        
        messages_df = fetcher.fetch_channel_messages(
            st.session_state.selected_channels,
            lookback_days,
            include_bots=include_bots
        )
        
        if messages_df.empty:
            progress_tracker.show_error("No messages found in selected channels", recoverable=False)
            return
        
        # Get message stats and update UI
        stats = fetcher.get_message_stats(messages_df)
        progress_tracker.update_metrics(
            messages=stats['total_messages'],
            users=stats['unique_users'],
            channels=len(st.session_state.selected_channels)
        )
        progress_tracker.update_stage('fetch', 1.0)
        progress_tracker.add_activity(f"Fetched {stats['total_messages']} messages", "success")
        
        # Show preview of messages
        progress_tracker.show_partial_results({
            'messages_preview': messages_df['text'].head(3).tolist() if 'text' in messages_df.columns else []
        })
        
        # Stage 3: Analyze sentiment with progress updates
        progress_tracker.update_stage('sentiment', 0.1)
        progress_tracker.add_activity("Starting AI sentiment analysis", "progress")
        
        # Process sentiment in parallel batches
        batch_size = 10
        total_batches = (len(messages_df) + batch_size - 1) // batch_size
        processed_count = [0]  # Use list to allow modification in callback
        
        def progress_callback(progress):
            processed_count[0] += 1
            progress_tracker.update_stage('sentiment', progress)
            progress_tracker.add_activity(f"Processed batch {processed_count[0]}/{total_batches}", "progress")
            
            # Show early sentiment indicator on first batch
            if processed_count[0] == 1 and 'final_sentiment' in messages_df.columns:
                avg_sentiment = messages_df['final_sentiment'].mean()
                sentiment_label = "positive" if avg_sentiment > 6 else "neutral" if avg_sentiment > 4 else "concerning"
                progress_tracker.show_partial_results({'sentiment_preview': sentiment_label})
        
        # Process messages with parallel sentiment analysis
        messages_df = parallel_processor.process_messages_parallel(
            messages_df, 
            sentiment_analyzer, 
            batch_size,
            progress_callback=progress_callback
        )
        
        progress_tracker.update_stage('sentiment', 1.0)
        progress_tracker.add_activity("Sentiment analysis complete", "success")
        
        # Stage 4 & 5: Calculate trends and generate insights in parallel
        progress_tracker.update_stage('trends', 0.1)
        progress_tracker.add_activity("Calculating trends and generating insights", "progress")
        
        # Run trend analysis and initial insights in parallel
        with parallel_processor.executor:
            trend_future = parallel_processor.executor.submit(trend_analyzer.calculate_trends, messages_df)
            
            # Show progress while waiting
            for i in range(5):
                progress_tracker.update_stage('trends', 0.2 + i * 0.15)
                time.sleep(0.3)
            
            trends = trend_future.result(timeout=30)
            progress_tracker.update_stage('trends', 1.0)
            progress_tracker.add_activity("Trend analysis complete", "success")
        
        # Generate insights
        progress_tracker.update_stage('insights', 0.1)
        progress_tracker.add_activity("Generating manager insights with AI", "progress")
        
        insights = insights_generator.generate_team_insights(
            messages_df, trends, trends.get('burnout_analysis', {})
        )
        
        progress_tracker.update_stage('insights', 1.0)
        progress_tracker.add_activity("Insights generated", "success")
        
        # Cache results
        cache.save_messages(messages_df)
        
        # Store analysis data
        st.session_state.analysis_data = {
            'messages': messages_df,
            'stats': stats,
            'trends': trends,
            'insights': insights,
            'timestamp': datetime.now()
        }
        
        # Complete with success animation
        progress_tracker.complete(success=True)
        time.sleep(1)  # Let user see the completion
        
        # Cleanup
        parallel_processor.cleanup()
        
        # Clear the start_analysis flag to prevent re-running
        st.session_state.start_analysis = False
        
        # Display success message
        st.success("✅ Analysis complete! Results are ready.")
        
        # Force a rerun to display the dashboard
        st.rerun()
        
    except Exception as e:
        error_msg = f"Analysis failed: {str(e)}"
        
        # Update progress tracker with error
        progress_tracker.show_error(error_msg, recoverable=True)
        progress_tracker.add_activity(f"Error: {str(e)[:100]}", "error")
        
        # Log full traceback
        logger.error(f"{error_msg}\n{traceback.format_exc()}")
        
        # Show log file location for debugging
        st.warning(f"📝 Check logs for details: `{st.session_state.log_files['error']}`")
        
        # Show more specific error help
        if "unexpected keyword argument" in str(e):
            st.info("This might be an API version issue. Try updating the OpenAI library: `pip install --upgrade openai`")
        elif "NA is ambiguous" in str(e):
            st.info("Data processing error detected. This has been fixed in the latest version.")
        
        # Cleanup on error
        try:
            parallel_processor.cleanup()
        except:
            pass


def display_dashboard():
    data = st.session_state.analysis_data
    
    # Header metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        health_score = data['trends'].get('overall_health', {}).get('score', 0)
        status = data['trends'].get('overall_health', {}).get('status', 'unknown')
        color = "🟢" if status == "healthy" else "🟡" if status == "moderate" else "🔴"
        st.metric(
            "Team Health Score",
            f"{health_score}/10 {color}",
            delta=f"{data['trends'].get('overall_health', {}).get('trend', 'stable')}"
        )
    
    with col2:
        avg_sentiment = data['messages']['final_sentiment'].mean()
        st.metric(
            "Avg Sentiment",
            f"{avg_sentiment:.1f}/10",
            delta=f"{avg_sentiment - 5:.1f} from neutral"
        )
    
    with col3:
        burnout_risk = data['trends'].get('burnout_analysis', {}).get('risk_level', 'low')
        risk_emoji = "⚠️" if burnout_risk == "high" else "⚡" if burnout_risk == "medium" else "✅"
        st.metric(
            "Burnout Risk",
            f"{burnout_risk.upper()} {risk_emoji}",
            delta=None
        )
    
    with col4:
        active_users = data['stats']['unique_users']
        st.metric(
            "Active Users",
            active_users,
            delta=f"{data['stats']['total_messages']} messages"
        )
    
    # Tabs for different views
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["📈 Trends", "🎯 Insights", "👥 Teams", "⚠️ Alerts", "🔮 Predictions", "📊 Report"])
    
    with tab1:
        display_trends(data)
    
    with tab2:
        display_insights(data)
    
    with tab3:
        display_team_analysis(data)
    
    with tab4:
        display_alerts(data)
    
    with tab5:
        display_predictions(data)
    
    with tab6:
        display_report(data)


def display_trends(data):
    st.header("Sentiment Trends")
    
    # Daily sentiment trend
    if 'daily_stats' in data['trends'] and not data['trends']['daily_stats'].empty:
        daily = data['trends']['daily_stats']
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily['date'],
            y=daily['avg_sentiment'],
            mode='lines+markers',
            name='Daily Sentiment',
            line=dict(color='blue', width=2)
        ))
        
        fig.add_trace(go.Scatter(
            x=daily['date'],
            y=daily['sentiment_ma_7d'],
            mode='lines',
            name='7-Day Average',
            line=dict(color='orange', width=2, dash='dash')
        ))
        
        # Add burnout threshold line
        fig.add_hline(y=4, line_dash="dot", line_color="red", 
                     annotation_text="Burnout Threshold")
        
        fig.update_layout(
            title="Team Sentiment Over Time (Click points for details)",
            xaxis_title="Date",
            yaxis_title="Sentiment Score (1-10)",
            height=400,
            hovermode='x unified',
            clickmode='event+select'
        )
        
        # Make chart interactive with drill-down
        selected_points = st.plotly_chart(
            fig, 
            use_container_width=True,
            key="sentiment_trend_chart",
            on_select="rerun",
            selection_mode="points"
        )
        
        # Show drill-down details for selected date
        if selected_points and selected_points.selection.points:
            point_data = selected_points.selection.points[0]
            if 'x' in point_data:
                selected_date = point_data['x']
                
                with st.expander(f"🔍 Details for {selected_date}", expanded=True):
                    # Filter messages for selected date
                    day_messages = data['messages'][
                        pd.to_datetime(data['messages']['timestamp']).dt.date == pd.to_datetime(selected_date).date()
                    ]
                    
                    if not day_messages.empty:
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Messages", len(day_messages))
                        with col2:
                            st.metric("Avg Sentiment", f"{day_messages['final_sentiment'].mean():.1f}")
                        with col3:
                            st.metric("Active Users", day_messages['user_name'].nunique())
                        
                        # Top messages
                        st.write("**Sample Messages from this day:**")
                        sample_msgs = day_messages.nlargest(2, 'final_sentiment')[['user_name', 'text', 'final_sentiment']]
                        for _, msg in sample_msgs.iterrows():
                            st.success(f"👤 {msg['user_name']} (Sentiment: {msg['final_sentiment']:.1f}): {msg['text'][:150]}...")
    
    # Engagement metrics
    col1, col2 = st.columns(2)
    
    with col1:
        # Message volume by day
        if 'daily_stats' in data['trends'] and not data['trends']['daily_stats'].empty:
            daily = data['trends']['daily_stats']
            fig = px.bar(daily, x='date', y='message_count', 
                        title="Daily Message Volume")
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Sentiment distribution
        fig = px.histogram(data['messages'], x='final_sentiment', 
                          nbins=20, title="Sentiment Distribution")
        fig.update_xaxes(title="Sentiment Score")
        fig.update_yaxes(title="Number of Messages")
        st.plotly_chart(fig, use_container_width=True)


def display_insights(data):
    st.header("AI-Generated Insights")
    
    insights = data['insights']
    
    # Executive summary
    if 'overall_summary' in insights:
        st.info(f"**Executive Summary:** {insights['overall_summary']}")
    
    # Key insights in columns
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("💡 Communication Health")
        if 'communication_health' in insights:
            health = insights['communication_health']
            st.write(health.get('assessment', 'No assessment available'))
            
            if health.get('strengths'):
                st.success("**Strengths:**")
                for strength in health['strengths']:
                    st.write(f"• {strength}")
            
            if health.get('concerns'):
                st.warning("**Concerns:**")
                for concern in health['concerns']:
                    st.write(f"• {concern}")
    
    with col2:
        st.subheader("🎯 Immediate Actions")
        if 'recommendations' in insights:
            for rec in insights['recommendations'][:3]:
                priority_color = {
                    'critical': '🔴',
                    'high': '🟠',
                    'medium': '🟡',
                    'low': '🟢'
                }.get(rec.get('priority', 'medium'), '⚪')
                
                st.write(f"{priority_color} **{rec.get('action', 'Action needed')}**")
                st.write(f"   *{rec.get('rationale', '')}*")
                st.write(f"   Timeline: {rec.get('timeline', 'ASAP')}")
                st.write("---")


def display_team_analysis(data):
    st.header("Team Analysis")
    
    # Team comparison
    if 'team_trends' in data['trends'] and data['trends']['team_trends']:
        teams_df = pd.DataFrame(data['trends']['team_trends'])
        
        # Team health scores
        fig = px.bar(teams_df, x='team', y='health_score', 
                    color='health_score',
                    color_continuous_scale='RdYlGn',
                    title="Team Health Scores")
        st.plotly_chart(fig, use_container_width=True)
        
        # Detailed team metrics
        st.subheader("Team Metrics")
        st.dataframe(
            teams_df[['team', 'avg_sentiment', 'team_size', 'total_messages', 'health_score']],
            use_container_width=True
        )
    
    # Top contributors
    st.subheader("Top Contributors")
    top_users = data['messages'].groupby('user_name').agg({
        'message_id': 'count',
        'final_sentiment': 'mean'
    }).nlargest(10, 'message_id')
    
    top_users.columns = ['Messages', 'Avg Sentiment']
    st.dataframe(top_users, use_container_width=True)


def display_alerts(data):
    st.header("⚠️ Alerts & Warnings")
    
    burnout = data['trends'].get('burnout_analysis', {})
    
    # Burnout risk alert
    if burnout.get('risk_level') == 'high':
        st.error("🚨 **HIGH BURNOUT RISK DETECTED**")
        
        if burnout.get('concerning_patterns'):
            st.write("**Concerning Patterns:**")
            for pattern in burnout['concerning_patterns']:
                st.write(f"• {pattern}")
        
        if burnout.get('high_risk_users'):
            st.write("**Team Members at Risk:**")
            for user in burnout['high_risk_users'][:5]:
                st.write(f"• {user['name']} (Sentiment: {user['avg_sentiment']:.1f})")
    
    elif burnout.get('risk_level') == 'medium':
        st.warning("⚡ **Moderate burnout indicators present**")
    else:
        st.success("✅ **No immediate burnout concerns**")
    
    # Recommendations
    if burnout.get('recommendations'):
        st.subheader("Recommended Actions")
        for rec in burnout['recommendations']:
            st.write(f"• {rec}")


def display_predictions(data):
    """Display predictive analytics and forecasts"""
    st.header("🔮 Predictive Analytics")
    
    # Initialize predictors
    burnout_predictor = BurnoutPredictor()
    trend_forecaster = TrendForecaster()
    
    # Burnout Risk Prediction
    st.subheader("🔥 7-Day Burnout Risk Forecast")
    
    if 'messages' in data and not data['messages'].empty:
        # Generate burnout predictions
        burnout_forecast = burnout_predictor.predict_burnout_risk(data['messages'], days_ahead=7)
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Team risk level gauge
            risk_score = burnout_forecast.get('team_risk_score', 5.0)
            fig = create_gauge_chart(
                10 - risk_score,  # Invert for visual (high score = low risk)
                "Team Risk Level",
                color_ranges={
                    'ranges': [
                        {'range': [0, 3], 'color': 'red'},
                        {'range': [3, 7], 'color': 'yellow'},
                        {'range': [7, 10], 'color': 'green'}
                    ]
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Confidence score
            confidence = burnout_forecast.get('confidence_level', 0.5)
            st.metric(
                "Prediction Confidence",
                f"{confidence*100:.0f}%",
                help="Based on data availability and consistency"
            )
        
        with col3:
            # Risk trend
            risk_level = burnout_forecast.get('team_risk_level', 'unknown')
            risk_emoji = "🔴" if risk_level == 'high' else "🟡" if risk_level == 'medium' else "🟢"
            st.metric(
                "7-Day Risk Outlook",
                f"{risk_emoji} {risk_level.upper()}",
                help="Predicted risk level for next week"
            )
        
        # High-risk users
        if burnout_forecast.get('high_risk_users'):
            st.warning("⚠️ **Team Members at Risk (Next 7 Days)**")
            
            risk_df = pd.DataFrame(burnout_forecast['high_risk_users'])
            
            # Create risk visualization
            fig = go.Figure()
            
            for idx, user in risk_df.iterrows():
                color = 'red' if user['risk_score'] > 7 else 'orange' if user['risk_score'] > 5 else 'yellow'
                fig.add_trace(go.Bar(
                    x=[user['risk_score']],
                    y=[user['user']],
                    orientation='h',
                    name=user['user'],
                    marker_color=color,
                    showlegend=False,
                    text=f"Risk: {user['risk_score']:.1f} | Predicted: {user['predicted_sentiment']:.1f}",
                    textposition='inside'
                ))
            
            fig.update_layout(
                title="Individual Risk Scores",
                xaxis_title="Risk Score (0-10)",
                height=300,
                xaxis=dict(range=[0, 10])
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Predictive recommendations
        if burnout_forecast.get('recommendations'):
            st.info("🎯 **Proactive Actions for Next Week**")
            for rec in burnout_forecast['recommendations'][:5]:
                st.write(rec)
    
    # Sentiment Trend Forecast
    st.subheader("📈 Sentiment Trend Forecast")
    
    if 'trends' in data and 'daily_stats' in data['trends'] and not data['trends']['daily_stats'].empty:
        # Generate forecast
        forecast_result = trend_forecaster.forecast_sentiment(
            data['trends']['daily_stats'],
            days_ahead=7
        )
        
        if 'error' not in forecast_result:
            # Create forecast visualization
            daily = data['trends']['daily_stats']
            
            fig = go.Figure()
            
            # Historical data
            fig.add_trace(go.Scatter(
                x=daily['date'],
                y=daily['avg_sentiment'],
                mode='lines+markers',
                name='Historical',
                line=dict(color='blue', width=2)
            ))
            
            # Forecast
            forecast_dates = pd.to_datetime(forecast_result['forecast_dates'])
            fig.add_trace(go.Scatter(
                x=forecast_dates,
                y=forecast_result['forecast_values'],
                mode='lines+markers',
                name='Forecast',
                line=dict(color='green', width=2, dash='dash'),
                marker=dict(size=8)
            ))
            
            # Confidence interval
            fig.add_trace(go.Scatter(
                x=forecast_dates.tolist() + forecast_dates.tolist()[::-1],
                y=forecast_result['confidence_upper'] + forecast_result['confidence_lower'][::-1],
                fill='toself',
                fillcolor='rgba(0,255,0,0.1)',
                line=dict(color='rgba(255,255,255,0)'),
                showlegend=False,
                name='Confidence Interval'
            ))
            
            # Add threshold line
            fig.add_hline(y=4, line_dash="dot", line_color="red",
                         annotation_text="Burnout Threshold")
            
            fig.update_layout(
                title="7-Day Sentiment Forecast with Confidence Interval",
                xaxis_title="Date",
                yaxis_title="Sentiment Score",
                height=400,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Forecast metrics
            col1, col2, col3 = st.columns(3)
            
            with col1:
                trend_direction = forecast_result.get('trend_direction', 'stable')
                trend_emoji = "📈" if trend_direction == 'improving' else "📉" if trend_direction == 'declining' else "➡️"
                st.metric(
                    "Forecast Trend",
                    f"{trend_emoji} {trend_direction.title()}"
                )
            
            with col2:
                confidence_score = forecast_result.get('confidence_score', 0.5)
                st.metric(
                    "Forecast Confidence",
                    f"{confidence_score*100:.0f}%"
                )
            
            with col3:
                if len(forecast_result['forecast_values']) > 0:
                    predicted_end = forecast_result['forecast_values'][-1]
                    current = daily['avg_sentiment'].iloc[-1]
                    change = predicted_end - current
                    st.metric(
                        "Expected Change",
                        f"{change:+.1f}",
                        delta=f"from {current:.1f} to {predicted_end:.1f}"
                    )
        else:
            st.error(f"Unable to generate forecast: {forecast_result.get('error')}")
    else:
        st.info("Insufficient data for trend forecasting. Need at least 3 days of data.")

def display_report(data):
    st.header("📊 Summary Report")
    
    # Generate report
    insights_gen = InsightsGenerator()
    report = insights_gen.generate_summary_report({
        'trends': data['trends'],
        'insights': data['insights']
    })
    
    st.markdown(report)
    
    # Export options
    st.subheader("📥 Export Options")
    export_handler = ExportHandler()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Markdown download
        st.download_button(
            label="📝 Download Markdown",
            data=report,
            file_name=f"engagement_pulse_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
            mime="text/markdown",
            use_container_width=True
        )
    
    with col2:
        # PDF export
        try:
            pdf_data = export_handler.export_to_pdf(data)
            st.download_button(
                label="📄 Download PDF Report",
                data=pdf_data,
                file_name=f"engagement_pulse_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"PDF generation failed: {str(e)}")
            logger.error(f"PDF export error: {str(e)}")
    
    with col3:
        # CSV export
        try:
            csv_data = export_handler.export_to_csv(data)
            st.download_button(
                label="📊 Download CSV Data",
                data=csv_data,
                file_name=f"engagement_pulse_{datetime.now().strftime('%Y%m%d_%H%M')}.zip",
                mime="application/zip",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"CSV export failed: {str(e)}")
            logger.error(f"CSV export error: {str(e)}")


def display_demo():
    st.header("Demo Dashboard")
    st.info("This is a demo with sample data. Connect to Slack to see real analysis.")
    
    # Create sample data
    import numpy as np
    
    dates = pd.date_range(end=datetime.now(), periods=14, freq='D')
    sample_data = {
        'date': dates,
        'sentiment': np.random.uniform(4, 8, 14),
        'messages': np.random.poisson(50, 14)
    }
    df = pd.DataFrame(sample_data)
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['date'], y=df['sentiment'], mode='lines+markers'))
    fig.update_layout(title="Sample Sentiment Trend", xaxis_title="Date", yaxis_title="Sentiment")
    st.plotly_chart(fig, use_container_width=True)


def load_demo_data():
    """Load pre-generated demo data for testing"""
    # Use empty container to reset layout context
    st.empty()
    
    # Simple progress display without columns
    progress_placeholder = st.empty()
    status_placeholder = st.empty()
    
    try:
        progress_placeholder.info("🔄 Loading demo data...")
        status_placeholder.progress(0.1)
        
        # Check if demo data file exists
        import os
        if not os.path.exists('demo_messages.json'):
            # Generate demo data first
            from data_generator import DemoDataGenerator
            generator = DemoDataGenerator()
            demo_messages = generator.generate_demo_data()
            generator.save_to_file(demo_messages)
        
        # Load demo messages from file
        with open('demo_messages.json', 'r') as f:
            demo_messages = json.load(f)
        
        # Convert to DataFrame
        messages_df = pd.DataFrame(demo_messages)
        messages_df['timestamp'] = pd.to_datetime(messages_df['ts'].astype(float), unit='s')
        messages_df['channel_name'] = 'test-buildathon'
        messages_df['channel_id'] = 'C_TEST_BUILDATHON'
        messages_df['message_id'] = messages_df['ts']
        messages_df['user_id'] = messages_df['user']
        messages_df['user_name'] = messages_df['user_info'].apply(lambda x: x['name'])
        messages_df['has_reactions'] = messages_df['reactions'].apply(lambda x: len(x) > 0)
        messages_df['reaction_count'] = messages_df['reactions'].apply(lambda x: sum(r['count'] for r in x) if x else 0)
        messages_df['word_count'] = messages_df['text'].apply(lambda x: len(x.split()))
        messages_df['is_thread'] = False
        messages_df['message_type'] = 'message'
        
        status_placeholder.progress(0.3)
        progress_placeholder.info(f"✅ Loaded {len(messages_df)} demo messages")
        
        # Initialize analyzers
        trend_analyzer = TrendAnalyzer()
        
        # For demo data, simulate sentiment scores instead of calling OpenAI
        status_placeholder.progress(0.5)
        progress_placeholder.info("💭 Simulating sentiment analysis...")
        
        # Add simulated sentiment scores based on message content
        import random
        random.seed(42)  # For consistency
        
        def simulate_sentiment(text):
            # Simple heuristic-based sentiment
            text_lower = text.lower()
            if any(word in text_lower for word in ['great', 'awesome', 'excellent', 'happy', 'excited', '🎉', '🚀', '💪']):
                return random.uniform(7, 9)
            elif any(word in text_lower for word in ['tired', 'stressed', 'frustrated', 'exhausted', 'overwhelmed', '😞', '😓', '😔']):
                return random.uniform(3, 5)
            elif any(word in text_lower for word in ['struggling', 'difficult', 'issue', 'problem', 'bug', '😅', '🤔']):
                return random.uniform(4, 6)
            else:
                return random.uniform(5, 7)
        
        messages_df['sentiment_score'] = messages_df['text'].apply(simulate_sentiment)
        messages_df['sentiment_confidence'] = 0.8
        messages_df['burnout_indicators'] = messages_df['text'].apply(
            lambda x: ['overwork'] if 'exhausted' in x.lower() or 'weekend' in x.lower() else []
        )
        messages_df['emotional_tone'] = messages_df['sentiment_score'].apply(
            lambda x: 'positive' if x > 6 else 'negative' if x < 4 else 'neutral'
        )
        messages_df['emoji_sentiment'] = messages_df['sentiment_score']  # Simplified
        messages_df['final_sentiment'] = messages_df['sentiment_score']
        
        status_placeholder.progress(0.7)
        progress_placeholder.info("✅ Sentiment analysis complete")
        
        # Calculate trends
        status_placeholder.progress(0.8)
        progress_placeholder.info("📈 Calculating trends...")
        trends = trend_analyzer.calculate_trends(messages_df)
        
        # Generate insights (simulated for demo)
        status_placeholder.progress(0.9)
        progress_placeholder.info("💡 Generating insights...")
        
        # Create simulated insights based on the data
        avg_sentiment = messages_df['final_sentiment'].mean()
        insights = {
            'overall_summary': f"Team shows {'positive' if avg_sentiment > 6 else 'moderate' if avg_sentiment > 4 else 'concerning'} engagement levels with varied sentiment across project phases.",
            'communication_health': {
                'assessment': 'Team communication patterns show normal project stress cycles',
                'strengths': [
                    'Regular daily standups maintained',
                    'Team members support each other during challenges',
                    'Celebration of wins and milestones'
                ],
                'concerns': [
                    'Some signs of stress during sprint deadlines',
                    'Weekend work mentioned by multiple team members',
                    'Junior team members showing learning curve stress'
                ]
            },
            'recommendations': [
                {
                    'priority': 'high',
                    'action': 'Schedule 1-on-1s with team members showing stress',
                    'rationale': 'Early intervention prevents burnout',
                    'timeline': 'This week'
                },
                {
                    'priority': 'medium',
                    'action': 'Review sprint capacity and deadlines',
                    'rationale': 'Reduce weekend work and overtime',
                    'timeline': 'Next sprint planning'
                },
                {
                    'priority': 'medium',
                    'action': 'Implement team wellness activities',
                    'rationale': 'Boost morale and team cohesion',
                    'timeline': 'Bi-weekly'
                }
            ]
        }
        
        # Store results
        stats = {
            'total_messages': len(messages_df),
            'unique_users': messages_df['user_id'].nunique(),
            'channels_analyzed': 1,
            'date_range': {
                'start': messages_df['timestamp'].min().isoformat(),
                'end': messages_df['timestamp'].max().isoformat()
            }
        }
        
        st.session_state.analysis_data = {
            'messages': messages_df,
            'stats': stats,
            'trends': trends,
            'insights': insights,
            'timestamp': datetime.now()
        }
        
        status_placeholder.progress(1.0)
        progress_placeholder.success("✅ Demo data loaded successfully!")
        time.sleep(1)
        
        # Clear placeholders before rerun
        progress_placeholder.empty()
        status_placeholder.empty()
        
        # Clear the flag to prevent re-loading on rerun
        st.session_state.load_demo_data = False
        
        # Force page refresh
        st.rerun()
        
    except Exception as e:
        progress_placeholder.error(f"❌ Failed to load demo data: {str(e)}")
        logger.error(f"Demo data loading failed: {traceback.format_exc()}")


def create_gauge_chart(value, title, max_value=10, color_ranges=None):
    """Create a gauge chart using plotly"""
    if color_ranges is None:
        color_ranges = {
            'ranges': [
                {'range': [0, 4], 'color': 'red'},
                {'range': [4, 7], 'color': 'yellow'},
                {'range': [7, 10], 'color': 'green'}
            ]
        }
    
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={'text': title},
        domain={'x': [0, 1], 'y': [0, 1]},
        gauge={
            'axis': {'range': [None, max_value]},
            'bar': {'color': 'darkblue'},
            'steps': color_ranges['ranges'],
            'threshold': {
                'line': {'color': 'red', 'width': 4},
                'thickness': 0.75,
                'value': 4
            }
        }
    ))
    
    fig.update_layout(height=200, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def display_manager_dashboard():
    """Manager-focused dashboard with executive summary"""
    data = st.session_state.analysis_data
    
    # Executive Summary Section
    st.header("📊 Executive Summary")
    
    # Responsive columns for mobile
    is_mobile = st.session_state.get('mobile_view', False)
    
    # Key metrics in visual format
    if is_mobile:
        # Stack metrics vertically on mobile
        col1, col2 = st.columns(2)
        col3, col4 = st.columns(2)
    else:
        col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        health_score = data['trends'].get('overall_health', {}).get('score', 0)
        fig = create_gauge_chart(health_score, "Team Health")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        avg_sentiment = data['messages']['final_sentiment'].mean()
        fig = create_gauge_chart(avg_sentiment, "Team Morale")
        st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        # Engagement score based on message activity
        engagement_score = min(10, (data['stats']['total_messages'] / data['stats']['unique_users']) / 5)
        fig = create_gauge_chart(engagement_score, "Engagement")
        st.plotly_chart(fig, use_container_width=True)
    
    with col4:
        # Risk indicator
        burnout_risk = data['trends'].get('burnout_analysis', {}).get('risk_level', 'low')
        risk_score = {'low': 8, 'medium': 5, 'high': 2}.get(burnout_risk, 5)
        fig = create_gauge_chart(risk_score, "Risk Level", color_ranges={
            'ranges': [
                {'range': [0, 3], 'color': 'red'},
                {'range': [3, 6], 'color': 'yellow'},
                {'range': [6, 10], 'color': 'green'}
            ]
        })
        st.plotly_chart(fig, use_container_width=True)
    
    # Action Priority Section
    st.header("🎯 Priority Actions")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🚨 Immediate Actions Required")
        burnout_analysis = data['trends'].get('burnout_analysis', {})
        
        if burnout_analysis.get('high_risk_users'):
            for user in burnout_analysis['high_risk_users'][:3]:
                st.error(f"**Check in with {user['name']}**  \n"
                        f"Sentiment: {user['avg_sentiment']:.1f}/10  \n"
                        f"Action: Schedule 1-on-1 this week")
        else:
            st.success("✅ No immediate concerns")
        
        if burnout_analysis.get('recommendations'):
            st.subheader("📋 Recommended Actions")
            for rec in burnout_analysis['recommendations'][:2]:
                st.info(f"• {rec}")
    
    with col2:
        st.subheader("📈 Team Trends")
        
        # Mini trend chart
        if 'daily_stats' in data['trends'] and not data['trends']['daily_stats'].empty:
            daily = data['trends']['daily_stats'].tail(7)
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=daily['date'],
                y=daily['avg_sentiment'],
                mode='lines+markers',
                fill='tozeroy',
                line=dict(color='blue', width=3)
            ))
            fig.update_layout(
                height=200,
                showlegend=False,
                margin=dict(l=0, r=0, t=0, b=0),
                yaxis=dict(range=[0, 10])
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Team Member Cards
    st.header("👥 Team Status")
    
    # Get user-level statistics
    user_stats = data['messages'].groupby('user_name').agg({
        'final_sentiment': 'mean',
        'message_id': 'count',
        'timestamp': 'max'
    }).reset_index()
    user_stats.columns = ['name', 'avg_sentiment', 'message_count', 'last_active']
    user_stats = user_stats.sort_values('avg_sentiment')
    
    # Display team members in a grid
    cols = st.columns(4)
    for idx, user in user_stats.iterrows():
        col_idx = idx % 4
        with cols[col_idx]:
            # Determine status color
            if user['avg_sentiment'] < 4:
                status_color = "🔴"
                bg_color = "#ffebee"
            elif user['avg_sentiment'] < 6:
                status_color = "🟡"
                bg_color = "#fff3e0"
            else:
                status_color = "🟢"
                bg_color = "#e8f5e9"
            
            st.markdown(
                f"""<div style="padding:10px; background-color:{bg_color}; border-radius:5px; margin-bottom:10px;">
                <b>{status_color} {user['name']}</b><br>
                Morale: {user['avg_sentiment']:.1f}/10<br>
                Activity: {user['message_count']} msgs
                </div>""",
                unsafe_allow_html=True
            )
    
    # Quick insights
    st.header("💡 Key Insights")
    insights = data['insights']
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info(f"**Team Strength**  \n"
               f"{insights.get('communication_health', {}).get('strengths', ['Good collaboration'])[0] if insights.get('communication_health', {}).get('strengths') else 'Team is collaborative'}")
    
    with col2:
        st.warning(f"**Watch Area**  \n"
                  f"{insights.get('communication_health', {}).get('concerns', ['Monitor workload'])[0] if insights.get('communication_health', {}).get('concerns') else 'Keep monitoring stress levels'}")
    
    with col3:
        trend = data['trends'].get('overall_health', {}).get('trend', 'stable')
        trend_icon = "📈" if trend == 'improving' else "📉" if trend == 'declining' else "➡️"
        st.success(f"**Trend: {trend_icon} {trend.title()}**  \n"
                  f"Team health is {trend}")


if __name__ == "__main__":
    main()