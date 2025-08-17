"""3D Visualizations for Codebase Time Machine"""

import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import streamlit as st

class Visualizations3D:
    """Create stunning 3D visualizations"""
    
    @staticmethod
    def create_3d_contribution_graph(commits):
        """Create an enhanced 3D scatter plot of contributions over time"""
        
        # Process commit data with author statistics
        data = []
        author_stats = {}
        
        for commit in commits:
            if commit.date:
                hour = commit.date.hour
                day = commit.date.weekday()
                week = commit.date.isocalendar()[1]
                
                # Track author statistics
                if commit.author not in author_stats:
                    author_stats[commit.author] = {
                        'commits': 0,
                        'additions': 0,
                        'deletions': 0
                    }
                
                author_stats[commit.author]['commits'] += 1
                author_stats[commit.author]['additions'] += commit.additions or 0
                author_stats[commit.author]['deletions'] += commit.deletions or 0
                
                data.append({
                    'hour': hour,
                    'day': day,
                    'week': week,
                    'author': commit.author,
                    'message': commit.message[:80] if commit.message else '',
                    'files': len(commit.files_changed) if commit.files_changed else 1,
                    'additions': commit.additions or 0,
                    'deletions': commit.deletions or 0,
                    'date': commit.date.strftime('%Y-%m-%d %H:%M')
                })
        
        if not data:
            return None
        
        df = pd.DataFrame(data)
        
        # Create author color mapping
        unique_authors = df['author'].unique()
        author_colors = {author: i for i, author in enumerate(unique_authors)}
        df['author_color'] = df['author'].map(author_colors)
        
        # Calculate bubble sizes based on impact (additions + deletions)
        df['impact'] = df['additions'] + df['deletions']
        df['bubble_size'] = 5 + np.log1p(df['impact']) * 3
        
        # Create hover text with more details
        hover_texts = []
        for _, row in df.iterrows():
            hover_text = (
                f"<b>{row['author'].split('@')[0] if '@' in row['author'] else row['author']}</b><br>"
                f"Date: {row['date']}<br>"
                f"Message: {row['message']}<br>"
                f"Files: {row['files']}<br>"
                f"Additions: +{row['additions']}<br>"
                f"Deletions: -{row['deletions']}"
            )
            hover_texts.append(hover_text)
        
        # Create day labels
        day_labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        
        # Create 3D scatter plot with enhanced visuals
        fig = go.Figure(data=[go.Scatter3d(
            x=df['week'],
            y=df['day'],
            z=df['hour'],
            mode='markers',
            marker=dict(
                size=df['bubble_size'],
                color=df['author_color'],
                colorscale='Rainbow',
                showscale=True,
                colorbar=dict(
                    title="Author<br>ID",
                    thickness=15,
                    len=0.7,
                    x=1.02
                ),
                opacity=0.7,
                line=dict(width=1, color='rgba(255, 255, 255, 0.5)'),
                sizemode='diameter',
                sizeref=1
            ),
            text=hover_texts,
            hoverinfo='text',
            hovertemplate='%{text}<extra></extra>'
        )])
        
        # Add statistical overlay (average commit time)
        avg_hour = df['hour'].mean()
        avg_day = df['day'].mean()
        avg_week = df['week'].mean()
        
        # Add average point
        fig.add_trace(go.Scatter3d(
            x=[avg_week],
            y=[avg_day],
            z=[avg_hour],
            mode='markers',
            marker=dict(
                size=15,
                color='gold',
                symbol='diamond',
                line=dict(width=2, color='white')
            ),
            name='Average',
            text='Average Commit Time',
            hoverinfo='text',
            showlegend=True
        ))
        
        fig.update_layout(
            title=dict(
                text="<b>3D Contribution Timeline</b><br><sub>Bubble size: code impact | Color: author | Diamond: average time</sub>",
                font=dict(size=16)
            ),
            scene=dict(
                xaxis=dict(
                    title='<b>Week of Year</b>',
                    titlefont=dict(size=12),
                    backgroundcolor="rgba(0, 0, 0, 0)",
                    gridcolor="rgba(255, 255, 255, 0.1)",
                    showspikes=False
                ),
                yaxis=dict(
                    title='<b>Day of Week</b>',
                    titlefont=dict(size=12),
                    backgroundcolor="rgba(0, 0, 0, 0)",
                    gridcolor="rgba(255, 255, 255, 0.1)",
                    showspikes=False,
                    ticktext=day_labels,
                    tickvals=list(range(7))
                ),
                zaxis=dict(
                    title='<b>Hour of Day</b>',
                    titlefont=dict(size=12),
                    backgroundcolor="rgba(0, 0, 0, 0)",
                    gridcolor="rgba(255, 255, 255, 0.1)",
                    showspikes=False,
                    range=[0, 23]
                ),
                bgcolor='rgba(0,0,0,0)',
                camera=dict(
                    eye=dict(x=1.5, y=1.5, z=1.3),
                    center=dict(x=0, y=0, z=0)
                )
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#e0e0e0'),
            height=700,
            margin=dict(l=0, r=0, t=50, b=0),
            showlegend=True,
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01,
                bgcolor="rgba(0, 0, 0, 0.5)",
                bordercolor="rgba(255, 255, 255, 0.2)",
                borderwidth=1
            )
        )
        
        return fig
    
    @staticmethod
    def create_code_evolution_surface(commits):
        """Create a 3D surface plot showing code evolution"""
        
        # Group commits by date and calculate cumulative metrics
        daily_stats = {}
        cumulative_lines = 0
        hourly_activity = np.zeros(24)  # Track activity by hour
        
        for commit in sorted(commits, key=lambda x: x.date if x.date else datetime.min):
            if commit.date:
                date_key = commit.date.date()
                hour = commit.date.hour
                hourly_activity[hour] += 1
                
                if date_key not in daily_stats:
                    daily_stats[date_key] = {
                        'commits': 0,
                        'additions': 0,
                        'deletions': 0,
                        'cumulative': cumulative_lines,
                        'hourly_commits': np.zeros(24)
                    }
                
                daily_stats[date_key]['commits'] += 1
                daily_stats[date_key]['hourly_commits'][hour] += 1
                daily_stats[date_key]['additions'] += commit.additions or 0
                daily_stats[date_key]['deletions'] += commit.deletions or 0
                cumulative_lines += (commit.additions or 0) - (commit.deletions or 0)
                daily_stats[date_key]['cumulative'] = cumulative_lines
        
        if not daily_stats:
            return None
        
        # Normalize hourly activity for better visualization
        if hourly_activity.max() > 0:
            hourly_activity = hourly_activity / hourly_activity.max()
        
        # Create grid for surface plot with smoother interpolation
        dates = sorted(daily_stats.keys())
        date_range = pd.date_range(start=dates[0], end=dates[-1], freq='D')
        
        # Create matrix for surface with more realistic patterns
        z_data = []
        prev_cumulative = 0
        
        for i, date in enumerate(date_range):
            row = []
            if date.date() in daily_stats:
                stats = daily_stats[date.date()]
                base_value = stats['cumulative']
                
                # Create realistic hourly pattern based on actual commit times
                for hour in range(24):
                    # Use actual hourly commits if available, otherwise use global pattern
                    if stats['hourly_commits'][hour] > 0:
                        # Actual activity at this hour
                        variation = stats['hourly_commits'][hour] * 50
                    else:
                        # Use global hourly pattern with some randomness
                        variation = hourly_activity[hour] * stats['commits'] * 20
                    
                    # Add smooth transitions
                    smoothed_value = base_value + variation * (1 + 0.1 * np.sin(hour * np.pi / 12))
                    row.append(smoothed_value)
                
                prev_cumulative = base_value
            else:
                # Interpolate for missing dates with smooth transition
                for hour in range(24):
                    # Create smooth interpolation with slight daily variation
                    interpolated = prev_cumulative * (1 + 0.01 * np.sin(hour * np.pi / 12))
                    row.append(interpolated)
            
            z_data.append(row)
        
        # Apply gaussian smoothing for better visual effect
        from scipy.ndimage import gaussian_filter
        z_data = gaussian_filter(z_data, sigma=0.5)
        
        # Create surface plot with enhanced visuals
        fig = go.Figure(data=[go.Surface(
            z=z_data,
            x=list(range(24)),
            y=list(range(len(date_range))),
            colorscale='Plasma',  # More vibrant color scheme
            showscale=True,
            colorbar=dict(
                title="Lines<br>of Code",
                thickness=15,
                len=0.7,
                x=1.02
            ),
            contours=dict(
                z=dict(
                    show=True,
                    usecolormap=True,
                    highlightcolor="cyan",
                    project=dict(z=True),
                    start=min(map(min, z_data)),
                    end=max(map(max, z_data)),
                    size=(max(map(max, z_data)) - min(map(min, z_data))) / 10
                ),
                x=dict(
                    show=True,
                    usecolormap=False,
                    color="white",
                    width=1,
                    highlight=False,
                    project=dict(x=True)
                ),
                y=dict(
                    show=True,
                    usecolormap=False,
                    color="white",
                    width=1,
                    highlight=False,
                    project=dict(y=True)
                )
            ),
            lighting=dict(
                ambient=0.4,
                diffuse=0.5,
                specular=0.2,
                roughness=0.5,
                fresnel=0.2
            ),
            lightposition=dict(
                x=-100,
                y=100,
                z=50
            )
        )])
        
        # Add date labels for better context
        date_labels = []
        for i in range(0, len(date_range), max(1, len(date_range)//10)):
            date_labels.append(date_range[i].strftime('%b %d'))
        
        fig.update_layout(
            title=dict(
                text="<b>Code Evolution Surface</b><br><sub>Visualizing code growth patterns over time and daily activity</sub>",
                font=dict(size=16)
            ),
            scene=dict(
                xaxis=dict(
                    title='<b>Hour of Day</b>',
                    titlefont=dict(size=12),
                    backgroundcolor="rgba(0, 0, 0, 0)",
                    gridcolor="rgba(255, 255, 255, 0.1)",
                    showspikes=False,
                    range=[0, 23],
                    dtick=3
                ),
                yaxis=dict(
                    title='<b>Days Since Start</b>',
                    titlefont=dict(size=12),
                    backgroundcolor="rgba(0, 0, 0, 0)",
                    gridcolor="rgba(255, 255, 255, 0.1)",
                    showspikes=False
                ),
                zaxis=dict(
                    title='<b>Lines of Code</b>',
                    titlefont=dict(size=12),
                    backgroundcolor="rgba(0, 0, 0, 0)",
                    gridcolor="rgba(255, 255, 255, 0.1)",
                    showspikes=False
                ),
                bgcolor='rgba(0,0,0,0)',
                camera=dict(
                    eye=dict(x=1.87, y=0.88, z=1.5),
                    center=dict(x=0, y=0, z=-0.1)
                ),
                aspectmode='manual',
                aspectratio=dict(x=1, y=2, z=0.8)
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#e0e0e0'),
            height=700,
            margin=dict(l=0, r=0, t=50, b=0)
        )
        
        return fig
    
    @staticmethod
    def create_contributor_network_3d(commits):
        """Create a 3D network graph of contributor collaborations"""
        
        # Build collaboration network and count commits per author
        collaborations = {}
        file_contributors = {}
        author_commits = {}
        author_stats = {}
        
        for commit in commits:
            # Count commits per author
            author_commits[commit.author] = author_commits.get(commit.author, 0) + 1
            
            # Track stats per author
            if commit.author not in author_stats:
                author_stats[commit.author] = {
                    'commits': 0,
                    'additions': 0,
                    'deletions': 0,
                    'files': set()
                }
            
            author_stats[commit.author]['commits'] += 1
            author_stats[commit.author]['additions'] += commit.additions or 0
            author_stats[commit.author]['deletions'] += commit.deletions or 0
            
            if commit.files_changed:
                for file in commit.files_changed:
                    if file not in file_contributors:
                        file_contributors[file] = set()
                    file_contributors[file].add(commit.author)
                    author_stats[commit.author]['files'].add(file)
        
        # Create edges between contributors who worked on same files
        contributors = set()
        edges = []
        
        for file, authors in file_contributors.items():
            contributors.update(authors)
            author_list = list(authors)
            for i in range(len(author_list)):
                for j in range(i + 1, len(author_list)):
                    edge = tuple(sorted([author_list[i], author_list[j]]))
                    edges.append(edge)
        
        # Count edge frequencies
        edge_counts = {}
        for edge in edges:
            edge_counts[edge] = edge_counts.get(edge, 0) + 1
        
        # Create 3D positions for nodes (contributors)
        contributor_list = list(contributors)
        n = len(contributor_list)
        
        if n == 0:
            return None
        
        # Use force-directed layout for better visualization
        # Position high-contributors in center, others around
        positions = {}
        
        # Sort contributors by commit count
        sorted_contributors = sorted(contributor_list, 
                                   key=lambda x: author_commits.get(x, 0), 
                                   reverse=True)
        
        # Create spiral layout with most active contributors in center
        for idx, contributor in enumerate(sorted_contributors):
            if idx == 0:
                # Center position for top contributor
                positions[contributor] = (0, 0, 0)
            else:
                # Spiral outward for others
                angle = idx * 0.5
                radius = np.sqrt(idx) * 0.3
                height = (idx % 5 - 2) * 0.2  # Vary height
                
                x = radius * np.cos(angle)
                y = radius * np.sin(angle)
                z = height
                positions[contributor] = (x, y, z)
        
        # Create traces for edges with gradient colors
        edge_trace = []
        max_count = max(edge_counts.values()) if edge_counts else 1
        
        for edge, count in edge_counts.items():
            if count > 1:  # Show more collaborations
                x0, y0, z0 = positions[edge[0]]
                x1, y1, z1 = positions[edge[1]]
                
                # Color intensity based on collaboration frequency
                intensity = count / max_count
                color = f'rgba({int(0 + 255*intensity)}, {int(212*(1-intensity))}, {int(255*(1-intensity))}, {0.2 + 0.6*intensity})'
                
                edge_trace.append(go.Scatter3d(
                    x=[x0, x1, None],
                    y=[y0, y1, None],
                    z=[z0, z1, None],
                    mode='lines',
                    line=dict(color=color, width=1 + count),
                    hoverinfo='none',
                    showlegend=False
                ))
        
        # Create node sizes and colors based on contribution
        node_sizes = []
        node_colors = []
        hover_texts = []
        
        for contributor in contributor_list:
            commits = author_commits.get(contributor, 0)
            stats = author_stats.get(contributor, {})
            
            # Size based on number of commits (log scale for better visualization)
            size = 5 + np.log1p(commits) * 5
            node_sizes.append(size)
            
            # Color based on additions (impact)
            node_colors.append(stats.get('additions', 0))
            
            # Detailed hover text
            hover_text = (
                f"<b>{contributor}</b><br>"
                f"Commits: {commits}<br>"
                f"Additions: {stats.get('additions', 0):,}<br>"
                f"Deletions: {stats.get('deletions', 0):,}<br>"
                f"Files touched: {len(stats.get('files', []))}"
            )
            hover_texts.append(hover_text)
        
        # Create trace for nodes with enhanced visuals
        node_trace = go.Scatter3d(
            x=[pos[0] for pos in positions.values()],
            y=[pos[1] for pos in positions.values()],
            z=[pos[2] for pos in positions.values()],
            mode='markers+text',
            marker=dict(
                size=node_sizes,
                color=node_colors,
                colorscale='Plasma',
                showscale=True,
                colorbar=dict(
                    title="Code<br>Additions",
                    thickness=15,
                    len=0.7,
                    x=1.02
                ),
                line=dict(color='white', width=1),
                opacity=0.9
            ),
            text=[c.split('@')[0] if '@' in c else c for c in contributor_list],  # Clean names
            textposition="top center",
            textfont=dict(size=9, color='#ffffff', family='Arial Black'),
            hovertext=hover_texts,
            hoverinfo='text',
            hovertemplate='%{hovertext}<extra></extra>'
        )
        
        # Combine all traces
        data = edge_trace + [node_trace]
        
        fig = go.Figure(data=data)
        
        fig.update_layout(
            title=dict(
                text="<b>3D Contributor Collaboration Network</b><br><sub>Node size: commits | Color: code additions | Edges: shared files</sub>",
                font=dict(size=16)
            ),
            showlegend=False,
            scene=dict(
                xaxis=dict(
                    showgrid=False, 
                    showticklabels=False, 
                    title='',
                    showspikes=False,
                    showbackground=False
                ),
                yaxis=dict(
                    showgrid=False, 
                    showticklabels=False, 
                    title='',
                    showspikes=False,
                    showbackground=False
                ),
                zaxis=dict(
                    showgrid=False, 
                    showticklabels=False, 
                    title='',
                    showspikes=False,
                    showbackground=False
                ),
                bgcolor='rgba(0,0,0,0)',
                camera=dict(
                    eye=dict(x=1.5, y=1.5, z=1.2),
                    center=dict(x=0, y=0, z=0)
                )
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#e0e0e0'),
            height=700,
            margin=dict(l=0, r=0, t=50, b=0)
        )
        
        return fig
    
    @staticmethod
    def show_3d_visualizations(commits):
        """Display all 3D visualizations in Streamlit with enhanced UI"""
        
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(138, 43, 226, 0.1) 100%);
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        ">
            <h2 style="margin: 0; color: #00d4ff;">🎭 3D Visualizations</h2>
            <p style="margin: 5px 0 0 0; color: #a0a0a0; font-size: 14px;">
                Interactive 3D views of your codebase evolution • Drag to rotate • Scroll to zoom • Click legend to filter
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        tab1, tab2, tab3 = st.tabs(["📊 Contribution Timeline", "🌊 Evolution Surface", "🕸️ Collaboration Network"])
        
        with tab1:
            col1, col2 = st.columns([3, 1])
            with col1:
                with st.spinner("Generating 3D timeline..."):
                    fig = Visualizations3D.create_3d_contribution_graph(commits)
                if fig:
                    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': True})
                else:
                    st.warning("Not enough data for 3D visualization")
            
            with col2:
                st.markdown("""
                <div style="
                    background: rgba(0, 0, 0, 0.3);
                    border-radius: 10px;
                    padding: 15px;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                ">
                    <h4 style="color: #00d4ff; margin-top: 0;">📊 Timeline Guide</h4>
                    <ul style="color: #a0a0a0; font-size: 12px; padding-left: 20px;">
                        <li><b>X-axis:</b> Week of year</li>
                        <li><b>Y-axis:</b> Day of week</li>
                        <li><b>Z-axis:</b> Hour of day</li>
                        <li><b>Size:</b> Code impact</li>
                        <li><b>Color:</b> Different authors</li>
                        <li><b>Gold diamond:</b> Average time</li>
                    </ul>
                    <p style="color: #666; font-size: 11px; margin-top: 10px;">
                        💡 Hover over points for details
                    </p>
                </div>
                """, unsafe_allow_html=True)
        
        with tab2:
            col1, col2 = st.columns([3, 1])
            with col1:
                with st.spinner("Rendering evolution surface..."):
                    fig = Visualizations3D.create_code_evolution_surface(commits)
                if fig:
                    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': True})
                else:
                    st.warning("Not enough data for surface plot")
            
            with col2:
                st.markdown("""
                <div style="
                    background: rgba(0, 0, 0, 0.3);
                    border-radius: 10px;
                    padding: 15px;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                ">
                    <h4 style="color: #00d4ff; margin-top: 0;">🌊 Surface Guide</h4>
                    <ul style="color: #a0a0a0; font-size: 12px; padding-left: 20px;">
                        <li><b>Height:</b> Lines of code</li>
                        <li><b>Color:</b> Code density</li>
                        <li><b>Contours:</b> Growth levels</li>
                        <li><b>Pattern:</b> Daily activity</li>
                    </ul>
                    <p style="color: #666; font-size: 11px; margin-top: 10px;">
                        💡 Peaks show high activity periods
                    </p>
                </div>
                """, unsafe_allow_html=True)
        
        with tab3:
            col1, col2 = st.columns([3, 1])
            with col1:
                with st.spinner("Building collaboration network..."):
                    fig = Visualizations3D.create_contributor_network_3d(commits)
                if fig:
                    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': True})
                else:
                    st.warning("Not enough collaboration data")
            
            with col2:
                st.markdown("""
                <div style="
                    background: rgba(0, 0, 0, 0.3);
                    border-radius: 10px;
                    padding: 15px;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                ">
                    <h4 style="color: #00d4ff; margin-top: 0;">🕸️ Network Guide</h4>
                    <ul style="color: #a0a0a0; font-size: 12px; padding-left: 20px;">
                        <li><b>Node size:</b> Commit count</li>
                        <li><b>Node color:</b> Code additions</li>
                        <li><b>Edge width:</b> Collaboration frequency</li>
                        <li><b>Edge color:</b> Intensity of collaboration</li>
                        <li><b>Layout:</b> Central = most active</li>
                    </ul>
                    <p style="color: #666; font-size: 11px; margin-top: 10px;">
                        💡 Lines connect file co-authors
                    </p>
                </div>
                """, unsafe_allow_html=True)