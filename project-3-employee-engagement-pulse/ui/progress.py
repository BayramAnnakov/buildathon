import streamlit as st
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import random

class ProgressTracker:
    """Enhanced progress tracking with unified command center UI"""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.stages = {
            'init': {'weight': 5, 'label': '🚀 Initializing', 'tips': [
                "Did you know? Team sentiment often correlates with productivity metrics",
                "Tip: Regular sentiment monitoring can prevent burnout before it happens",
                "Fun fact: Happy teams are 13% more productive according to research"
            ]},
            'fetch': {'weight': 20, 'label': '📥 Fetching Messages', 'tips': [
                "Gathering your team's conversations...",
                "Analyzing communication patterns across channels",
                "Processing message history and reactions"
            ]},
            'sentiment': {'weight': 40, 'label': '🧠 Analyzing Sentiment', 'tips': [
                "AI is reading between the lines...",
                "Detecting emotional nuances in team communication",
                "Evaluating both text and emoji sentiment"
            ]},
            'trends': {'weight': 20, 'label': '📈 Calculating Trends', 'tips': [
                "Identifying patterns in team morale",
                "Comparing daily and weekly sentiment changes",
                "Detecting potential burnout indicators"
            ]},
            'insights': {'weight': 15, 'label': '💡 Generating Insights', 'tips': [
                "Creating actionable recommendations",
                "Tailoring advice for your team's needs",
                "Preparing manager-focused insights"
            ]}
        }
        self.current_stage = None
        self.stage_progress = {stage: 0.0 for stage in self.stages}
        self.progress = 0
        self.messages_processed = 0
        self.total_messages = 0
        self.activities = []
        self.metrics = {'messages': 0, 'users': 0, 'channels': 0}
    
    def create_progress_ui(self):
        """Create unified progress command center with activity feed in main area"""
        
        # Clear any existing progress UI
        container = st.container()
        
        with container:
            # Header with gradient background
            st.markdown("""
                <style>
                .progress-header {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 2rem;
                    border-radius: 10px;
                    color: white;
                    margin-bottom: 1.5rem;
                }
                .activity-feed {
                    background: #f8f9fa;
                    border-radius: 8px;
                    padding: 1rem;
                    max-height: 400px;
                    overflow-y: auto;
                }
                .activity-item {
                    background: white;
                    padding: 0.75rem;
                    margin: 0.5rem 0;
                    border-radius: 6px;
                    border-left: 3px solid;
                    transition: all 0.3s ease;
                }
                .activity-item:hover {
                    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                }
                .stage-progress {
                    background: white;
                    padding: 1rem;
                    border-radius: 8px;
                    margin: 0.5rem 0;
                }
                </style>
            """, unsafe_allow_html=True)
            
            # Main header
            st.markdown("""
                <div class='progress-header'>
                    <h1 style='margin: 0; font-size: 2rem;'>🚀 Employee Engagement Analysis</h1>
                    <p style='margin: 0.5rem 0 0 0; opacity: 0.9;'>Processing your team's communication patterns with AI...</p>
                </div>
            """, unsafe_allow_html=True)
            
            # Overall progress bar with percentage
            progress_col1, progress_col2 = st.columns([5, 1])
            with progress_col1:
                self.main_progress = st.progress(0)
            with progress_col2:
                self.progress_percent = st.empty()
                self.progress_percent.markdown(
                    "<h2 style='text-align: center; margin: 0;'>0%</h2>",
                    unsafe_allow_html=True
                )
            
            # Two-column layout: Activity Feed (left) | Progress Details (right)
            left_col, right_col = st.columns([3, 2])
            
            with left_col:
                # Live Activity Feed - Main focus area
                st.markdown("### 📊 Live Analysis Activity")
                
                # Activity feed container
                self.activity_container = st.container()
                with self.activity_container:
                    self.activity_placeholder = st.empty()
                    self._update_activity_display()
                
                # Partial results container
                self.partial_results_container = st.container()
            
            with right_col:
                # Progress Stages
                st.markdown("### 🎯 Analysis Progress")
                
                # Stage progress indicators
                self.stages_container = st.container()
                with self.stages_container:
                    self.stage_placeholders = {}
                    for stage_key, stage_info in self.stages.items():
                        self.stage_placeholders[stage_key] = st.empty()
                        self._update_stage_display(stage_key)
                
                # Metrics Dashboard
                st.markdown("### 📈 Processing Metrics")
                self.metrics_container = st.container()
                with self.metrics_container:
                    metric_cols = st.columns(3)
                    with metric_cols[0]:
                        self.metric_messages = st.metric("Messages", "0")
                    with metric_cols[1]:
                        self.metric_users = st.metric("Users", "0")
                    with metric_cols[2]:
                        self.metric_channels = st.metric("Channels", "0")
                
                # Time elapsed
                self.time_container = st.empty()
                self._update_time_display()
            
            # Error/Info container (full width)
            self.error_container = st.empty()
            
            # Tips container
            self.tip_container = st.empty()
            self._show_random_tip()
        
        return container
    
    def _update_activity_display(self):
        """Update the activity feed display"""
        if not self.activities:
            self.activity_placeholder.info("⏳ Waiting for analysis to begin...")
        else:
            # Clear and update with Streamlit native components
            with self.activity_placeholder.container():
                # Show last 10 activities in reverse order (newest first)
                for activity in reversed(self.activities[-10:]):
                    icon = self._get_activity_icon(activity['type'])
                    time_str = activity['timestamp'].strftime('%H:%M:%S')
                    
                    # Use native Streamlit components based on type
                    message = f"{icon} {activity['message']} - {time_str}"
                    
                    if activity['type'] == 'success':
                        st.success(message)
                    elif activity['type'] == 'error':
                        st.error(message)
                    elif activity['type'] == 'warning':
                        st.warning(message)
                    else:  # info or progress
                        st.info(message)
    
    def _update_stage_display(self, stage_key: str):
        """Update individual stage progress display"""
        if stage_key not in self.stage_placeholders:
            return
            
        stage_info = self.stages[stage_key]
        progress = self.stage_progress[stage_key]
        
        # Determine icon based on progress
        if progress >= 1.0:
            icon = "✅"
            color = "#28a745"
        elif progress > 0:
            icon = "⏳"
            color = "#ffc107"
        elif stage_key == self.current_stage:
            icon = "▶️"
            color = "#007bff"
        else:
            icon = "⭕"
            color = "#6c757d"
        
        # Create stage display HTML
        stage_html = f"""
            <div class='stage-progress'>
                <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;'>
                    <span>
                        <span style='font-size: 1.2rem; margin-right: 0.5rem;'>{icon}</span>
                        <span style='font-weight: 500;'>{stage_info['label']}</span>
                    </span>
                    <span style='color: {color}; font-weight: bold;'>{int(progress * 100)}%</span>
                </div>
                <div style='background: #e9ecef; height: 6px; border-radius: 3px;'>
                    <div style='background: {color}; height: 100%; width: {progress * 100}%; 
                               border-radius: 3px; transition: width 0.5s ease;'></div>
                </div>
            </div>
        """
        
        self.stage_placeholders[stage_key].markdown(stage_html, unsafe_allow_html=True)
    
    def _update_time_display(self):
        """Update elapsed time display"""
        elapsed = datetime.now() - self.start_time
        mins, secs = divmod(elapsed.seconds, 60)
        time_str = f"{mins:02d}:{secs:02d}" if mins > 0 else f"{secs}s"
        self.time_container.info(f"⏱️ Elapsed: {time_str}")
    
    def _show_random_tip(self):
        """Show a random tip"""
        all_tips = []
        for stage_info in self.stages.values():
            all_tips.extend(stage_info['tips'])
        
        tip = random.choice(all_tips)
        self.tip_container.info(f"💡 {tip}")
    
    def _get_activity_icon(self, activity_type: str) -> str:
        """Get icon for activity type"""
        icons = {
            'success': '✅',
            'error': '❌',
            'warning': '⚠️',
            'info': 'ℹ️',
            'progress': '⏳'
        }
        return icons.get(activity_type, '📌')
    
    def _get_activity_color(self, activity_type: str) -> str:
        """Get color for activity type"""
        colors = {
            'success': '#28a745',
            'error': '#dc3545',
            'warning': '#ffc107',
            'info': '#17a2b8',
            'progress': '#6c757d'
        }
        return colors.get(activity_type, '#6c757d')
    
    def _calculate_overall_progress(self) -> float:
        """Calculate overall progress across all stages"""
        total_weight = sum(stage['weight'] for stage in self.stages.values())
        weighted_progress = sum(
            self.stages[stage]['weight'] * progress 
            for stage, progress in self.stage_progress.items()
        )
        return weighted_progress / total_weight if total_weight > 0 else 0
    
    def update_stage(self, stage: str, sub_progress: float = 0):
        """Update current stage with progress"""
        if stage not in self.stages:
            return
            
        self.current_stage = stage
        self.stage_progress[stage] = min(sub_progress, 1.0)
        
        # Update overall progress
        overall_progress = self._calculate_overall_progress()
        if hasattr(self, 'main_progress'):
            self.main_progress.progress(overall_progress)
            self.progress_percent.markdown(
                f"<h2 style='text-align: center; margin: 0;'>{int(overall_progress * 100)}%</h2>",
                unsafe_allow_html=True
            )
        
        # Update stage display
        self._update_stage_display(stage)
        
        # Update time
        self._update_time_display()
    
    def update_metrics(self, messages: int = 0, users: int = 0, channels: int = 0):
        """Update live metrics display"""
        self.metrics['messages'] = messages
        self.metrics['users'] = users
        self.metrics['channels'] = channels
        
        if hasattr(self, 'metric_messages'):
            self.metric_messages.metric("Messages", f"{messages:,}")
        if hasattr(self, 'metric_users'):
            self.metric_users.metric("Users", users)
        if hasattr(self, 'metric_channels'):
            self.metric_channels.metric("Channels", channels)
    
    def add_activity(self, message: str, activity_type: str = "info"):
        """Add to activity feed"""
        self.activities.append({
            'message': message,
            'type': activity_type,
            'timestamp': datetime.now()
        })
        
        # Update display
        if hasattr(self, 'activity_placeholder'):
            self._update_activity_display()
    
    def show_partial_results(self, data: Dict):
        """Display partial results as they become available"""
        if hasattr(self, 'partial_results_container'):
            with self.partial_results_container:
                if 'sentiment_preview' in data:
                    st.success(f"✨ Early indicator: Team sentiment appears to be {data['sentiment_preview']}")
                
                if 'messages_preview' in data and data['messages_preview']:
                    with st.expander("👀 Sample Messages Being Analyzed", expanded=False):
                        for msg in data['messages_preview'][:3]:
                            if msg:
                                st.write(f"• {msg[:100]}...")
    
    def show_error(self, error: str, recoverable: bool = True):
        """Display error with recovery options"""
        if hasattr(self, 'error_container'):
            if recoverable:
                self.error_container.warning(f"⚠️ {error}")
            else:
                self.error_container.error(f"❌ {error}")
        return False
    
    def complete(self, success: bool = True):
        """Show completion animation"""
        if success:
            # Update all stages to 100%
            for stage in self.stages:
                self.stage_progress[stage] = 1.0
                self._update_stage_display(stage)
            
            # Update main progress
            if hasattr(self, 'main_progress'):
                self.main_progress.progress(1.0)
                self.progress_percent.markdown(
                    "<h2 style='text-align: center; margin: 0; color: #28a745;'>100%</h2>",
                    unsafe_allow_html=True
                )
            
            # Add completion activity
            self.add_activity("Analysis completed successfully! 🎉", "success")
            
            # Show success message
            if hasattr(self, 'tip_container'):
                self.tip_container.success("✅ Analysis complete! Loading results...")
            
            # Show balloons
            st.balloons()
        else:
            self.add_activity("Analysis failed", "error")
            if hasattr(self, 'tip_container'):
                self.tip_container.error("❌ Analysis failed. Please check the error messages above.")


class StreamingResults:
    """Handle progressive display of results"""
    
    @staticmethod
    def create_preview_dashboard():
        """Create placeholder dashboard that fills in progressively"""
        placeholders = {
            'health_score': st.empty(),
            'sentiment': st.empty(),
            'burnout': st.empty(),
            'users': st.empty(),
            'trends_chart': st.empty(),
            'insights': st.empty()
        }
        return placeholders
    
    @staticmethod
    def update_preview(placeholders: Dict, data: Dict):
        """Update dashboard with partial data"""
        if 'health_score' in data:
            placeholders['health_score'].metric(
                "Team Health",
                f"{data['health_score']}/10",
                delta="Calculating..."
            )
        
        if 'avg_sentiment' in data:
            placeholders['sentiment'].metric(
                "Current Sentiment",
                f"{data['avg_sentiment']:.1f}",
                delta="Processing..."
            )
        
        if 'message_count' in data:
            placeholders['users'].metric(
                "Messages Analyzed",
                data['message_count'],
                delta=f"+{data.get('new_messages', 0)} new"
            )


def create_engaging_wait_experience():
    """Create an engaging waiting experience with multiple UI elements"""
    
    # Fun loading messages
    loading_messages = [
        "🔮 Peering into team dynamics...",
        "🎯 Targeting sentiment patterns...",
        "🌡️ Taking team temperature...",
        "🔍 Detecting emotional signals...",
        "📊 Crunching sentiment numbers...",
        "🧩 Piecing together insights...",
        "🎨 Painting the sentiment picture...",
        "🚁 Getting bird's eye view of morale..."
    ]
    
    # Animated spinner with changing messages
    placeholder = st.empty()
    for i in range(3):
        for msg in loading_messages:
            placeholder.markdown(f"<h3 style='text-align: center;'>{msg}</h3>", 
                               unsafe_allow_html=True)
            time.sleep(0.5)
            if st.session_state.get('analysis_complete', False):
                break
    
    return placeholder