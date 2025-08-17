import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
import streamlit as st
import time
from datetime import datetime, timedelta
import random

class EmailVisualization:
    """Real-time visualization components for email clustering"""
    
    @staticmethod
    def create_animated_cluster_plot(df: pd.DataFrame, insights: List[Dict], 
                                    animation_frame: Optional[str] = None) -> go.Figure:
        """
        Create an animated scatter plot showing email clusters
        
        Args:
            df: DataFrame with emails and cluster assignments
            insights: Cluster insights from GPT analysis
            animation_frame: Column to use for animation frames
        """
        # Create color map for clusters
        colors = px.colors.qualitative.Set3
        cluster_colors = {i: colors[i % len(colors)] for i in range(len(insights))}
        
        # Create hover text
        df['hover_text'] = df.apply(
            lambda row: f"<b>{row['subject'][:50]}...</b><br>" +
                       f"From: {row['sender_name']}<br>" +
                       f"Date: {row['date'].strftime('%Y-%m-%d %H:%M') if pd.notna(row['date']) else 'Unknown'}<br>" +
                       f"Cluster: {insights[row['cluster']]['theme'] if row['cluster'] < len(insights) else 'Unknown'}",
            axis=1
        )
        
        # Create figure
        fig = go.Figure()
        
        # Add traces for each cluster
        for cluster_id, insight in enumerate(insights):
            cluster_df = df[df['cluster'] == cluster_id]
            
            fig.add_trace(go.Scatter(
                x=cluster_df['x'],
                y=cluster_df['y'],
                mode='markers',
                name=f"{insight.get('emoji', '📧')} {insight['theme']}",
                marker=dict(
                    size=8,
                    color=cluster_colors[cluster_id],
                    line=dict(width=0.5, color='white'),
                    opacity=0.8
                ),
                text=cluster_df['hover_text'],
                hovertemplate='%{text}<extra></extra>',
                hoverlabel=dict(bgcolor=cluster_colors[cluster_id])
            ))
        
        # Add cluster centers with labels
        for insight in insights:
            if 'center_x' in insight and 'center_y' in insight:
                fig.add_annotation(
                    x=insight['center_x'],
                    y=insight['center_y'],
                    text=f"{insight.get('emoji', '📧')}<br>{insight['theme']}",
                    showarrow=False,
                    font=dict(size=12, color='black'),
                    bgcolor='rgba(255,255,255,0.8)',
                    bordercolor=cluster_colors[insight['cluster_id']],
                    borderwidth=2,
                    borderpad=4,
                    opacity=0.9
                )
        
        # Update layout for better appearance
        fig.update_layout(
            title={
                'text': '🎯 Email Cluster Visualization',
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20}
            },
            xaxis=dict(
                showgrid=False,
                showticklabels=False,
                zeroline=False,
                title=''
            ),
            yaxis=dict(
                showgrid=False,
                showticklabels=False,
                zeroline=False,
                title=''
            ),
            plot_bgcolor='rgba(240,240,240,0.5)',
            paper_bgcolor='white',
            height=600,
            hovermode='closest',
            showlegend=True,
            legend=dict(
                orientation="v",
                yanchor="top",
                y=1,
                xanchor="left",
                x=1.02,
                bgcolor='rgba(255,255,255,0.9)',
                bordercolor='gray',
                borderwidth=1
            )
        )
        
        return fig
    
    @staticmethod
    def create_live_progress_chart(progress_data: List[Dict]) -> go.Figure:
        """
        Create a live updating progress chart
        
        Args:
            progress_data: List of progress updates with timestamps and values
        """
        if not progress_data:
            progress_data = [{'time': 0, 'emails': 0, 'stage': 'Starting'}]
        
        df = pd.DataFrame(progress_data)
        
        fig = go.Figure()
        
        # Add line trace for progress
        fig.add_trace(go.Scatter(
            x=df['time'],
            y=df['emails'],
            mode='lines+markers',
            name='Emails Processed',
            line=dict(color='#4CAF50', width=3),
            marker=dict(size=8, color='#4CAF50'),
            fill='tozeroy',
            fillcolor='rgba(76, 175, 80, 0.2)'
        ))
        
        # Add markers for stage changes
        if 'stage' in df.columns:
            stage_changes = df[df['stage'].shift() != df['stage']]
            for _, row in stage_changes.iterrows():
                fig.add_annotation(
                    x=row['time'],
                    y=row['emails'],
                    text=row['stage'],
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=1,
                    arrowwidth=2,
                    arrowcolor='#FF6B6B',
                    ax=0,
                    ay=-40,
                    bgcolor='white',
                    bordercolor='#FF6B6B',
                    borderwidth=1
                )
        
        fig.update_layout(
            title='📊 Processing Progress',
            xaxis_title='Time (seconds)',
            yaxis_title='Emails Processed',
            height=300,
            showlegend=False,
            margin=dict(l=0, r=0, t=30, b=0)
        )
        
        return fig
    
    @staticmethod
    def create_cluster_donut_chart(insights: List[Dict]) -> go.Figure:
        """Create an animated donut chart showing cluster distribution"""
        
        # Prepare data
        themes = [f"{i.get('emoji', '📧')} {i['theme']}" for i in insights]
        counts = [i['email_count'] for i in insights]
        priorities = [i['priority'] for i in insights]
        
        # Color based on priority
        priority_colors = {
            'high': '#FF6B6B',
            'medium': '#FFA500',
            'low': '#4CAF50'
        }
        colors = [priority_colors.get(p, '#808080') for p in priorities]
        
        fig = go.Figure(data=[go.Pie(
            labels=themes,
            values=counts,
            hole=0.4,
            marker=dict(colors=colors, line=dict(color='white', width=2)),
            textposition='outside',
            textinfo='label+percent',
            hovertemplate='<b>%{label}</b><br>Emails: %{value}<br>%{percent}<extra></extra>'
        )])
        
        # Add center text
        total_emails = sum(counts)
        fig.add_annotation(
            text=f'<b>{total_emails}</b><br>Total Emails',
            x=0.5, y=0.5,
            font=dict(size=20),
            showarrow=False
        )
        
        fig.update_layout(
            title='📧 Email Distribution by Cluster',
            height=400,
            showlegend=False,
            margin=dict(l=0, r=0, t=40, b=0)
        )
        
        return fig
    
    @staticmethod
    def create_timeline_visualization(df: pd.DataFrame) -> go.Figure:
        """Create a timeline visualization of email arrival"""
        
        if 'date' not in df.columns or df['date'].isna().all():
            return go.Figure().add_annotation(
                text="No date information available",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )
        
        # Prepare data
        df_timeline = df[df['date'].notna()].copy()
        # Handle timezone-aware datetimes by converting to UTC
        try:
            df_timeline['hour'] = pd.to_datetime(df_timeline['date'], utc=True).dt.hour
            df_timeline['day'] = pd.to_datetime(df_timeline['date'], utc=True).dt.day_name()
        except:
            # Fallback if dates are not timezone-aware
            df_timeline['hour'] = pd.to_datetime(df_timeline['date']).dt.hour
            df_timeline['day'] = pd.to_datetime(df_timeline['date']).dt.day_name()
        
        # Create heatmap data
        heatmap_data = df_timeline.groupby(['day', 'hour']).size().reset_index(name='count')
        
        # Ensure all days and hours are represented
        days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        hours = list(range(24))
        
        # Create complete grid
        complete_data = []
        for day in days_order:
            for hour in hours:
                existing = heatmap_data[(heatmap_data['day'] == day) & (heatmap_data['hour'] == hour)]
                if not existing.empty:
                    complete_data.append(existing.iloc[0]['count'])
                else:
                    complete_data.append(0)
        
        # Reshape for heatmap
        z_data = np.array(complete_data).reshape(7, 24)
        
        fig = go.Figure(data=go.Heatmap(
            z=z_data,
            x=[f'{h:02d}:00' for h in hours],
            y=days_order,
            colorscale='Viridis',
            hovertemplate='Day: %{y}<br>Time: %{x}<br>Emails: %{z}<extra></extra>'
        ))
        
        fig.update_layout(
            title='📅 Email Activity Heatmap',
            xaxis_title='Hour of Day',
            yaxis_title='Day of Week',
            height=300
        )
        
        return fig
    
    @staticmethod
    def create_sender_network(df: pd.DataFrame, top_n: int = 10) -> go.Figure:
        """Create a network visualization of top senders"""
        
        # Get top senders
        top_senders = df['sender_email'].value_counts().head(top_n)
        
        # Create nodes
        nodes = []
        edges = []
        
        # Center node (You)
        nodes.append(dict(
            x=0.5, y=0.5,
            text='You',
            size=30,
            color='#FF6B6B'
        ))
        
        # Sender nodes arranged in circle
        angle_step = 2 * np.pi / len(top_senders)
        for i, (sender, count) in enumerate(top_senders.items()):
            angle = i * angle_step
            x = 0.5 + 0.3 * np.cos(angle)
            y = 0.5 + 0.3 * np.sin(angle)
            
            nodes.append(dict(
                x=x, y=y,
                text=sender.split('@')[0][:15] + '...',
                size=10 + np.sqrt(count) * 2,
                color='#4CAF50',
                count=count
            ))
            
            # Add edge from sender to you
            edges.append(dict(
                x0=x, y0=y,
                x1=0.5, y1=0.5,
                width=np.sqrt(count) / 2
            ))
        
        fig = go.Figure()
        
        # Add edges
        for edge in edges:
            fig.add_trace(go.Scatter(
                x=[edge['x0'], edge['x1']],
                y=[edge['y0'], edge['y1']],
                mode='lines',
                line=dict(width=edge['width'], color='rgba(150,150,150,0.5)'),
                hoverinfo='skip'
            ))
        
        # Add nodes
        for node in nodes:
            hover_text = f"{node['text']}<br>Emails: {node.get('count', 'N/A')}" if 'count' in node else node['text']
            fig.add_trace(go.Scatter(
                x=[node['x']],
                y=[node['y']],
                mode='markers+text',
                marker=dict(size=node['size'], color=node['color']),
                text=node['text'],
                textposition='top center',
                hovertext=hover_text,
                hoverinfo='text'
            ))
        
        fig.update_layout(
            title='🌐 Top Email Senders Network',
            showlegend=False,
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            height=400,
            hovermode='closest'
        )
        
        return fig
    
    @staticmethod
    def create_priority_gauge(insights: List[Dict]) -> go.Figure:
        """Create a gauge chart showing priority distribution"""
        
        high_priority = sum(1 for i in insights if i['priority'] == 'high')
        total = len(insights)
        priority_score = (high_priority / total) * 100 if total > 0 else 0
        
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=priority_score,
            title={'text': "Priority Score"},
            delta={'reference': 50},
            gauge={
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkred" if priority_score > 66 else "orange" if priority_score > 33 else "green"},
                'steps': [
                    {'range': [0, 33], 'color': "lightgreen"},
                    {'range': [33, 66], 'color': "lightyellow"},
                    {'range': [66, 100], 'color': "lightcoral"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90
                }
            }
        ))
        
        fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20))
        
        return fig
    
    @staticmethod
    def animate_email_processing(placeholder, total_emails: int, duration: float = 3.0):
        """
        Animate email processing with particle effects
        
        Args:
            placeholder: Streamlit placeholder for animation
            total_emails: Total number of emails to process
            duration: Animation duration in seconds
        """
        steps = 30
        step_duration = duration / steps
        
        for i in range(steps + 1):
            progress = i / steps
            processed = int(total_emails * progress)
            
            # Create animation frame
            fig = go.Figure()
            
            # Add particles
            n_particles = min(20, processed)
            if n_particles > 0:
                x = np.random.normal(0.5, 0.2, n_particles)
                y = np.random.normal(0.5, 0.2, n_particles)
                
                fig.add_trace(go.Scatter(
                    x=x, y=y,
                    mode='markers',
                    marker=dict(
                        size=np.random.randint(5, 15, n_particles),
                        color=np.random.choice(['#4CAF50', '#FF6B6B', '#FFA500', '#2196F3'], n_particles),
                        opacity=0.6
                    ),
                    showlegend=False
                ))
            
            # Add central progress text
            fig.add_annotation(
                text=f'<b>{processed}/{total_emails}</b><br>Emails Processed',
                x=0.5, y=0.5,
                font=dict(size=24),
                showarrow=False
            )
            
            fig.update_layout(
                xaxis=dict(range=[0, 1], showgrid=False, showticklabels=False),
                yaxis=dict(range=[0, 1], showgrid=False, showticklabels=False),
                height=200,
                margin=dict(l=0, r=0, t=0, b=0),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)'
            )
            
            placeholder.plotly_chart(fig, use_container_width=True)
            time.sleep(step_duration)
    
    @staticmethod
    def create_sparklines(df: pd.DataFrame, metric: str) -> go.Figure:
        """Create sparkline visualization for a metric"""
        
        if df.empty or metric not in df.columns:
            return go.Figure()
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            y=df[metric],
            mode='lines',
            line=dict(color='#4CAF50', width=2),
            fill='tozeroy',
            fillcolor='rgba(76, 175, 80, 0.2)',
            showlegend=False
        ))
        
        fig.update_layout(
            height=60,
            margin=dict(l=0, r=0, t=0, b=0),
            xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        
        return fig