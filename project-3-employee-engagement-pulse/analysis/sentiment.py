import os
import json
from typing import List, Dict, Optional
import pandas as pd
import numpy as np
from datetime import datetime
import logging
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.retry_handler import APIRetryHandler, default_retry_handler

logger = logging.getLogger(__name__)

# Emoji sentiment mappings
POSITIVE_EMOJIS = {
    '😀', '😃', '😄', '😁', '😊', '😇', '🙂', '😍', '🥰', '😘',
    '🤗', '🤩', '🎉', '🎊', '✨', '💪', '👍', '👏', '🙌', '💯',
    '🔥', '🚀', '⭐', '🌟', '💖', '💗', '💙', '💚', '💛', '🧡',
    ':smile:', ':grinning:', ':joy:', ':heart:', ':tada:', ':clap:',
    ':thumbsup:', ':100:', ':fire:', ':rocket:', ':star:', ':sparkles:'
}

NEGATIVE_EMOJIS = {
    '😞', '😔', '😟', '😕', '🙁', '☹️', '😣', '😖', '😫', '😩',
    '😢', '😭', '😤', '😠', '😡', '🤬', '😰', '😨', '😱', '😳',
    '🤯', '😵', '🥺', '👎', '💔', '🆘', '⚠️', '🚨', '😷', '🤒',
    ':disappointed:', ':worried:', ':angry:', ':rage:', ':cry:', ':sob:',
    ':thumbsdown:', ':broken_heart:', ':warning:', ':sos:'
}


class SentimentAnalyzer:
    def __init__(self, llm_provider: str = "openai"):
        self.llm_provider = llm_provider
        self._init_llm_client()
        self.retry_handler = APIRetryHandler(max_retries=3, base_delay=2.0)
    
    def _init_llm_client(self):
        if self.llm_provider == "openai":
            import openai
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not set")
            # Initialize without any extra arguments to avoid compatibility issues
            try:
                self.client = openai.OpenAI(api_key=api_key)
            except TypeError:
                # Fallback for older versions
                self.client = openai.OpenAI()
        elif self.llm_provider == "anthropic":
            import anthropic
            api_key = os.environ.get("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not set")
            self.client = anthropic.Anthropic(api_key=api_key)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.llm_provider}")
    
    def analyze_messages_batch(self, messages: pd.DataFrame, batch_size: int = 20) -> pd.DataFrame:
        if messages.empty:
            return messages
        
        # Create a copy to avoid SettingWithCopyWarning
        messages = messages.copy()
        
        messages['sentiment_score'] = 0.0
        messages['sentiment_confidence'] = 0.0
        # Initialize as object dtype to store lists
        messages['burnout_indicators'] = pd.Series([[] for _ in range(len(messages))], index=messages.index, dtype=object)
        messages['emotional_tone'] = ''
        
        # Process in batches
        for i in range(0, len(messages), batch_size):
            batch = messages.iloc[i:i+batch_size]
            batch_results = self._analyze_batch(batch)
            
            # Ensure batch_results is a dict before iterating
            if not isinstance(batch_results, dict):
                logger.error(f"batch_results is not a dict: {type(batch_results)}")
                continue
                
            for idx, result in batch_results.items():
                if isinstance(result, dict):
                    messages.loc[idx, 'sentiment_score'] = result.get('score', 5.0)
                    messages.loc[idx, 'sentiment_confidence'] = result.get('confidence', 0.0)
                    # Parse burnout indicators - convert string to list if needed
                    indicators = result.get('burnout_indicators', '')
                    if isinstance(indicators, str):
                        # Split by common separators and filter empty strings
                        indicators = [i.strip() for i in indicators.split(',') if i.strip()] if indicators else []
                    messages.at[idx, 'burnout_indicators'] = indicators
                    messages.loc[idx, 'emotional_tone'] = result.get('tone', '')
                else:
                    logger.warning(f"Invalid result for idx {idx}: {type(result)}")
                    messages.loc[idx, 'sentiment_score'] = 5.0
                    messages.loc[idx, 'sentiment_confidence'] = 0.0
        
        # Add emoji sentiment adjustments
        messages['emoji_sentiment'] = messages.apply(self._calculate_emoji_sentiment, axis=1)
        messages['final_sentiment'] = (messages['sentiment_score'] * 0.7 + 
                                       messages['emoji_sentiment'] * 0.3)
        
        return messages
    
    def _analyze_batch(self, batch: pd.DataFrame) -> Dict:
        # Prepare messages for LLM
        messages_text = []
        for idx, row in batch.iterrows():
            msg_context = {
                'id': idx,
                'text': row['text'],
                'has_reactions': row.get('has_reactions', False),
                'reactions': row.get('reactions', []),
                'is_thread': row.get('is_thread', False)
            }
            messages_text.append(msg_context)
        
        prompt = self._create_sentiment_prompt(messages_text)
        
        try:
            # Wrap API calls with retry logic
            @self.retry_handler.with_retry
            def make_api_call():
                if self.llm_provider == "openai":
                    response = self.client.chat.completions.create(
                        model="gpt-4.1",
                        messages=[
                            {"role": "system", "content": "You are an expert at analyzing workplace communication sentiment. Always return valid JSON."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.3,
                        response_format={"type": "json_object"}
                    )
                    return response.choices[0].message.content
                else:  # anthropic
                    response = self.client.messages.create(
                        model="claude-3-sonnet-20240229",
                        max_tokens=2000,
                        temperature=0.3,
                        messages=[{"role": "user", "content": prompt}]
                    )
                    return response.content[0].text
            
            result_text = make_api_call()
            
            try:
                results = json.loads(result_text)
                return results.get('messages', {})
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                logger.debug(f"Response text: {result_text[:500]}")
                return self._fallback_sentiment_analysis(batch)
            
        except Exception as e:
            logger.error(f"Error in LLM sentiment analysis: {e}")
            # Fallback to simple analysis
            fallback_result = self._fallback_sentiment_analysis(batch)
            # Ensure we always return a dict
            if not isinstance(fallback_result, dict):
                logger.error(f"Fallback returned non-dict: {type(fallback_result)}")
                return {}
            return fallback_result
    
    def _create_sentiment_prompt(self, messages: List[Dict]) -> str:
        return f"""Analyze the sentiment of these Slack workplace messages. Consider:
- Professional context and team dynamics
- Tone, word choice, and emotional indicators
- Reactions from colleagues (if present)
- Thread context (replies often indicate engagement)

Score each message from 1-10:
- 1-3: Very negative, stressed, frustrated, burnt out
- 4-5: Somewhat negative, concerned, tired
- 6-7: Neutral to slightly positive, professional
- 8-9: Positive, engaged, collaborative
- 10: Very positive, enthusiastic, celebrating

Also identify:
- Burnout indicators (overwork mentions, exhaustion, cynicism)
- Emotional tone (frustrated, anxious, happy, excited, neutral, etc.)

Messages to analyze:
{json.dumps(messages, indent=2)}

Return JSON in this format:
{{
    "messages": {{
        "<message_id>": {{
            "score": <1-10>,
            "confidence": <0.0-1.0>,
            "burnout_indicators": "<specific indicators if found>",
            "tone": "<primary emotional tone>"
        }}
    }}
}}"""
    
    def _calculate_emoji_sentiment(self, row) -> float:
        score = 5.0  # Neutral baseline
        
        # Check text emojis
        positive_count = sum(1 for e in row.get('text_emojis', []) if e in POSITIVE_EMOJIS)
        negative_count = sum(1 for e in row.get('text_emojis', []) if e in NEGATIVE_EMOJIS)
        
        # Check custom emojis
        positive_count += sum(1 for e in row.get('custom_emojis', []) if e in POSITIVE_EMOJIS)
        negative_count += sum(1 for e in row.get('custom_emojis', []) if e in NEGATIVE_EMOJIS)
        
        # Check reactions
        if row.get('reactions'):
            for reaction in row['reactions']:
                if reaction['name'] in POSITIVE_EMOJIS or any(emoji in reaction['name'] for emoji in ['thumbsup', 'clap', 'heart']):
                    positive_count += reaction['count']
                elif reaction['name'] in NEGATIVE_EMOJIS or any(emoji in reaction['name'] for emoji in ['thumbsdown', 'angry']):
                    negative_count += reaction['count']
        
        # Adjust score based on emoji sentiment
        if positive_count > negative_count:
            score = min(10, 5 + (positive_count - negative_count) * 0.5)
        elif negative_count > positive_count:
            score = max(1, 5 - (negative_count - positive_count) * 0.5)
        
        return score
    
    def _fallback_sentiment_analysis(self, batch: pd.DataFrame) -> Dict:
        results = {}
        for idx, row in batch.iterrows():
            # Simple keyword-based sentiment
            text_lower = row['text'].lower()
            
            positive_keywords = ['great', 'awesome', 'excellent', 'good', 'thanks', 'appreciate', 'happy', 'excited']
            negative_keywords = ['tired', 'stressed', 'frustrated', 'angry', 'overwhelmed', 'exhausted', 'burnout']
            
            pos_count = sum(1 for word in positive_keywords if word in text_lower)
            neg_count = sum(1 for word in negative_keywords if word in text_lower)
            
            if pos_count > neg_count:
                score = min(10, 6 + pos_count)
            elif neg_count > pos_count:
                score = max(1, 5 - neg_count)
            else:
                score = 5
            
            results[idx] = {
                'score': score,
                'confidence': 0.5,
                'burnout_indicators': [],
                'tone': 'neutral'
            }
        
        return results