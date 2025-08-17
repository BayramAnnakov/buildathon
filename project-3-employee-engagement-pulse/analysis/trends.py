import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class TrendAnalyzer:
    def __init__(self):
        self.burnout_threshold = 4.0  # Sentiment below this is concerning
        self.burnout_duration_days = 3  # Days of low sentiment to trigger warning
    
    def calculate_trends(self, df: pd.DataFrame) -> Dict:
        if df.empty:
            return {}
        
        # Ensure timestamp is datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Filter out invalid dates (anything before 2020 or after current date)
        current_date = datetime.now()
        df = df[(df['timestamp'] >= pd.Timestamp('2020-01-01')) & 
                (df['timestamp'] <= current_date)]
        
        if df.empty:
            logger.warning("No valid messages after date filtering")
            return {}
        
        df['date'] = df['timestamp'].dt.date
        
        # Calculate daily aggregates
        daily_stats = self._calculate_daily_stats(df)
        
        # Calculate weekly trends
        weekly_trends = self._calculate_weekly_trends(daily_stats)
        
        # Detect burnout risks
        burnout_analysis = self._detect_burnout_patterns(df, daily_stats)
        
        # Calculate team/channel trends
        team_trends = self._calculate_team_trends(df)
        
        return {
            'daily_stats': daily_stats,
            'weekly_trends': weekly_trends,
            'burnout_analysis': burnout_analysis,
            'team_trends': team_trends,
            'overall_health': self._calculate_overall_health(daily_stats, burnout_analysis)
        }
    
    def _calculate_daily_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        # Build aggregation dict based on available columns
        agg_dict = {
            'final_sentiment': ['mean', 'std', 'min', 'max'],
            'message_id': 'count',
            'user_id': 'nunique',
            'has_reactions': 'sum'
        }
        
        # Only add burnout_indicators aggregation if the column exists
        if 'burnout_indicators' in df.columns:
            agg_dict['burnout_indicators'] = lambda x: sum(
                1 for indicators in x 
                if indicators and (
                    (isinstance(indicators, list) and len(indicators) > 0) or
                    (isinstance(indicators, str) and indicators.strip())
                )
            )
        
        daily = df.groupby('date').agg(agg_dict).reset_index()
        
        # Set column names based on what was aggregated
        if 'burnout_indicators' in df.columns:
            daily.columns = ['date', 'avg_sentiment', 'sentiment_std', 'min_sentiment', 
                            'max_sentiment', 'message_count', 'active_users', 
                            'messages_with_reactions', 'burnout_mentions']
        else:
            daily.columns = ['date', 'avg_sentiment', 'sentiment_std', 'min_sentiment', 
                            'max_sentiment', 'message_count', 'active_users', 
                            'messages_with_reactions']
            daily['burnout_mentions'] = 0  # Default value if column doesn't exist
        
        # Calculate sentiment trend (moving average)
        daily['sentiment_ma_3d'] = daily['avg_sentiment'].rolling(window=3, min_periods=1).mean()
        daily['sentiment_ma_7d'] = daily['avg_sentiment'].rolling(window=7, min_periods=1).mean()
        
        # Calculate trend direction
        daily['trend_direction'] = daily['sentiment_ma_3d'].diff()
        daily['trend_strength'] = daily['trend_direction'].abs()
        
        return daily
    
    def _calculate_weekly_trends(self, daily_stats: pd.DataFrame) -> Dict:
        if daily_stats.empty:
            return {}
        
        # Group by week
        daily_stats['week'] = pd.to_datetime(daily_stats['date']).dt.isocalendar().week
        daily_stats['year'] = pd.to_datetime(daily_stats['date']).dt.year
        
        weekly = daily_stats.groupby(['year', 'week']).agg({
            'avg_sentiment': 'mean',
            'message_count': 'sum',
            'active_users': 'mean',
            'burnout_mentions': 'sum'
        }).reset_index()
        
        # Calculate week-over-week changes
        weekly['sentiment_change'] = weekly['avg_sentiment'].diff()
        weekly['engagement_change'] = weekly['message_count'].diff()
        
        if weekly.empty:
            return {}
        
        # Handle NaN values safely
        current_sentiment = weekly.iloc[-1]['avg_sentiment'] if not weekly.empty else 0
        sentiment_change = weekly.iloc[-1]['sentiment_change'] if len(weekly) > 1 else 0
        
        # Check for NaN and handle safely
        if pd.isna(sentiment_change):
            sentiment_change = 0
            trend = 'stable'
        elif sentiment_change > 0.5:
            trend = 'improving'
        elif sentiment_change < -0.5:
            trend = 'declining'
        else:
            trend = 'stable'
        
        return {
            'data': weekly.to_dict('records'),
            'current_week': {
                'sentiment': current_sentiment,
                'change': sentiment_change,
                'trend': trend
            }
        }
    
    def _detect_burnout_patterns(self, df: pd.DataFrame, daily_stats: pd.DataFrame) -> Dict:
        burnout_risks = {
            'high_risk_users': [],
            'concerning_patterns': [],
            'risk_level': 'low',
            'recommendations': []
        }
        
        # Check for sustained low sentiment
        if not daily_stats.empty:
            recent_days = daily_stats.tail(7)
            low_sentiment_days = (recent_days['avg_sentiment'] < self.burnout_threshold).sum()
            
            if low_sentiment_days >= self.burnout_duration_days:
                burnout_risks['risk_level'] = 'high'
                burnout_risks['concerning_patterns'].append(
                    f"Team sentiment below threshold for {low_sentiment_days} of last 7 days"
                )
        
        # Identify users with consistently low sentiment
        agg_dict = {'final_sentiment': 'mean'}
        
        # Only aggregate burnout_indicators if the column exists
        if 'burnout_indicators' in df.columns:
            agg_dict['burnout_indicators'] = lambda x: sum(
                1 for indicators in x 
                if indicators and (
                    (isinstance(indicators, list) and len(indicators) > 0) or
                    (isinstance(indicators, str) and indicators.strip())
                )
            )
        
        user_sentiment = df.groupby('user_name').agg(agg_dict).reset_index()
        
        # Build the filter condition based on available columns
        filter_condition = user_sentiment['final_sentiment'] < self.burnout_threshold
        
        if 'burnout_indicators' in user_sentiment.columns:
            filter_condition = filter_condition | (user_sentiment['burnout_indicators'] > 2)
        
        high_risk = user_sentiment[filter_condition
        ]
        
        for _, user in high_risk.iterrows():
            user_data = {
                'name': user['user_name'],
                'avg_sentiment': user['final_sentiment'],
                'burnout_mentions': user.get('burnout_indicators', 0) if 'burnout_indicators' in user.index else 0
            }
            burnout_risks['high_risk_users'].append(user_data)
        
        # Pattern detection
        if not df.empty:
            # Check for increasing negative sentiment
            recent_messages = df[df['timestamp'] > datetime.now() - timedelta(days=3)]
            if not recent_messages.empty:
                sentiment_trend = recent_messages.groupby('date')['final_sentiment'].mean()
                if len(sentiment_trend) > 1 and sentiment_trend.is_monotonic_decreasing:
                    burnout_risks['concerning_patterns'].append("Declining sentiment trend over past 3 days")
            
            # Check for reduced engagement
            engagement_trend = daily_stats.tail(7)['message_count']
            if len(engagement_trend) > 3 and engagement_trend.iloc[-3:].mean() < engagement_trend.iloc[:4].mean() * 0.5:
                burnout_risks['concerning_patterns'].append("Significant drop in team engagement")
        
        # Generate recommendations based on risk level
        if burnout_risks['risk_level'] == 'high' or len(burnout_risks['high_risk_users']) > 2:
            burnout_risks['risk_level'] = 'high'
            burnout_risks['recommendations'] = [
                "Schedule 1-on-1 check-ins with affected team members",
                "Review current workload and deadlines",
                "Consider team wellness activities or breaks",
                "Address any recent organizational changes impacting morale"
            ]
        elif len(burnout_risks['concerning_patterns']) > 0:
            burnout_risks['risk_level'] = 'medium'
            burnout_risks['recommendations'] = [
                "Monitor team sentiment closely over next few days",
                "Proactively check in with team during standup",
                "Celebrate recent wins to boost morale"
            ]
        
        return burnout_risks
    
    def _calculate_team_trends(self, df: pd.DataFrame) -> Dict:
        if df.empty:
            return {}
        
        # Group by channel (as proxy for team)
        agg_dict = {
            'final_sentiment': ['mean', 'std'],
            'message_id': 'count',
            'user_id': 'nunique'
        }
        
        # Only add burnout_indicators aggregation if the column exists
        if 'burnout_indicators' in df.columns:
            agg_dict['burnout_indicators'] = lambda x: sum(
                1 for indicators in x 
                if indicators and (
                    (isinstance(indicators, list) and len(indicators) > 0) or
                    (isinstance(indicators, str) and indicators.strip())
                )
            )
        
        team_stats = df.groupby('channel_name').agg(agg_dict).reset_index()
        
        # Set column names based on what aggregations were performed
        if 'burnout_indicators' in df.columns:
            team_stats.columns = ['team', 'avg_sentiment', 'sentiment_variance', 
                                  'total_messages', 'team_size', 'burnout_mentions']
        else:
            team_stats.columns = ['team', 'avg_sentiment', 'sentiment_variance', 
                                  'total_messages', 'team_size']
            team_stats['burnout_mentions'] = 0  # Default value if column doesn't exist
        
        # Calculate team health score
        team_stats['health_score'] = (
            team_stats['avg_sentiment'] * 0.5 +
            (10 - team_stats['sentiment_variance']) * 0.2 +
            np.minimum(team_stats['total_messages'] / team_stats['team_size'] / 5, 10) * 0.2 +
            (10 - np.minimum(team_stats['burnout_mentions'] * 2, 10)) * 0.1
        )
        
        return team_stats.to_dict('records')
    
    def _calculate_overall_health(self, daily_stats: pd.DataFrame, burnout_analysis: Dict) -> Dict:
        if daily_stats.empty:
            return {'score': 5, 'status': 'unknown', 'trend': 'stable'}
        
        recent = daily_stats.tail(7)
        
        # Calculate health score (0-10)
        sentiment_score = recent['avg_sentiment'].mean()
        engagement_score = min(10, recent['active_users'].mean() / recent['active_users'].max() * 10) if recent['active_users'].max() > 0 else 5
        stability_score = 10 - min(10, recent['sentiment_std'].mean() * 2)
        
        # Adjust for burnout risk
        burnout_penalty = {
            'low': 0,
            'medium': -1,
            'high': -2
        }.get(burnout_analysis.get('risk_level', 'low'), 0)
        
        health_score = np.mean([sentiment_score, engagement_score, stability_score]) + burnout_penalty
        health_score = max(0, min(10, health_score))
        
        # Determine status
        if health_score >= 7:
            status = 'healthy'
        elif health_score >= 5:
            status = 'moderate'
        else:
            status = 'concerning'
        
        # Determine trend
        if len(recent) > 3:
            early = recent.iloc[:3]['avg_sentiment'].mean()
            late = recent.iloc[-3:]['avg_sentiment'].mean()
            if late > early + 0.5:
                trend = 'improving'
            elif late < early - 0.5:
                trend = 'declining'
            else:
                trend = 'stable'
        else:
            trend = 'stable'
        
        return {
            'score': round(health_score, 1),
            'status': status,
            'trend': trend,
            'components': {
                'sentiment': round(sentiment_score, 1),
                'engagement': round(engagement_score, 1),
                'stability': round(stability_score, 1)
            }
        }