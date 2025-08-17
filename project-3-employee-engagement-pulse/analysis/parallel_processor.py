import concurrent.futures
from typing import List, Dict, Tuple, Optional
import pandas as pd
import logging
from datetime import datetime
import asyncio
import threading

logger = logging.getLogger(__name__)


class ParallelProcessor:
    """Optimize analysis with parallel processing"""
    
    def __init__(self, max_workers: int = 5):
        self.max_workers = max_workers
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
    
    def process_messages_parallel(self, messages_df: pd.DataFrame, 
                                 sentiment_analyzer, batch_size: int = 10, 
                                 progress_callback=None) -> pd.DataFrame:
        """Process sentiment analysis in parallel batches"""
        
        if messages_df.empty:
            return messages_df
        
        # Split dataframe into batches
        num_batches = (len(messages_df) + batch_size - 1) // batch_size
        batches = [messages_df.iloc[i*batch_size:(i+1)*batch_size] for i in range(num_batches)]
        
        logger.info(f"Processing {len(messages_df)} messages in {num_batches} parallel batches")
        
        # Process batches in parallel
        futures = []
        for batch in batches:
            future = self.executor.submit(self._process_batch, batch, sentiment_analyzer)
            futures.append(future)
        
        # Collect results as they complete
        processed_batches = []
        for i, future in enumerate(concurrent.futures.as_completed(futures)):
            try:
                result = future.result(timeout=30)
                processed_batches.append(result)
                
                # Call progress callback if provided
                if progress_callback:
                    progress_callback(len(processed_batches) / num_batches)
                    
            except Exception as e:
                logger.error(f"Batch processing failed: {e}")
                # Continue with other batches
        
        # Combine all processed batches
        if processed_batches:
            final_df = pd.concat(processed_batches, ignore_index=True)
            return final_df
        return messages_df
    
    def _process_batch(self, batch: pd.DataFrame, sentiment_analyzer) -> pd.DataFrame:
        """Process a single batch of messages"""
        try:
            # Add sentiment scores
            batch = sentiment_analyzer.analyze_messages_batch(batch, batch_size=len(batch))
            return batch
        except Exception as e:
            logger.error(f"Error processing batch: {e}")
            # Return batch with default sentiment - use copy to avoid warning
            batch = batch.copy()
            batch['sentiment_score'] = 5.0
            batch['sentiment_confidence'] = 0.0
            batch['final_sentiment'] = 5.0
            batch['burnout_indicators'] = pd.Series([[] for _ in range(len(batch))], index=batch.index, dtype=object)
            batch['emotional_tone'] = ''
            return batch
    
    def parallel_api_calls(self, tasks: List[Tuple[callable, tuple]]) -> List:
        """Execute multiple API calls in parallel"""
        futures = []
        results = []
        
        for func, args in tasks:
            future = self.executor.submit(func, *args)
            futures.append(future)
        
        # Collect results
        for future in concurrent.futures.as_completed(futures):
            try:
                result = future.result(timeout=30)
                results.append(result)
            except Exception as e:
                logger.error(f"Parallel API call failed: {e}")
                results.append(None)
        
        return results
    
    def fetch_channel_messages_parallel(self, slack_client, channel_ids: List[str], 
                                       start_time: datetime) -> Dict[str, List]:
        """Fetch messages from multiple channels in parallel"""
        
        def fetch_single_channel(channel_id):
            try:
                messages = slack_client.get_messages(channel_id, start_time=start_time)
                return channel_id, messages
            except Exception as e:
                logger.error(f"Error fetching channel {channel_id}: {e}")
                return channel_id, []
        
        # Fetch all channels in parallel
        futures = []
        for channel_id in channel_ids:
            future = self.executor.submit(fetch_single_channel, channel_id)
            futures.append(future)
        
        # Collect results
        channel_messages = {}
        for future in concurrent.futures.as_completed(futures):
            channel_id, messages = future.result()
            channel_messages[channel_id] = messages
        
        return channel_messages
    
    def generate_insights_parallel(self, messages_df: pd.DataFrame, trends: Dict, 
                                  burnout_analysis: Dict, insights_generator) -> Tuple[Dict, str]:
        """Generate insights and summary in parallel"""
        
        def generate_insights():
            return insights_generator.generate_team_insights(
                messages_df, trends, burnout_analysis
            )
        
        def generate_summary():
            return insights_generator.generate_summary_report({
                'trends': trends,
                'insights': {}  # Will be filled later
            })
        
        # Run both in parallel
        futures = [
            self.executor.submit(generate_insights),
            self.executor.submit(generate_summary)
        ]
        
        results = []
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
        
        # Return both results
        if len(results) == 2:
            return results[0], results[1]
        return {}, ""
    
    def cleanup(self):
        """Cleanup thread pool"""
        self.executor.shutdown(wait=True)


class AsyncProgressUpdater:
    """Handle asynchronous progress updates"""
    
    def __init__(self, progress_tracker):
        self.tracker = progress_tracker
        self.running = True
        self.update_thread = None
    
    def start_background_updates(self):
        """Start background thread for UI updates"""
        self.update_thread = threading.Thread(target=self._update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()
    
    def _update_loop(self):
        """Background loop for updating progress"""
        import time
        tips = [
            "Analyzing team dynamics...",
            "Processing emotional patterns...",
            "Identifying collaboration trends...",
            "Detecting communication health...",
            "Evaluating team morale..."
        ]
        
        tip_index = 0
        while self.running:
            # Rotate through tips
            if hasattr(self.tracker, 'tip_container'):
                self.tracker.tip_container.info(f"💭 {tips[tip_index % len(tips)]}")
                tip_index += 1
            
            time.sleep(2)
    
    def stop(self):
        """Stop background updates"""
        self.running = False
        if self.update_thread:
            self.update_thread.join(timeout=1)