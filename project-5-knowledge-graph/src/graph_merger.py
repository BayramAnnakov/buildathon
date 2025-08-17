"""
Graph Merger: Combine and compare knowledge graphs from multiple documents
"""
from typing import Dict, List, Tuple, Set, Optional
from collections import defaultdict
import difflib
from src.logger import logger

class GraphMerger:
    def __init__(self, similarity_threshold: float = 0.85):
        """
        Initialize graph merger with entity matching threshold
        """
        self.similarity_threshold = similarity_threshold
        
    def merge_graphs(self, graphs: List[Dict], sources: List[str]) -> Dict:
        """
        Merge multiple knowledge graphs into a unified graph
        
        Args:
            graphs: List of graph dictionaries
            sources: List of source identifiers for each graph
        
        Returns:
            Merged graph with source attribution
        """
        merged = {
            'entities': {},
            'relationships': [],
            'sources': sources,
            'stats': {
                'total_entities': 0,
                'total_relationships': 0,
                'unique_entities': 0,
                'shared_entities': 0,
                'conflicts': []
            }
        }
        
        # Track entity sources
        entity_sources = defaultdict(set)
        entity_descriptions = defaultdict(list)
        
        # First pass: Collect all entities
        for i, graph in enumerate(graphs):
            source = sources[i]
            
            for entity in graph.get('entities', []):
                # Find best match among existing entities
                entity_name = entity['name']
                matched_name = self._find_matching_entity(entity_name, merged['entities'].keys())
                
                if matched_name:
                    # Entity exists - merge information
                    entity_sources[matched_name].add(source)
                    entity_descriptions[matched_name].append({
                        'source': source,
                        'description': entity.get('description', ''),
                        'type': entity.get('type', 'Unknown')
                    })
                else:
                    # New entity
                    merged['entities'][entity_name] = {
                        'name': entity_name,
                        'type': entity.get('type', 'Unknown'),
                        'description': entity.get('description', ''),
                        'sources': [source],
                        'descriptions': [{
                            'source': source,
                            'description': entity.get('description', ''),
                            'type': entity.get('type', 'Unknown')
                        }]
                    }
                    entity_sources[entity_name].add(source)
        
        # Update entity sources and detect conflicts
        for entity_name, sources_set in entity_sources.items():
            if entity_name in merged['entities']:
                merged['entities'][entity_name]['sources'] = list(sources_set)
                
                # Check for type conflicts
                types = set()
                for desc in entity_descriptions[entity_name]:
                    types.add(desc['type'])
                
                if len(types) > 1:
                    merged['stats']['conflicts'].append({
                        'entity': entity_name,
                        'conflict_type': 'entity_type',
                        'values': list(types)
                    })
        
        # Second pass: Merge relationships
        relationship_set = set()
        
        for i, graph in enumerate(graphs):
            source = sources[i]
            
            for rel in graph.get('relationships', []):
                # Normalize entity names
                source_entity = self._find_matching_entity(rel['source'], merged['entities'].keys()) or rel['source']
                target_entity = self._find_matching_entity(rel['target'], merged['entities'].keys()) or rel['target']
                
                # Create relationship key for deduplication
                rel_key = (source_entity, rel.get('type', 'RELATES_TO'), target_entity)
                
                if rel_key not in relationship_set:
                    relationship_set.add(rel_key)
                    merged['relationships'].append({
                        'source': source_entity,
                        'target': target_entity,
                        'type': rel.get('type', 'RELATES_TO'),
                        'description': rel.get('description', ''),
                        'sources': [source]
                    })
                else:
                    # Update source attribution for existing relationship
                    for merged_rel in merged['relationships']:
                        if (merged_rel['source'] == source_entity and 
                            merged_rel['target'] == target_entity and
                            merged_rel['type'] == rel.get('type', 'RELATES_TO')):
                            if source not in merged_rel['sources']:
                                merged_rel['sources'].append(source)
                            break
        
        # Calculate statistics
        merged['stats']['total_entities'] = len(merged['entities'])
        merged['stats']['total_relationships'] = len(merged['relationships'])
        
        # Count shared vs unique entities
        for entity_name, entity_data in merged['entities'].items():
            if len(entity_data['sources']) > 1:
                merged['stats']['shared_entities'] += 1
            else:
                merged['stats']['unique_entities'] += 1
        
        return merged
    
    def compare_graphs(self, graph1: Dict, graph2: Dict, source1: str = "Document 1", source2: str = "Document 2") -> Dict:
        """
        Compare two knowledge graphs and identify differences
        
        Returns:
            Comparison results with unique and shared elements
        """
        comparison = {
            'source1': source1,
            'source2': source2,
            'shared': {
                'entities': [],
                'relationships': []
            },
            'unique_to_source1': {
                'entities': [],
                'relationships': []
            },
            'unique_to_source2': {
                'entities': [],
                'relationships': []
            },
            'similarity_metrics': {}
        }
        
        # Get entity sets
        entities1 = {e['name'] for e in graph1.get('entities', [])}
        entities2 = {e['name'] for e in graph2.get('entities', [])}
        
        # Find shared and unique entities with fuzzy matching
        matched_pairs = set()
        
        for e1 in entities1:
            match = self._find_matching_entity(e1, entities2)
            if match:
                comparison['shared']['entities'].append({
                    'entity': e1,
                    'matched_with': match,
                    'similarity': difflib.SequenceMatcher(None, e1, match).ratio()
                })
                matched_pairs.add((e1, match))
            else:
                comparison['unique_to_source1']['entities'].append(e1)
        
        # Find entities unique to source2
        for e2 in entities2:
            if not any(e2 == match for _, match in matched_pairs):
                if not self._find_matching_entity(e2, entities1):
                    comparison['unique_to_source2']['entities'].append(e2)
        
        # Compare relationships
        rels1 = {(r['source'], r.get('type', 'RELATES_TO'), r['target']) 
                 for r in graph1.get('relationships', [])}
        rels2 = {(r['source'], r.get('type', 'RELATES_TO'), r['target']) 
                 for r in graph2.get('relationships', [])}
        
        comparison['shared']['relationships'] = list(rels1 & rels2)
        comparison['unique_to_source1']['relationships'] = list(rels1 - rels2)
        comparison['unique_to_source2']['relationships'] = list(rels2 - rels1)
        
        # Calculate similarity metrics
        total_entities = len(entities1 | entities2)
        shared_entities = len(comparison['shared']['entities'])
        
        total_rels = len(rels1 | rels2)
        shared_rels = len(comparison['shared']['relationships'])
        
        comparison['similarity_metrics'] = {
            'entity_overlap': shared_entities / total_entities if total_entities > 0 else 0,
            'relationship_overlap': shared_rels / total_rels if total_rels > 0 else 0,
            'jaccard_entities': len(entities1 & entities2) / len(entities1 | entities2) if entities1 | entities2 else 0,
            'jaccard_relationships': len(rels1 & rels2) / len(rels1 | rels2) if rels1 | rels2 else 0
        }
        
        return comparison
    
    def create_diff_visualization(self, comparison: Dict) -> Dict:
        """
        Create visualization data for graph differences
        """
        viz_data = {
            'entities': [],
            'relationships': [],
            'legend': {
                'shared': '#95A5A6',
                'unique_source1': '#3498DB',
                'unique_source2': '#E74C3C'
            }
        }
        
        # Add shared entities
        for shared in comparison['shared']['entities']:
            viz_data['entities'].append({
                'name': shared['entity'],
                'type': 'Shared',
                'color': viz_data['legend']['shared'],
                'sources': ['both']
            })
        
        # Add unique entities from source1
        for entity in comparison['unique_to_source1']['entities']:
            viz_data['entities'].append({
                'name': entity,
                'type': 'Unique',
                'color': viz_data['legend']['unique_source1'],
                'sources': [comparison['source1']]
            })
        
        # Add unique entities from source2
        for entity in comparison['unique_to_source2']['entities']:
            viz_data['entities'].append({
                'name': entity,
                'type': 'Unique',
                'color': viz_data['legend']['unique_source2'],
                'sources': [comparison['source2']]
            })
        
        # Add relationships with color coding
        for rel in comparison['shared']['relationships']:
            viz_data['relationships'].append({
                'source': rel[0],
                'target': rel[2],
                'type': rel[1],
                'color': viz_data['legend']['shared']
            })
        
        for rel in comparison['unique_to_source1']['relationships']:
            viz_data['relationships'].append({
                'source': rel[0],
                'target': rel[2],
                'type': rel[1],
                'color': viz_data['legend']['unique_source1']
            })
        
        for rel in comparison['unique_to_source2']['relationships']:
            viz_data['relationships'].append({
                'source': rel[0],
                'target': rel[2],
                'type': rel[1],
                'color': viz_data['legend']['unique_source2']
            })
        
        return viz_data
    
    def _find_matching_entity(self, entity: str, entity_list: Set[str]) -> Optional[str]:
        """
        Find matching entity using fuzzy string matching
        """
        best_match = None
        best_score = 0
        
        for candidate in entity_list:
            # Exact match
            if entity.lower() == candidate.lower():
                return candidate
            
            # Fuzzy match
            score = difflib.SequenceMatcher(None, entity.lower(), candidate.lower()).ratio()
            if score > self.similarity_threshold and score > best_score:
                best_match = candidate
                best_score = score
        
        return best_match
    
    def detect_contradictions(self, merged_graph: Dict) -> List[Dict]:
        """
        Detect potential contradictions in merged graph
        """
        contradictions = []
        
        # Check for conflicting relationship types between same entities
        rel_map = defaultdict(list)
        
        for rel in merged_graph.get('relationships', []):
            key = (rel['source'], rel['target'])
            rel_map[key].append(rel)
        
        for (source, target), rels in rel_map.items():
            if len(rels) > 1:
                types = set(r.get('type', 'RELATES_TO') for r in rels)
                if len(types) > 1:
                    # Check if types are contradictory
                    if self._are_contradictory(types):
                        contradictions.append({
                            'type': 'relationship_conflict',
                            'entities': [source, target],
                            'conflicting_types': list(types),
                            'sources': list(set(sum([r.get('sources', []) for r in rels], [])))
                        })
        
        return contradictions
    
    def _are_contradictory(self, relationship_types: Set[str]) -> bool:
        """
        Check if relationship types are contradictory
        """
        contradictory_pairs = [
            ('SUPPORTS', 'OPPOSES'),
            ('LOVES', 'HATES'),
            ('AGREES_WITH', 'DISAGREES_WITH'),
            ('ALLY_OF', 'ENEMY_OF')
        ]
        
        types_lower = {t.lower() for t in relationship_types}
        
        for pair in contradictory_pairs:
            if pair[0].lower() in types_lower and pair[1].lower() in types_lower:
                return True
        
        return False