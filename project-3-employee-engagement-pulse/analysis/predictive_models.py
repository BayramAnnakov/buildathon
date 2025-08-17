"""
Predictive models for burnout risk and trend forecasting
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from scipy import stats
from scipy.optimize import curve_fit
import logging

logger = logging.getLogger(__name__)


class BurnoutPredictor:
    """Predictive model for burnout risk based on historical trends"""
    
    def __init__(self):
        self.burnout_threshold = 4.0  # Sentiment below this indicates risk
        self.volatility_threshold = 2.0  # High sentiment variance indicates instability
        
    def predict_burnout_risk(self, messages_df: pd.DataFrame, days_ahead: int = 7) -> Dict:
        """
        Predict burnout risk for the next N days based on historical patterns
        
        Returns:
            Dict with predictions including risk scores, at-risk users, and confidence
        """
        try:
            # Calculate user-level metrics
            user_metrics = self._calculate_user_metrics(messages_df)
            
            # Analyze trends for each user
            predictions = []
            high_risk_users = []
            
            for user_id, metrics in user_metrics.items():
                # Calculate trend using linear regression
                if len(metrics['sentiment_history']) > 3:
                    trend_slope = self._calculate_trend(metrics['sentiment_history'])
                    volatility = np.std(metrics['sentiment_history'])
                    
                    # Predict future sentiment
                    current_sentiment = metrics['current_sentiment']
                    predicted_sentiment = current_sentiment + (trend_slope * days_ahead)
                    
                    # Calculate risk score (0-10, higher = more risk)
                    risk_score = self._calculate_risk_score(
                        current_sentiment,
                        predicted_sentiment,
                        volatility,
                        trend_slope
                    )
                    
                    prediction = {
                        'user': metrics['name'],
                        'current_sentiment': current_sentiment,
                        'predicted_sentiment': max(1, min(10, predicted_sentiment)),  # Clamp 1-10
                        'trend': 'declining' if trend_slope < -0.1 else 'improving' if trend_slope > 0.1 else 'stable',
                        'risk_score': risk_score,
                        'volatility': volatility,
                        'confidence': self._calculate_confidence(metrics['message_count'], volatility)
                    }
                    
                    predictions.append(prediction)
                    
                    # Flag high-risk users
                    if risk_score > 7 or predicted_sentiment < self.burnout_threshold:
                        high_risk_users.append(prediction)
            
            # Sort by risk score
            predictions.sort(key=lambda x: x['risk_score'], reverse=True)
            high_risk_users.sort(key=lambda x: x['risk_score'], reverse=True)
            
            # Calculate team-level risk
            avg_risk = np.mean([p['risk_score'] for p in predictions]) if predictions else 5.0
            team_risk_level = 'high' if avg_risk > 7 else 'medium' if avg_risk > 5 else 'low'
            
            return {
                'prediction_date': (datetime.now() + timedelta(days=days_ahead)).isoformat(),
                'team_risk_level': team_risk_level,
                'team_risk_score': avg_risk,
                'high_risk_users': high_risk_users[:5],  # Top 5 at-risk users
                'all_predictions': predictions,
                'recommendations': self._generate_recommendations(team_risk_level, high_risk_users),
                'confidence_level': np.mean([p['confidence'] for p in predictions]) if predictions else 0.5
            }
            
        except Exception as e:
            logger.error(f"Error in burnout prediction: {str(e)}")
            return {
                'team_risk_level': 'unknown',
                'error': str(e)
            }
    
    def _calculate_user_metrics(self, messages_df: pd.DataFrame) -> Dict:
        """Calculate metrics for each user"""
        user_metrics = {}
        
        # Group by user
        for user_name, user_data in messages_df.groupby('user_name'):
            # Sort by timestamp
            user_data = user_data.sort_values('timestamp')
            
            # Get sentiment history (last 14 days)
            recent_data = user_data[user_data['timestamp'] > (datetime.now() - timedelta(days=14))]
            
            if len(recent_data) > 0:
                # Daily average sentiment
                daily_sentiment = recent_data.groupby(recent_data['timestamp'].dt.date)['final_sentiment'].mean()
                
                user_metrics[user_name] = {
                    'name': user_name,
                    'sentiment_history': daily_sentiment.values.tolist(),
                    'current_sentiment': recent_data['final_sentiment'].tail(5).mean(),  # Last 5 messages
                    'message_count': len(recent_data),
                    'days_active': len(daily_sentiment)
                }
        
        return user_metrics
    
    def _calculate_trend(self, values: List[float]) -> float:
        """Calculate trend slope using linear regression"""
        if len(values) < 2:
            return 0.0
        
        x = np.arange(len(values))
        slope, _, _, _, _ = stats.linregress(x, values)
        return slope
    
    def _calculate_risk_score(self, current: float, predicted: float, 
                             volatility: float, trend: float) -> float:
        """Calculate burnout risk score (0-10)"""
        risk = 0.0
        
        # Low sentiment increases risk
        if current < self.burnout_threshold:
            risk += 3.0
        elif current < 5.0:
            risk += 1.5
        
        # Predicted decline increases risk
        if predicted < self.burnout_threshold:
            risk += 3.0
        elif predicted < current - 1.0:
            risk += 2.0
        
        # High volatility increases risk
        if volatility > self.volatility_threshold:
            risk += 2.0
        elif volatility > 1.5:
            risk += 1.0
        
        # Negative trend increases risk
        if trend < -0.2:
            risk += 2.0
        elif trend < -0.1:
            risk += 1.0
        
        return min(10.0, risk)
    
    def _calculate_confidence(self, message_count: int, volatility: float) -> float:
        """Calculate prediction confidence (0-1)"""
        # More data = higher confidence
        data_confidence = min(1.0, message_count / 20.0)
        
        # Lower volatility = higher confidence
        volatility_confidence = max(0.0, 1.0 - (volatility / 5.0))
        
        return (data_confidence * 0.6 + volatility_confidence * 0.4)
    
    def _generate_recommendations(self, risk_level: str, high_risk_users: List[Dict]) -> List[str]:
        """Generate actionable recommendations based on predictions"""
        recommendations = []
        
        if risk_level == 'high':
            recommendations.append("🚨 Schedule immediate 1-on-1s with high-risk team members")
            recommendations.append("🔄 Consider redistributing workload to prevent burnout")
            recommendations.append("💆 Implement mandatory breaks or wellness activities")
            recommendations.append("📊 Review project deadlines and adjust if possible")
        elif risk_level == 'medium':
            recommendations.append("⚠️ Monitor team closely over the next week")
            recommendations.append("🗣️ Increase check-in frequency with team members")
            recommendations.append("🎯 Focus on quick wins to boost morale")
            recommendations.append("📅 Plan team building activities")
        else:
            recommendations.append("✅ Continue current management practices")
            recommendations.append("🌟 Celebrate team achievements to maintain morale")
            recommendations.append("📈 Consider new challenges to keep team engaged")
        
        # Add user-specific recommendations
        if high_risk_users:
            for user in high_risk_users[:3]:
                if user['risk_score'] > 8:
                    recommendations.append(f"⚡ Immediate attention needed for {user['user']}")
                elif user['risk_score'] > 6:
                    recommendations.append(f"👀 Check in with {user['user']} this week")
        
        return recommendations


class TrendForecaster:
    """Forecast sentiment trends using various models"""
    
    def __init__(self):
        self.models = {
            'linear': self._linear_forecast,
            'exponential': self._exponential_forecast,
            'moving_average': self._moving_average_forecast
        }
    
    def forecast_sentiment(self, daily_stats: pd.DataFrame, days_ahead: int = 7) -> Dict:
        """
        Forecast sentiment for the next N days
        
        Returns:
            Dict with forecasted values and confidence intervals
        """
        if daily_stats.empty or len(daily_stats) < 3:
            return {'error': 'Insufficient data for forecasting'}
        
        try:
            # Prepare data
            daily_stats = daily_stats.sort_values('date')
            dates = pd.to_datetime(daily_stats['date'])
            values = daily_stats['avg_sentiment'].values
            
            # Generate forecasts using multiple models
            forecasts = {}
            for model_name, model_func in self.models.items():
                try:
                    forecast = model_func(values, days_ahead)
                    forecasts[model_name] = forecast
                except Exception as e:
                    logger.warning(f"Model {model_name} failed: {str(e)}")
            
            # Ensemble forecast (average of all models)
            if forecasts:
                ensemble_forecast = self._ensemble_forecast(forecasts)
                
                # Generate future dates
                last_date = dates.max()
                future_dates = [last_date + timedelta(days=i+1) for i in range(days_ahead)]
                
                return {
                    'forecast_dates': [d.isoformat() for d in future_dates],
                    'forecast_values': ensemble_forecast['values'],
                    'confidence_lower': ensemble_forecast['lower'],
                    'confidence_upper': ensemble_forecast['upper'],
                    'model_forecasts': forecasts,
                    'trend_direction': self._determine_trend(ensemble_forecast['values']),
                    'confidence_score': self._calculate_forecast_confidence(values, ensemble_forecast)
                }
            else:
                return {'error': 'All forecasting models failed'}
                
        except Exception as e:
            logger.error(f"Error in sentiment forecasting: {str(e)}")
            return {'error': str(e)}
    
    def _linear_forecast(self, values: np.ndarray, days_ahead: int) -> Dict:
        """Linear regression forecast"""
        x = np.arange(len(values))
        slope, intercept, r_value, _, std_err = stats.linregress(x, values)
        
        # Forecast
        future_x = np.arange(len(values), len(values) + days_ahead)
        forecast = slope * future_x + intercept
        
        # Confidence interval
        confidence = 1.96 * std_err  # 95% confidence
        
        return {
            'values': forecast.tolist(),
            'lower': (forecast - confidence).tolist(),
            'upper': (forecast + confidence).tolist(),
            'r_squared': r_value ** 2
        }
    
    def _exponential_forecast(self, values: np.ndarray, days_ahead: int) -> Dict:
        """Exponential smoothing forecast"""
        alpha = 0.3  # Smoothing parameter
        
        # Calculate exponential moving average
        ema = [values[0]]
        for i in range(1, len(values)):
            ema.append(alpha * values[i] + (1 - alpha) * ema[-1])
        
        # Simple forecast: continue last trend
        last_value = ema[-1]
        trend = ema[-1] - ema[-2] if len(ema) > 1 else 0
        
        forecast = []
        for i in range(days_ahead):
            next_val = last_value + trend * (i + 1) * 0.5  # Dampen trend
            forecast.append(max(1, min(10, next_val)))  # Clamp to 1-10
        
        # Simple confidence interval
        std = np.std(values)
        
        return {
            'values': forecast,
            'lower': [max(1, v - std) for v in forecast],
            'upper': [min(10, v + std) for v in forecast]
        }
    
    def _moving_average_forecast(self, values: np.ndarray, days_ahead: int) -> Dict:
        """Moving average forecast"""
        window = min(7, len(values) // 2)
        
        # Calculate moving average
        ma = pd.Series(values).rolling(window=window, min_periods=1).mean().values
        
        # Forecast: use last MA value with slight trend
        last_ma = ma[-1]
        trend = (ma[-1] - ma[-min(3, len(ma)-1)]) / min(3, len(ma)-1) if len(ma) > 1 else 0
        
        forecast = []
        for i in range(days_ahead):
            next_val = last_ma + trend * i * 0.3  # Gentle trend
            forecast.append(max(1, min(10, next_val)))
        
        # Confidence based on recent volatility
        recent_std = np.std(values[-window:]) if len(values) > window else np.std(values)
        
        return {
            'values': forecast,
            'lower': [max(1, v - recent_std * 0.5) for v in forecast],
            'upper': [min(10, v + recent_std * 0.5) for v in forecast]
        }
    
    def _ensemble_forecast(self, forecasts: Dict) -> Dict:
        """Combine multiple forecasts into ensemble"""
        all_values = [f['values'] for f in forecasts.values()]
        all_lower = [f['lower'] for f in forecasts.values()]
        all_upper = [f['upper'] for f in forecasts.values()]
        
        # Average across models
        ensemble = {
            'values': np.mean(all_values, axis=0).tolist(),
            'lower': np.mean(all_lower, axis=0).tolist(),
            'upper': np.mean(all_upper, axis=0).tolist()
        }
        
        return ensemble
    
    def _determine_trend(self, forecast_values: List[float]) -> str:
        """Determine trend direction from forecast"""
        if len(forecast_values) < 2:
            return 'stable'
        
        change = forecast_values[-1] - forecast_values[0]
        
        if change > 0.5:
            return 'improving'
        elif change < -0.5:
            return 'declining'
        else:
            return 'stable'
    
    def _calculate_forecast_confidence(self, historical: np.ndarray, forecast: Dict) -> float:
        """Calculate confidence score for forecast"""
        # Factors: data stability, forecast range
        volatility = np.std(historical)
        forecast_range = np.mean([u - l for u, l in zip(forecast['upper'], forecast['lower'])])
        
        # Lower volatility and tighter forecast range = higher confidence
        confidence = max(0.0, min(1.0, 1.0 - (volatility / 5.0) - (forecast_range / 10.0)))
        
        return confidence