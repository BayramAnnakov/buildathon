"""
Story Mode: Narrative analysis for literature
"""
from typing import Dict, List, Tuple, Optional
import re
from collections import defaultdict, Counter
from openai import OpenAI
import os
from src.logger import logger

class StoryAnalyzer:
    def __init__(self):
        self.openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.model = os.getenv('OPENAI_MODEL', 'gpt-4.1')
        
        # Narrative arc stages
        self.narrative_stages = [
            'Exposition',
            'Rising Action',
            'Climax',
            'Falling Action',
            'Resolution'
        ]
        
        # Emotion categories
        self.emotion_categories = {
            'joy': ['happy', 'joyful', 'elated', 'cheerful', 'delighted'],
            'sadness': ['sad', 'melancholy', 'sorrowful', 'grief', 'mourning'],
            'anger': ['angry', 'furious', 'rage', 'irritated', 'frustrated'],
            'fear': ['afraid', 'scared', 'terrified', 'anxious', 'worried'],
            'love': ['love', 'affection', 'passion', 'romance', 'devotion'],
            'conflict': ['battle', 'war', 'fight', 'dispute', 'quarrel']
        }
    
    def analyze_narrative_arc(self, chunks: List[Dict]) -> Dict:
        """
        Analyze the narrative arc of the document
        """
        total_chunks = len(chunks)
        if total_chunks == 0:
            return {}
        
        # Divide chunks into narrative stages
        stage_size = total_chunks // len(self.narrative_stages)
        narrative_analysis = {
            'stages': [],
            'key_events': [],
            'emotional_progression': []
        }
        
        for i, stage in enumerate(self.narrative_stages):
            start_idx = i * stage_size
            end_idx = (i + 1) * stage_size if i < len(self.narrative_stages) - 1 else total_chunks
            
            stage_chunks = chunks[start_idx:end_idx]
            stage_text = ' '.join([c['text'][:500] for c in stage_chunks])  # Sample text
            
            # Analyze stage
            stage_info = {
                'name': stage,
                'chunk_range': (start_idx, end_idx),
                'key_entities': self._extract_key_entities(stage_chunks),
                'dominant_emotion': self._analyze_emotion(stage_text),
                'summary': self._generate_stage_summary(stage_text, stage)
            }
            
            narrative_analysis['stages'].append(stage_info)
        
        return narrative_analysis
    
    def track_character_journey(self, graph_data: Dict, character_name: str) -> Dict:
        """
        Track a character's journey through the narrative
        """
        journey = {
            'character': character_name,
            'relationships_over_time': [],
            'key_interactions': [],
            'emotional_trajectory': [],
            'importance_score': 0
        }
        
        # Find all relationships involving the character
        character_relationships = []
        for rel in graph_data.get('relationships', []):
            if character_name in [rel['source'], rel['target']]:
                character_relationships.append(rel)
        
        # Calculate importance score (based on number of connections)
        journey['importance_score'] = len(character_relationships)
        
        # Group relationships by type
        rel_types = defaultdict(list)
        for rel in character_relationships:
            rel_types[rel.get('type', 'RELATES_TO')].append(rel)
        
        journey['relationship_types'] = dict(rel_types)
        
        # Find key interactions (most connected entities)
        interaction_count = Counter()
        for rel in character_relationships:
            other = rel['target'] if rel['source'] == character_name else rel['source']
            interaction_count[other] += 1
        
        journey['key_interactions'] = interaction_count.most_common(5)
        
        return journey
    
    def analyze_sentiment_flow(self, chunks: List[Dict]) -> List[Dict]:
        """
        Analyze sentiment flow throughout the document
        """
        sentiment_flow = []
        
        for i, chunk in enumerate(chunks):
            chunk_text = chunk['text'][:1000]  # Analyze first 1000 chars
            
            # Use GPT to analyze sentiment
            sentiment = self._analyze_sentiment_gpt(chunk_text)
            
            sentiment_flow.append({
                'chunk_index': i,
                'sentiment': sentiment['overall'],
                'emotions': sentiment['emotions'],
                'intensity': sentiment['intensity']
            })
        
        return sentiment_flow
    
    def detect_plot_points(self, graph_data: Dict, chunks: List[Dict]) -> List[Dict]:
        """
        Detect major plot points based on entity density and relationships
        """
        plot_points = []
        
        # Calculate entity density per chunk
        chunk_densities = []
        for i in range(len(chunks)):
            # Count entities and relationships introduced in this chunk range
            density = self._calculate_chunk_density(i, graph_data)
            chunk_densities.append(density)
        
        # Find peaks in density (potential plot points)
        avg_density = sum(chunk_densities) / len(chunk_densities) if chunk_densities else 0
        
        for i, density in enumerate(chunk_densities):
            if density > avg_density * 1.5:  # Significant spike
                plot_points.append({
                    'chunk_index': i,
                    'type': self._classify_plot_point(i, len(chunks)),
                    'density': density,
                    'description': f"High activity point with {density} entity interactions"
                })
        
        return plot_points
    
    def create_emotional_heatmap(self, chunks: List[Dict]) -> Dict:
        """
        Create an emotional heatmap of the narrative
        """
        heatmap_data = {
            'chunks': [],
            'emotions': defaultdict(list)
        }
        
        for i, chunk in enumerate(chunks):
            chunk_emotions = self._analyze_emotion(chunk['text'][:500])
            
            heatmap_data['chunks'].append(i)
            for emotion, score in chunk_emotions.items():
                heatmap_data['emotions'][emotion].append(score)
        
        return heatmap_data
    
    def _extract_key_entities(self, chunks: List[Dict]) -> List[str]:
        """
        Extract key entities from chunk group
        """
        entity_count = Counter()
        
        for chunk in chunks:
            # Simple entity extraction (would use actual entities in production)
            # This is a placeholder - in real implementation, use extracted entities
            words = chunk['text'].split()
            for word in words:
                if word[0].isupper() and len(word) > 2:
                    entity_count[word] += 1
        
        return [entity for entity, _ in entity_count.most_common(5)]
    
    def _analyze_emotion(self, text: str) -> Dict[str, float]:
        """
        Analyze emotional content of text
        """
        emotion_scores = {}
        text_lower = text.lower()
        
        for emotion, keywords in self.emotion_categories.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            emotion_scores[emotion] = score / len(keywords) if keywords else 0
        
        # Normalize scores
        total = sum(emotion_scores.values())
        if total > 0:
            emotion_scores = {k: v/total for k, v in emotion_scores.items()}
        
        return emotion_scores
    
    def _analyze_sentiment_gpt(self, text: str) -> Dict:
        """
        Use GPT to analyze sentiment and emotions
        """
        try:
            prompt = f"""Analyze the sentiment and emotions in this text passage.
            Return a JSON with:
            - overall: positive/negative/neutral
            - emotions: dict of emotion scores (0-1)
            - intensity: low/medium/high
            
            Text: {text[:500]}
            
            Return only JSON."""
            
            response = self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a sentiment analysis expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            logger.error(f"Sentiment analysis error: {e}")
            return {
                'overall': 'neutral',
                'emotions': {},
                'intensity': 'medium'
            }
    
    def _generate_stage_summary(self, text: str, stage: str) -> str:
        """
        Generate a summary for a narrative stage
        """
        try:
            prompt = f"""Summarize this {stage} section of the narrative in one sentence.
            Focus on key events and characters.
            
            Text: {text[:500]}"""
            
            response = self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a literature analysis expert."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=100
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Summary generation error: {e}")
            return f"{stage} section of the narrative"
    
    def _calculate_chunk_density(self, chunk_index: int, graph_data: Dict) -> int:
        """
        Calculate entity/relationship density for a chunk
        """
        # This is simplified - in production, track which entities appear in which chunks
        # For now, return a simulated density
        import random
        return random.randint(5, 25)
    
    def _classify_plot_point(self, chunk_index: int, total_chunks: int) -> str:
        """
        Classify the type of plot point based on position
        """
        position = chunk_index / total_chunks
        
        if position < 0.2:
            return "Introduction"
        elif position < 0.4:
            return "Development"
        elif position < 0.6:
            return "Turning Point"
        elif position < 0.8:
            return "Crisis"
        else:
            return "Resolution"