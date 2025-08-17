"""
Export handler for generating reports in various formats (PDF, CSV)
"""
import pandas as pd
import plotly.graph_objects as go
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import io
import base64
import tempfile
import os
from typing import Dict, Any, Optional


class ExportHandler:
    """Handles export of analysis data to various formats"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom styles for PDF generation"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=24,
            textColor=colors.HexColor('#1f2937'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#4b5563'),
            spaceAfter=12,
            spaceBefore=12
        ))
        
        # Metric style
        self.styles.add(ParagraphStyle(
            name='Metric',
            parent=self.styles['Normal'],
            fontSize=14,
            textColor=colors.HexColor('#059669'),
            alignment=TA_CENTER
        ))
    
    def export_to_csv(self, data: Dict[str, Any]) -> bytes:
        """Export analysis data to CSV format"""
        # Create multiple CSV sheets in a zip file
        import zipfile
        
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            # Export messages data
            if 'messages' in data and not data['messages'].empty:
                messages_csv = data['messages'].to_csv(index=False)
                zip_file.writestr('messages.csv', messages_csv)
            
            # Export daily trends
            if 'trends' in data and 'daily_stats' in data['trends']:
                if not data['trends']['daily_stats'].empty:
                    trends_csv = data['trends']['daily_stats'].to_csv(index=False)
                    zip_file.writestr('daily_trends.csv', trends_csv)
            
            # Export team metrics
            if 'trends' in data and 'team_trends' in data['trends']:
                team_df = pd.DataFrame(data['trends']['team_trends'])
                team_csv = team_df.to_csv(index=False)
                zip_file.writestr('team_metrics.csv', team_csv)
            
            # Export insights as JSON
            if 'insights' in data:
                import json
                insights_json = json.dumps(data['insights'], indent=2)
                zip_file.writestr('insights.json', insights_json)
        
        zip_buffer.seek(0)
        return zip_buffer.read()
    
    def export_to_pdf(self, data: Dict[str, Any], include_charts: bool = True) -> bytes:
        """Export analysis to PDF report"""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                              rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=18)
        
        # Container for the 'Flowable' objects
        elements = []
        
        # Title
        title = Paragraph("Employee Engagement Pulse Report", self.styles['CustomTitle'])
        elements.append(title)
        
        # Date
        date_text = Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", 
                            self.styles['Normal'])
        elements.append(date_text)
        elements.append(Spacer(1, 0.5*inch))
        
        # Executive Summary
        elements.append(Paragraph("Executive Summary", self.styles['CustomSubtitle']))
        
        if 'stats' in data:
            stats = data['stats']
            summary_data = [
                ["Metric", "Value"],
                ["Total Messages Analyzed", str(stats.get('total_messages', 0))],
                ["Unique Team Members", str(stats.get('unique_users', 0))],
                ["Channels Monitored", str(stats.get('channels_analyzed', 0))],
                ["Analysis Period", f"{stats.get('date_range', {}).get('start', 'N/A')[:10]} to {stats.get('date_range', {}).get('end', 'N/A')[:10]}"]
            ]
            
            summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(summary_table)
        
        elements.append(Spacer(1, 0.3*inch))
        
        # Team Health Metrics
        elements.append(Paragraph("Team Health Metrics", self.styles['CustomSubtitle']))
        
        if 'messages' in data and not data['messages'].empty:
            avg_sentiment = data['messages']['final_sentiment'].mean()
            
            if 'trends' in data:
                burnout_risk = data['trends'].get('burnout_analysis', {}).get('risk_level', 'low')
                health_score = data['trends'].get('overall_health', {}).get('score', 0)
            else:
                burnout_risk = 'low'
                health_score = avg_sentiment
            
            health_data = [
                ["Metric", "Score", "Status"],
                ["Overall Sentiment", f"{avg_sentiment:.1f}/10", self._get_status_label(avg_sentiment)],
                ["Team Health Score", f"{health_score:.1f}/10", self._get_status_label(health_score)],
                ["Burnout Risk", burnout_risk.upper(), self._get_risk_label(burnout_risk)],
                ["Engagement Level", f"{min(10, (data['stats']['total_messages'] / data['stats']['unique_users']) / 5):.1f}/10", "Active"]
            ]
            
            health_table = Table(health_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
            health_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4b5563')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f3f4f6')),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(health_table)
        
        elements.append(PageBreak())
        
        # Key Insights
        elements.append(Paragraph("Key Insights & Recommendations", self.styles['CustomSubtitle']))
        
        if 'insights' in data:
            insights = data['insights']
            
            # Overall summary
            if 'overall_summary' in insights:
                summary_para = Paragraph(f"<b>Summary:</b> {insights['overall_summary']}", 
                                        self.styles['Normal'])
                elements.append(summary_para)
                elements.append(Spacer(1, 0.2*inch))
            
            # Strengths
            if insights.get('communication_health', {}).get('strengths'):
                elements.append(Paragraph("<b>Team Strengths:</b>", self.styles['Normal']))
                for strength in insights['communication_health']['strengths']:
                    elements.append(Paragraph(f"• {strength}", self.styles['Normal']))
                elements.append(Spacer(1, 0.2*inch))
            
            # Concerns
            if insights.get('communication_health', {}).get('concerns'):
                elements.append(Paragraph("<b>Areas of Concern:</b>", self.styles['Normal']))
                for concern in insights['communication_health']['concerns']:
                    elements.append(Paragraph(f"• {concern}", self.styles['Normal']))
                elements.append(Spacer(1, 0.2*inch))
            
            # Recommendations
            if 'recommendations' in insights:
                elements.append(Paragraph("<b>Recommended Actions:</b>", self.styles['Normal']))
                for idx, rec in enumerate(insights['recommendations'][:5], 1):
                    priority = rec.get('priority', 'medium').upper()
                    action = rec.get('action', 'Action needed')
                    timeline = rec.get('timeline', 'ASAP')
                    elements.append(Paragraph(
                        f"{idx}. [{priority}] {action} - Timeline: {timeline}", 
                        self.styles['Normal']
                    ))
                elements.append(Spacer(1, 0.3*inch))
        
        # Team Member Analysis
        if 'messages' in data and not data['messages'].empty:
            elements.append(PageBreak())
            elements.append(Paragraph("Team Member Analysis", self.styles['CustomSubtitle']))
            
            user_stats = data['messages'].groupby('user_name').agg({
                'final_sentiment': 'mean',
                'message_id': 'count'
            }).reset_index()
            user_stats.columns = ['Name', 'Avg Sentiment', 'Messages']
            user_stats = user_stats.sort_values('Avg Sentiment')
            
            # Top 10 team members
            user_data = [["Team Member", "Sentiment Score", "Activity Level", "Status"]]
            for _, user in user_stats.head(10).iterrows():
                status = "🔴 At Risk" if user['Avg Sentiment'] < 4 else "🟡 Monitor" if user['Avg Sentiment'] < 6 else "🟢 Healthy"
                user_data.append([
                    user['Name'],
                    f"{user['Avg Sentiment']:.1f}/10",
                    f"{user['Messages']} messages",
                    status
                ])
            
            user_table = Table(user_data, colWidths=[2*inch, 1.5*inch, 1.5*inch, 1.5*inch])
            user_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#374151')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f9fafb')),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey)
            ]))
            elements.append(user_table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        return buffer.read()
    
    def _get_status_label(self, score: float) -> str:
        """Get status label based on score"""
        if score >= 7:
            return "Excellent"
        elif score >= 5:
            return "Good"
        elif score >= 3:
            return "Fair"
        else:
            return "Poor"
    
    def _get_risk_label(self, risk: str) -> str:
        """Get risk label with color indicator"""
        risk_map = {
            'low': '🟢 Low',
            'medium': '🟡 Medium',
            'high': '🔴 High'
        }
        return risk_map.get(risk.lower(), risk)
    
    def generate_chart_image(self, fig: go.Figure) -> str:
        """Convert Plotly figure to base64 image for PDF embedding"""
        import kaleido
        img_bytes = fig.to_image(format="png", width=600, height=400)
        img_base64 = base64.b64encode(img_bytes).decode()
        return img_base64