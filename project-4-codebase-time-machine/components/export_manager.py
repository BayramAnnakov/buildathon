"""Export Manager for Codebase Time Machine"""

import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import json
import base64
from io import BytesIO
import streamlit as st
import sys
import os

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'backend'))
from models import Commit, Insight, Query

class ExportManager:
    """Handle exports to various formats"""
    
    @staticmethod
    def export_to_csv(data, filename="export.csv"):
        """Export data to CSV"""
        df = pd.DataFrame(data)
        csv = df.to_csv(index=False)
        b64 = base64.b64encode(csv.encode()).decode()
        href = f'<a href="data:file/csv;base64,{b64}" download="{filename}">📥 Download CSV</a>'
        return href
    
    @staticmethod
    def export_to_json(data, filename="export.json"):
        """Export data to JSON"""
        json_str = json.dumps(data, indent=2, default=str)
        b64 = base64.b64encode(json_str.encode()).decode()
        href = f'<a href="data:file/json;base64,{b64}" download="{filename}">📥 Download JSON</a>'
        return href
    
    @staticmethod
    def create_report_html(repo_name, stats, insights, queries):
        """Create an HTML report"""
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Codebase Time Machine Report - {repo_name}</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 40px;
                }}
                .container {{
                    max-width: 1200px;
                    margin: 0 auto;
                    background: rgba(255, 255, 255, 0.1);
                    backdrop-filter: blur(10px);
                    border-radius: 20px;
                    padding: 40px;
                }}
                h1 {{
                    background: linear-gradient(90deg, #00d4ff, #0066ff);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    font-size: 3rem;
                    text-align: center;
                }}
                .metric {{
                    display: inline-block;
                    background: rgba(255, 255, 255, 0.1);
                    padding: 20px;
                    border-radius: 10px;
                    margin: 10px;
                    text-align: center;
                }}
                .metric-value {{
                    font-size: 2rem;
                    font-weight: bold;
                    color: #00d4ff;
                }}
                .metric-label {{
                    font-size: 0.9rem;
                    opacity: 0.8;
                }}
                .section {{
                    margin: 40px 0;
                }}
                .insight {{
                    background: rgba(0, 212, 255, 0.1);
                    border-left: 3px solid #00d4ff;
                    padding: 15px;
                    margin: 15px 0;
                    border-radius: 5px;
                }}
                .query {{
                    background: rgba(255, 255, 255, 0.05);
                    padding: 15px;
                    margin: 15px 0;
                    border-radius: 5px;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 40px;
                    opacity: 0.7;
                    font-size: 0.9rem;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🕐 Codebase Time Machine Report</h1>
                <h2>{repo_name}</h2>
                <p style="text-align: center; opacity: 0.8;">Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
                
                <div class="section">
                    <h3>📊 Repository Statistics</h3>
                    <div style="text-align: center;">
                        <div class="metric">
                            <div class="metric-value">{stats.get('total_commits', 0)}</div>
                            <div class="metric-label">Total Commits</div>
                        </div>
                        <div class="metric">
                            <div class="metric-value">{stats.get('total_contributors', 0)}</div>
                            <div class="metric-label">Contributors</div>
                        </div>
                        <div class="metric">
                            <div class="metric-value">{stats.get('total_files', 0)}</div>
                            <div class="metric-label">Files Analyzed</div>
                        </div>
                        <div class="metric">
                            <div class="metric-value">{stats.get('ai_analyzed', 0)}</div>
                            <div class="metric-label">AI Analyzed</div>
                        </div>
                    </div>
                </div>
                
                <div class="section">
                    <h3>💡 Key Insights</h3>
                    {''.join([f'<div class="insight"><h4>{i.get("title", "")}</h4><p>{i.get("description", "")}</p></div>' for i in insights[:5]])}
                </div>
                
                <div class="section">
                    <h3>❓ Recent Queries</h3>
                    {''.join([f'<div class="query"><strong>{q.get("question", "")}</strong><p>{q.get("answer", "")[:500]}...</p></div>' for q in queries[:5]])}
                </div>
                
                <div class="footer">
                    <p>Generated by Codebase Time Machine | Powered by AI</p>
                    <p>Navigate through time, understand evolution</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html_template
    
    @staticmethod
    def export_report_to_html(repo_name, stats, insights, queries, filename="report.html"):
        """Export complete report as HTML"""
        html = ExportManager.create_report_html(repo_name, stats, insights, queries)
        b64 = base64.b64encode(html.encode()).decode()
        href = f'<a href="data:text/html;base64,{b64}" download="{filename}">📥 Download HTML Report</a>'
        return href
    
    @staticmethod
    def show_export_options(repo, db_session):
        """Show export options in Streamlit"""
        st.markdown("### 📤 Export Options")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📊 Export Commits CSV", use_container_width=True):
                commits = db_session.query(Commit).filter(Commit.repository_id == repo.id).all()
                data = [{
                    "hash": c.hash[:8],
                    "date": c.date.strftime("%Y-%m-%d %H:%M") if c.date else "",
                    "author": c.author,
                    "message": c.message[:100],
                    "files_changed": len(c.files_changed) if c.files_changed else 0
                } for c in commits]
                
                csv_link = ExportManager.export_to_csv(data, f"{repo.name}_commits.csv")
                st.markdown(csv_link, unsafe_allow_html=True)
        
        with col2:
            if st.button("💡 Export Insights JSON", use_container_width=True):
                insights = db_session.query(Insight).filter(Insight.repository_id == repo.id).all()
                data = [{
                    "type": i.type,
                    "title": i.title,
                    "description": i.description,
                    "created_at": i.created_at.isoformat() if i.created_at else ""
                } for i in insights]
                
                json_link = ExportManager.export_to_json(data, f"{repo.name}_insights.json")
                st.markdown(json_link, unsafe_allow_html=True)
        
        with col3:
            if st.button("📑 Generate Full Report", use_container_width=True):
                # Gather all data
                stats = {
                    "total_commits": repo.total_commits,
                    "total_contributors": repo.total_contributors,
                    "total_files": db_session.query(Commit).filter(Commit.repository_id == repo.id).count(),
                    "ai_analyzed": db_session.query(Commit).filter(
                        Commit.repository_id == repo.id,
                        Commit.semantic_summary.isnot(None)
                    ).count()
                }
                
                insights = [{
                    "title": i.title,
                    "description": i.description
                } for i in db_session.query(Insight).filter(Insight.repository_id == repo.id).limit(5).all()]
                
                queries = [{
                    "question": q.question,
                    "answer": q.answer
                } for q in db_session.query(Query).filter(Query.repository_id == repo.id).limit(5).all()]
                
                html_link = ExportManager.export_report_to_html(
                    repo.name, stats, insights, queries,
                    f"{repo.name}_report_{datetime.now().strftime('%Y%m%d')}.html"
                )
                st.markdown(html_link, unsafe_allow_html=True)
                st.success("✅ Report generated successfully!")