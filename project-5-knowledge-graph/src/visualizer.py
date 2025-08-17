from pyvis.network import Network
import tempfile
from typing import Dict, List, Optional
import random

class GraphVisualizer:
    def __init__(self):
        self.color_map = {
            'Person': '#FF6B6B',
            'Organization': '#4ECDC4',
            'Technology': '#45B7D1',
            'Concept': '#96CEB4',
            'Location': '#FFEAA7',
            'Product': '#DDA0DD',
            'Default': '#95A5A6'
        }
        
        self.edge_color_map = {
            'USES': '#3498db',
            'DEVELOPS': '#2ecc71',
            'PARTNERS_WITH': '#f39c12',
            'LOCATED_IN': '#e74c3c',
            'WORKS_ON': '#9b59b6',
            'RELATES_TO': '#95a5a6'
        }
    
    def create_network_graph(self, graph_data: Dict, height: str = "600px", width: str = "100%") -> str:
        net = Network(
            height=height,
            width=width,
            bgcolor="#222222",
            font_color="white",
            directed=True
        )
        
        net.barnes_hut(
            gravity=-80000,
            central_gravity=0.3,
            spring_length=250,
            spring_strength=0.01,
            damping=0.09
        )
        
        added_nodes = set()
        for entity in graph_data['entities']:
            node_id = entity['name']
            if node_id not in added_nodes:
                entity_type = entity.get('type', 'Default')
                color = self.color_map.get(entity_type, self.color_map['Default'])
                
                net.add_node(
                    node_id,
                    label=entity['name'],
                    title=f"<b>{entity['name']}</b><br>Type: {entity_type}<br>{entity.get('description', '')}",
                    color=color,
                    size=25
                )
                added_nodes.add(node_id)
        
        for rel in graph_data['relationships']:
            source = rel['source']
            target = rel['target']
            
            if source in added_nodes and target in added_nodes:
                rel_type = rel.get('type', 'RELATES_TO')
                edge_color = self.edge_color_map.get(rel_type, self.edge_color_map['RELATES_TO'])
                
                net.add_edge(
                    source,
                    target,
                    title=f"{rel_type}: {rel.get('description', '')}",
                    color=edge_color,
                    label=rel_type,
                    arrows="to",
                    smooth=True
                )
        
        net.set_options("""
        var options = {
            "nodes": {
                "borderWidth": 2,
                "shadow": true,
                "font": {
                    "size": 14,
                    "face": "Arial"
                }
            },
            "edges": {
                "arrows": {
                    "to": {
                        "enabled": true,
                        "scaleFactor": 0.5
                    }
                },
                "smooth": {
                    "type": "continuous"
                },
                "font": {
                    "size": 10,
                    "align": "middle"
                }
            },
            "physics": {
                "enabled": true,
                "stabilization": {
                    "iterations": 100
                }
            },
            "interaction": {
                "hover": true,
                "tooltipDelay": 200,
                "hideEdgesOnDrag": true
            }
        }
        """)
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w') as f:
            net.save_graph(f.name)
            return f.name
    
    def get_graph_stats(self, graph_data: Dict) -> Dict:
        entity_types = {}
        for entity in graph_data['entities']:
            entity_type = entity.get('type', 'Unknown')
            entity_types[entity_type] = entity_types.get(entity_type, 0) + 1
        
        relationship_types = {}
        for rel in graph_data['relationships']:
            rel_type = rel.get('type', 'RELATES_TO')
            relationship_types[rel_type] = relationship_types.get(rel_type, 0) + 1
        
        node_degrees = {}
        for rel in graph_data['relationships']:
            source = rel['source']
            target = rel['target']
            node_degrees[source] = node_degrees.get(source, 0) + 1
            node_degrees[target] = node_degrees.get(target, 0) + 1
        
        top_nodes = sorted(node_degrees.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            'total_entities': len(graph_data['entities']),
            'total_relationships': len(graph_data['relationships']),
            'entity_types': entity_types,
            'relationship_types': relationship_types,
            'top_connected_nodes': top_nodes
        }
    
    def filter_graph(self, graph_data: Dict, entity_types: List[str] = None, 
                    relationship_types: List[str] = None) -> Dict:
        filtered_entities = graph_data['entities']
        filtered_relationships = graph_data['relationships']
        
        if entity_types:
            filtered_entities = [e for e in filtered_entities if e.get('type') in entity_types]
            entity_names = {e['name'] for e in filtered_entities}
            filtered_relationships = [
                r for r in filtered_relationships 
                if r['source'] in entity_names and r['target'] in entity_names
            ]
        
        if relationship_types:
            filtered_relationships = [
                r for r in filtered_relationships 
                if r.get('type') in relationship_types
            ]
        
        return {
            'entities': filtered_entities,
            'relationships': filtered_relationships
        }