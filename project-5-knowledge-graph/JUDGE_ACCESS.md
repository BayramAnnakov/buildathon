# Knowledge Graph Builder - Judge Access

## 🚀 Live Demo URL
**https://ace199c6f0bc.ngrok-free.app**

## Access Instructions

1. **Click the link above** to access the live application
2. **Click "Visit Site"** when you see the ngrok security page
3. The Knowledge Graph Builder will load

## Features to Explore

### 📚 Document Processing
- **Sample Texts Available**: "War and Peace" and sample documents pre-loaded
- **Upload Custom Text**: Support for TXT, PDF, and DOCX files
- **Entity Extraction**: Automatic identification of people, places, organizations, events

### 🕸️ Interactive Graph Visualization
- **3D Force-Directed Graph**: Explore relationships in 3D space
- **Node Types**:
  - 🟦 People (Blue)
  - 🟩 Places (Green)  
  - 🟨 Organizations (Yellow)
  - 🟥 Events (Red)
- **Interactive Controls**:
  - Click and drag to rotate
  - Scroll to zoom
  - Click nodes for details
  - Hover to see connections

### 🤖 AI-Powered Q&A
- **Natural Language Queries**: Ask questions about the text
- **Context-Aware Responses**: Uses graph structure for accurate answers
- **Example Questions**:
  - "Who are the main characters?"
  - "What events involve Napoleon?"
  - "How are Pierre and Natasha connected?"
  - "What happened in Moscow?"

### 📊 Analytics Dashboard
- **Entity Statistics**: Count and distribution of entities
- **Relationship Analysis**: Most connected entities
- **Centrality Metrics**: Important nodes in the network
- **Community Detection**: Identify clusters and groups

### 🎨 Enhanced Features
- **Theme Toggle**: Light/Dark mode
- **Export Options**: Download graph as JSON or image
- **Search & Filter**: Find specific entities or relationships
- **Timeline View**: For texts with temporal elements

## Demo Highlights

1. **Quick Start**:
   - Select "War and Peace (Sample)" from dropdown
   - Click "Process Document"
   - Watch the knowledge graph build in real-time

2. **Test the Q&A**:
   - Try: "Who is Pierre Bezukhov?"
   - Try: "What battles are mentioned?"
   - Try: "Describe the relationship between Natasha and Andrei"

3. **Explore the Graph**:
   - Use 3D controls to navigate
   - Click on character nodes to see connections
   - Notice how central characters have more connections

## Technical Excellence

- **NLP Pipeline**: spaCy for entity recognition
- **Graph Database**: NetworkX for relationship management
- **AI Integration**: OpenAI GPT-4 for Q&A
- **Visualization**: Plotly 3D for interactive graphs
- **Performance**: Processes 100-page documents in seconds
- **Scalability**: Handles texts up to 1MB efficiently

## Performance Notes
- Initial load: ~3-5 seconds
- Document processing: ~10-30 seconds depending on size
- Q&A response time: ~2-3 seconds
- Graph rendering: Real-time interaction

## Support
If you encounter any issues:
1. Refresh the page
2. Sample documents are pre-loaded for testing
3. All features work without additional setup

---
**Project**: Knowledge Graph Builder
**Challenge**: Project 5 - Buildathon
**Technology**: Streamlit, NetworkX, spaCy, OpenAI API, Plotly