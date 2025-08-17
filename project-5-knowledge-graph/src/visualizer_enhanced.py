"""
Enhanced visualizer with real-time animations and 3D visualization
"""
import plotly.graph_objects as go
import numpy as np
from pyvis.network import Network
import tempfile
import os
import json
import colorsys
from typing import Dict, List, Optional, Tuple
import streamlit as st
from streamlit_agraph import agraph, Node, Edge, Config
import networkx as nx
from src.logger import logger

class EnhancedVisualizer:
    def __init__(self):
        self.color_map = {
            'Person': '#FF6B6B',
            'Organization': '#4ECDC4',
            'Technology': '#45B7D1',
            'Concept': '#FFA07A',
            'Location': '#98D8C8',
            'Product': '#F7DC6F',
            'Event': '#BB8FCE',
            'Document': '#85C1E2',
            'Unknown': '#95A5A6'
        }
        
        # Animation settings
        self.animation_duration = 500  # ms
        self.node_appear_duration = 200  # ms
        
    def create_animated_graph(self, graph_data: Dict, height: str = "600px") -> None:
        """
        Create an animated graph using streamlit-agraph for real-time updates
        """
        nodes = []
        edges = []
        
        # Create nodes with animation properties
        for entity in graph_data.get('entities', []):
            node_type = entity.get('type', 'Unknown')
            nodes.append(Node(
                id=entity['name'],
                label=entity['name'],
                size=25,
                color=self.color_map.get(node_type, self.color_map['Unknown']),
                title=f"{entity.get('description', '')}",
                font={'size': 12},
                physics=True
            ))
        
        # Create edges with animation
        for rel in graph_data.get('relationships', []):
            if rel['source'] and rel['target']:
                edges.append(Edge(
                    source=rel['source'],
                    target=rel['target'],
                    label=rel.get('type', 'RELATES_TO'),
                    color={'color': '#888888', 'opacity': 0.6},
                    smooth={'enabled': True, 'type': 'curvedCW', 'roundness': 0.2}
                ))
        
        # Configuration for physics and animation
        config = Config(
            width="100%",
            height=height,
            directed=True,
            physics=True,
            hierarchical=False,
            nodeHighlightBehavior=True,
            highlightColor="#F7DC6F",
            collapsible=False,
            node={
                'labelProperty': 'label',
                'renderLabel': True,
                'fontSize': 12,
                'fontColor': '#000000'
            },
            link={
                'labelProperty': 'label', 
                'renderLabel': True,
                'fontSize': 10,
                'fontColor': '#666666'
            }
        )
        
        # Render the animated graph
        return agraph(nodes=nodes, edges=edges, config=config)
    
    def create_3d_graph(self, graph_data: Dict) -> go.Figure:
        """
        Create a 3D network graph using Plotly
        """
        # Create NetworkX graph for layout calculation
        G = nx.Graph()
        
        # Add nodes and edges to NetworkX
        for entity in graph_data.get('entities', []):
            G.add_node(entity['name'], type=entity.get('type', 'Unknown'))
        
        for rel in graph_data.get('relationships', []):
            if rel['source'] in G.nodes and rel['target'] in G.nodes:
                G.add_edge(rel['source'], rel['target'], type=rel.get('type', 'RELATES_TO'))
        
        # Calculate 3D layout using spring layout
        pos = nx.spring_layout(G, dim=3, k=2, iterations=50)
        
        # Extract node positions
        node_x = []
        node_y = []
        node_z = []
        node_text = []
        node_colors = []
        
        for node in G.nodes():
            x, y, z = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_z.append(z)
            node_text.append(f"{node}<br>Type: {G.nodes[node].get('type', 'Unknown')}")
            node_type = G.nodes[node].get('type', 'Unknown')
            node_colors.append(self.color_map.get(node_type, self.color_map['Unknown']))
        
        # Create edge traces
        edge_x = []
        edge_y = []
        edge_z = []
        
        for edge in G.edges():
            x0, y0, z0 = pos[edge[0]]
            x1, y1, z1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
            edge_z.extend([z0, z1, None])
        
        # Create edge trace
        edge_trace = go.Scatter3d(
            x=edge_x, y=edge_y, z=edge_z,
            line=dict(width=2, color='#888'),
            hoverinfo='none',
            mode='lines',
            showlegend=False
        )
        
        # Create node trace
        node_trace = go.Scatter3d(
            x=node_x, y=node_y, z=node_z,
            mode='markers+text',
            hoverinfo='text',
            text=[node for node in G.nodes()],
            textposition="top center",
            hovertext=node_text,
            showlegend=False,
            marker=dict(
                showscale=False,
                size=10,
                color=node_colors,
                line=dict(width=2, color='white')
            )
        )
        
        # Create figure
        fig = go.Figure(data=[edge_trace, node_trace])
        
        # Update layout for better 3D visualization
        fig.update_layout(
            title="3D Knowledge Graph Visualization",
            titlefont_size=16,
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20, l=5, r=5, t=40),
            scene=dict(
                xaxis=dict(showbackground=False, showticklabels=False, title=''),
                yaxis=dict(showbackground=False, showticklabels=False, title=''),
                zaxis=dict(showbackground=False, showticklabels=False, title=''),
                camera=dict(
                    eye=dict(x=1.5, y=1.5, z=1.5),
                    center=dict(x=0, y=0, z=0),
                    up=dict(x=0, y=0, z=1)
                )
            ),
            autosize=True,
            height=700,
            scene_dragmode='orbit',
            scene_camera_projection_type='perspective'
        )
        
        # Add animation frames for rotation
        frames = []
        for angle in range(0, 360, 10):
            rad = np.radians(angle)
            camera = dict(
                eye=dict(
                    x=1.5 * np.cos(rad),
                    y=1.5 * np.sin(rad),
                    z=1.5
                ),
                center=dict(x=0, y=0, z=0),
                up=dict(x=0, y=0, z=1)
            )
            frames.append(go.Frame(layout=dict(scene_camera=camera)))
        
        fig.frames = frames
        
        # Add play/pause button for rotation
        fig.update_layout(
            updatemenus=[
                dict(
                    type="buttons",
                    showactive=False,
                    buttons=[
                        dict(
                            label="▶ Rotate",
                            method="animate",
                            args=[None, {
                                "frame": {"duration": 50, "redraw": True},
                                "fromcurrent": True,
                                "mode": "immediate",
                                "transition": {"duration": 50}
                            }]
                        ),
                        dict(
                            label="⏸ Pause",
                            method="animate",
                            args=[[None], {
                                "frame": {"duration": 0, "redraw": False},
                                "mode": "immediate",
                                "transition": {"duration": 0}
                            }]
                        )
                    ],
                    direction="left",
                    pad={"r": 10, "t": 70},
                    x=0.1,
                    xanchor="right",
                    y=1,
                    yanchor="top"
                )
            ]
        )
        
        return fig
    
    def create_timeline_view(self, graph_data: Dict, chunks_metadata: List[Dict]) -> go.Figure:
        """
        Create a timeline view showing entity appearance over document progression
        """
        # Track when entities first appear
        entity_timeline = {}
        chunk_entities = []
        
        for i, chunk_meta in enumerate(chunks_metadata):
            chunk_entities.append(set())
            if 'entities' in chunk_meta:
                for entity in chunk_meta['entities']:
                    entity_name = entity['name']
                    chunk_entities[i].add(entity_name)
                    if entity_name not in entity_timeline:
                        entity_timeline[entity_name] = i
        
        # Create timeline visualization
        fig = go.Figure()
        
        # Add traces for each entity type
        entity_types = {}
        for entity in graph_data.get('entities', []):
            entity_type = entity.get('type', 'Unknown')
            if entity_type not in entity_types:
                entity_types[entity_type] = []
            
            if entity['name'] in entity_timeline:
                entity_types[entity_type].append({
                    'name': entity['name'],
                    'chunk': entity_timeline[entity['name']],
                    'description': entity.get('description', '')
                })
        
        # Create scatter plot for timeline
        for entity_type, entities in entity_types.items():
            if entities:
                x = [e['chunk'] for e in entities]
                y = [entity_type] * len(entities)
                text = [e['name'] for e in entities]
                hover = [f"{e['name']}<br>First appears in chunk {e['chunk']}<br>{e['description'][:100]}..." 
                        for e in entities]
                
                fig.add_trace(go.Scatter(
                    x=x, y=y,
                    mode='markers+text',
                    name=entity_type,
                    text=text,
                    hovertext=hover,
                    hoverinfo='text',
                    textposition='top center',
                    marker=dict(
                        size=10,
                        color=self.color_map.get(entity_type, self.color_map['Unknown']),
                        line=dict(width=2, color='white')
                    ),
                    textfont=dict(size=9)
                ))
        
        fig.update_layout(
            title="Entity Timeline: When Entities First Appear in Document",
            xaxis_title="Document Chunk",
            yaxis_title="Entity Type",
            hovermode='closest',
            showlegend=True,
            height=500,
            xaxis=dict(
                showgrid=True,
                zeroline=True,
                showline=True,
                linewidth=2,
                linecolor='black',
                gridcolor='lightgray'
            ),
            yaxis=dict(
                showgrid=True,
                zeroline=True,
                showline=True,
                linewidth=2,
                linecolor='black',
                gridcolor='lightgray'
            )
        )
        
        return fig
    
    def create_incremental_update(self, current_graph: Dict, new_entities: List, new_relationships: List) -> Dict:
        """
        Create an incremental graph update for smooth animation
        """
        # Copy current graph
        updated_graph = {
            'entities': list(current_graph.get('entities', [])),
            'relationships': list(current_graph.get('relationships', [])),
            'stats': current_graph.get('stats', {})
        }
        
        # Add new entities with animation flag
        for entity in new_entities:
            entity['_new'] = True  # Flag for animation
            updated_graph['entities'].append(entity)
        
        # Add new relationships with animation flag
        for rel in new_relationships:
            rel['_new'] = True  # Flag for animation
            updated_graph['relationships'].append(rel)
        
        # Update stats
        updated_graph['stats']['total_entities'] = len(updated_graph['entities'])
        updated_graph['stats']['total_relationships'] = len(updated_graph['relationships'])
        
        return updated_graph
    
    def get_graph_metrics(self, graph_data: Dict) -> Dict:
        """
        Calculate advanced graph metrics for display
        """
        G = nx.Graph()
        
        # Build NetworkX graph
        for entity in graph_data.get('entities', []):
            G.add_node(entity['name'])
        
        for rel in graph_data.get('relationships', []):
            if rel['source'] in G.nodes and rel['target'] in G.nodes:
                G.add_edge(rel['source'], rel['target'])
        
        metrics = {}
        
        if G.number_of_nodes() > 0:
            # Basic metrics
            metrics['nodes'] = G.number_of_nodes()
            metrics['edges'] = G.number_of_edges()
            metrics['density'] = nx.density(G)
            
            # Centrality metrics
            if G.number_of_nodes() > 1:
                degree_centrality = nx.degree_centrality(G)
                top_nodes = sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:5]
                metrics['top_central_nodes'] = top_nodes
                
                # Connected components
                metrics['connected_components'] = nx.number_connected_components(G)
                
                # Average clustering coefficient
                metrics['avg_clustering'] = nx.average_clustering(G)
            
            # Degree distribution
            degrees = [d for n, d in G.degree()]
            if degrees:
                metrics['avg_degree'] = sum(degrees) / len(degrees)
                metrics['max_degree'] = max(degrees)
                metrics['min_degree'] = min(degrees)
        
        return metrics