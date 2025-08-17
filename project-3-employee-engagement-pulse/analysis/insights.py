import os
import json
from typing import Dict, List, Any
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class InsightsGenerator:
    def __init__(self, llm_provider: str = "openai"):
        self.llm_provider = llm_provider
        self._init_llm_client()
    
    def _init_llm_client(self):
        if self.llm_provider == "openai":
            import openai
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not set")
            self.client = openai.OpenAI(api_key=api_key)
        elif self.llm_provider == "anthropic":
            import anthropic
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not set")
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.llm_provider}")
    
    def generate_team_insights(self, 
                              messages_df: pd.DataFrame,
                              trends: Dict,
                              burnout_analysis: Dict) -> Dict:
        
        # Prepare context for LLM
        context = self._prepare_context(messages_df, trends, burnout_analysis)
        
        # Generate insights via LLM
        insights = self._generate_llm_insights(context)
        
        # Add data-driven insights
        insights['data_insights'] = self._generate_data_insights(messages_df, trends)
        
        # Generate actionable recommendations
        insights['recommendations'] = self._generate_recommendations(
            insights, burnout_analysis, trends
        )
        
        return insights
    
    def _prepare_context(self, messages_df: pd.DataFrame, trends: Dict, burnout_analysis: Dict) -> Dict:
        context = {
            'team_stats': {},
            'sentiment_trends': {},
            'engagement_patterns': {},
            'risk_factors': {}
        }
        
        if not messages_df.empty:
            # Team statistics
            context['team_stats'] = {
                'total_messages': len(messages_df),
                'unique_users': messages_df['user_id'].nunique(),
                'avg_sentiment': messages_df['final_sentiment'].mean(),
                'sentiment_std': messages_df['final_sentiment'].std(),
                'date_range': {
                    'start': messages_df['timestamp'].min().isoformat(),
                    'end': messages_df['timestamp'].max().isoformat()
                }
            }
            
            # Top contributors
            top_users = messages_df.groupby('user_name').agg({
                'message_id': 'count',
                'final_sentiment': 'mean'
            }).nlargest(5, 'message_id')
            context['team_stats']['top_contributors'] = top_users.to_dict('index')
            
            # Sentiment patterns
            if 'daily_stats' in trends:
                daily = trends['daily_stats']
                if not daily.empty:
                    context['sentiment_trends'] = {
                        'recent_avg': daily.tail(7)['avg_sentiment'].mean(),
                        'previous_avg': daily.head(7)['avg_sentiment'].mean() if len(daily) > 7 else None,
                        'volatility': daily['sentiment_std'].mean(),
                        'trend_direction': 'improving' if daily.tail(3)['avg_sentiment'].mean() > daily.head(3)['avg_sentiment'].mean() else 'declining'
                    }
            
            # Engagement patterns
            messages_df['hour'] = pd.to_datetime(messages_df['timestamp']).dt.hour
            peak_hours = messages_df.groupby('hour')['message_id'].count().nlargest(3)
            context['engagement_patterns'] = {
                'peak_hours': peak_hours.index.tolist(),
                'avg_messages_per_user': len(messages_df) / messages_df['user_id'].nunique(),
                'reaction_rate': messages_df['has_reactions'].mean()
            }
        
        # Risk factors
        context['risk_factors'] = burnout_analysis
        
        return context
    
    def _generate_llm_insights(self, context: Dict) -> Dict:
        prompt = f"""As an organizational psychologist and team dynamics expert, analyze this team's Slack communication data and provide insights.

Team Context:
{json.dumps(context, indent=2, default=str)}

Provide insights in these areas:
1. Team Morale Assessment: Current state and trajectory
2. Communication Health: Patterns, engagement, collaboration quality
3. Risk Indicators: Specific concerns requiring immediate attention
4. Positive Patterns: Strengths to reinforce and build upon
5. Hidden Signals: Subtle patterns that might indicate underlying issues

Format your response as JSON with these keys:
{{
    "morale_assessment": {{
        "current_state": "description",
        "trajectory": "improving/stable/declining",
        "key_factors": ["factor1", "factor2"]
    }},
    "communication_health": {{
        "assessment": "description",
        "strengths": ["strength1", "strength2"],
        "concerns": ["concern1", "concern2"]
    }},
    "immediate_concerns": ["concern1", "concern2"],
    "positive_patterns": ["pattern1", "pattern2"],
    "hidden_signals": ["signal1", "signal2"],
    "overall_summary": "2-3 sentence executive summary"
}}"""
        
        try:
            if self.llm_provider == "openai":
                response = self.client.chat.completions.create(
                    model="gpt-4.1",
                    messages=[
                        {"role": "system", "content": "You are an expert in organizational psychology and team dynamics analysis. Always return valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.4,
                    response_format={"type": "json_object"}
                )
                result = json.loads(response.choices[0].message.content)
            else:  # anthropic
                response = self.client.messages.create(
                    model="claude-3-sonnet-20240229",
                    max_tokens=2000,
                    temperature=0.4,
                    messages=[{"role": "user", "content": prompt}]
                )
                result = json.loads(response.content[0].text)
            
            return result
            
        except Exception as e:
            logger.error(f"Error generating LLM insights: {e}")
            return self._fallback_insights(context)
    
    def _generate_data_insights(self, messages_df: pd.DataFrame, trends: Dict) -> List[str]:
        insights = []
        
        if messages_df.empty:
            return insights
        
        # Sentiment insights
        avg_sentiment = messages_df['final_sentiment'].mean()
        if avg_sentiment < 4:
            insights.append(f"Team sentiment is critically low ({avg_sentiment:.1f}/10)")
        elif avg_sentiment > 7:
            insights.append(f"Team morale is high ({avg_sentiment:.1f}/10)")
        
        # Engagement insights
        messages_per_user = len(messages_df) / messages_df['user_id'].nunique()
        if messages_per_user < 5:
            insights.append("Low engagement - team members averaging < 5 messages")
        elif messages_per_user > 50:
            insights.append("High communication volume may indicate overload")
        
        # Reaction insights
        reaction_rate = messages_df['has_reactions'].mean()
        if reaction_rate < 0.1:
            insights.append("Low reaction rate suggests limited peer engagement")
        elif reaction_rate > 0.4:
            insights.append("High reaction rate indicates strong team interaction")
        
        # Time pattern insights
        messages_df['hour'] = pd.to_datetime(messages_df['timestamp']).dt.hour
        late_messages = messages_df[messages_df['hour'] >= 19]
        if len(late_messages) / len(messages_df) > 0.2:
            insights.append("20%+ messages after 7pm may indicate work-life balance issues")
        
        # Burnout insights
        if 'burnout_analysis' in trends:
            risk_level = trends['burnout_analysis'].get('risk_level', 'low')
            if risk_level == 'high':
                insights.append("HIGH BURNOUT RISK detected - immediate intervention recommended")
            elif risk_level == 'medium':
                insights.append("Moderate burnout indicators present - monitor closely")
        
        return insights
    
    def _generate_recommendations(self, insights: Dict, burnout_analysis: Dict, trends: Dict) -> List[Dict]:
        recommendations = []
        priority_levels = {'critical': 1, 'high': 2, 'medium': 3, 'low': 4}
        
        # Based on burnout risk
        risk_level = burnout_analysis.get('risk_level', 'low')
        if risk_level == 'high':
            recommendations.append({
                'priority': 'critical',
                'category': 'burnout_prevention',
                'action': 'Schedule immediate 1-on-1s with affected team members',
                'rationale': 'Multiple burnout indicators detected',
                'timeline': 'Within 24 hours'
            })
            recommendations.append({
                'priority': 'high',
                'category': 'workload',
                'action': 'Review and redistribute current workload',
                'rationale': 'Sustained low sentiment indicates overload',
                'timeline': 'This week'
            })
        
        # Based on communication patterns
        if insights.get('communication_health', {}).get('concerns'):
            for concern in insights['communication_health']['concerns'][:2]:
                recommendations.append({
                    'priority': 'medium',
                    'category': 'communication',
                    'action': f'Address: {concern}',
                    'rationale': 'Identified in communication pattern analysis',
                    'timeline': 'Next team meeting'
                })
        
        # Based on positive patterns
        if insights.get('positive_patterns'):
            recommendations.append({
                'priority': 'low',
                'category': 'recognition',
                'action': f"Recognize and reinforce: {insights['positive_patterns'][0]}",
                'rationale': 'Build on existing team strengths',
                'timeline': 'Ongoing'
            })
        
        # Based on engagement
        if 'overall_health' in trends:
            health_score = trends['overall_health'].get('score', 5)
            if health_score < 5:
                recommendations.append({
                    'priority': 'high',
                    'category': 'team_wellness',
                    'action': 'Organize team wellness activity or offsite',
                    'rationale': f'Team health score is low ({health_score}/10)',
                    'timeline': 'Within 2 weeks'
                })
        
        # Sort by priority
        recommendations.sort(key=lambda x: priority_levels.get(x['priority'], 5))
        
        return recommendations[:5]  # Return top 5 recommendations
    
    def _fallback_insights(self, context: Dict) -> Dict:
        return {
            'morale_assessment': {
                'current_state': 'Unable to generate detailed assessment',
                'trajectory': 'unknown',
                'key_factors': []
            },
            'communication_health': {
                'assessment': 'Analysis pending',
                'strengths': [],
                'concerns': []
            },
            'immediate_concerns': [],
            'positive_patterns': [],
            'hidden_signals': [],
            'overall_summary': 'Detailed analysis unavailable. Please check LLM configuration.'
        }
    
    def generate_summary_report(self, all_data: Dict) -> str:
        report = f"""
# Team Engagement Pulse Report
Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}

## Overall Health Score: {all_data.get('trends', {}).get('overall_health', {}).get('score', 'N/A')}/10
Status: {all_data.get('trends', {}).get('overall_health', {}).get('status', 'Unknown')}
Trend: {all_data.get('trends', {}).get('overall_health', {}).get('trend', 'Unknown')}

## Key Insights
{chr(10).join('- ' + insight for insight in all_data.get('insights', {}).get('data_insights', [])[:5])}

## Burnout Risk Assessment
Risk Level: {all_data.get('trends', {}).get('burnout_analysis', {}).get('risk_level', 'Unknown')}
{chr(10).join('- ' + pattern for pattern in all_data.get('trends', {}).get('burnout_analysis', {}).get('concerning_patterns', []))}

## Top Recommendations
"""
        recommendations = all_data.get('insights', {}).get('recommendations', [])
        for i, rec in enumerate(recommendations[:3], 1):
            report += f"""
### {i}. {rec.get('action', 'Action needed')}
- Priority: {rec.get('priority', 'medium').upper()}
- Category: {rec.get('category', 'general')}
- Timeline: {rec.get('timeline', 'As soon as possible')}
- Rationale: {rec.get('rationale', 'Based on team analysis')}
"""
        
        return report