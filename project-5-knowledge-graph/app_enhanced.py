import streamlit as st
import os
from dotenv import load_dotenv
import tempfile
import time
import json
from src.document_processor import DocumentProcessor
from src.graph_builder import GraphBuilder
from src.visualizer import GraphVisualizer
from src.visualizer_enhanced import EnhancedVisualizer
from src.story_analyzer import StoryAnalyzer
from src.graph_merger import GraphMerger
from src.qa_engine import QAEngine
from src.logger import logger

load_dotenv()

st.set_page_config(
    page_title="Universal Knowledge Graph Builder - Enhanced",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced CSS with animations
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Animated gradient background */
    @keyframes gradient {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    .stApp {
        background: linear-gradient(-45deg, #E8F4FD, #F0E6FF, #FFE6F0, #E6F7FF);
        background-size: 400% 400%;
        animation: gradient 15s ease infinite;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    
    /* Pulsing header */
    @keyframes pulse {
        0% { transform: scale(1); }
        50% { transform: scale(1.02); }
        100% { transform: scale(1); }
    }
    
    .main-header {
        font-size: clamp(2rem, 5vw, 2.5rem);
        font-weight: 700;
        background: linear-gradient(135deg, #667EEA 0%, #764BA2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 2rem 0 1rem 0;
        margin-bottom: 2rem;
        animation: pulse 3s ease-in-out infinite;
    }
    
    /* Animated cards */
    .stats-card {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        padding: 1.5rem;
        border-radius: 16px;
        margin: 0.75rem 0;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .stats-card:hover {
        transform: translateY(-5px) scale(1.02);
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.15);
    }
    
    /* Glowing buttons */
    .stButton > button {
        background: linear-gradient(135deg, #667EEA, #764BA2);
        color: white !important;
        border: none;
        border-radius: 12px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        position: relative;
        overflow: hidden;
    }
    
    .stButton > button::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
        transition: left 0.5s;
    }
    
    .stButton > button:hover::before {
        left: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6);
    }
    
    /* Tab enhancements */
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 0.25rem;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667EEA, #764BA2) !important;
        color: white !important;
        border-radius: 10px;
    }
    
    /* Loading animation */
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    .loading-spinner {
        border: 4px solid rgba(102, 126, 234, 0.1);
        border-top: 4px solid #667EEA;
        border-radius: 50%;
        width: 40px;
        height: 40px;
        animation: spin 1s linear infinite;
        margin: 20px auto;
    }
    
    /* Node appearance animation */
    @keyframes nodeAppear {
        0% { 
            transform: scale(0);
            opacity: 0;
        }
        50% {
            transform: scale(1.2);
        }
        100% { 
            transform: scale(1);
            opacity: 1;
        }
    }
    
    .new-node {
        animation: nodeAppear 0.5s ease-out;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def init_components():
    logger.info("Initializing enhanced components...")
    components = {
        'processor': DocumentProcessor(),
        'builder': GraphBuilder(),
        'visualizer': GraphVisualizer(),
        'enhanced_viz': EnhancedVisualizer(),
        'story': StoryAnalyzer(),
        'merger': GraphMerger(),
        'qa': QAEngine()
    }
    logger.info("Enhanced components initialized successfully")
    return components

def create_real_time_animation(placeholder, graph_data, chunks_processed, total_chunks):
    """
    Create real-time graph building animation
    """
    with placeholder.container():
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"""
            <div style='text-align: center;'>
                <h3>🔨 Building Knowledge Graph...</h3>
                <p>Processing chunk {chunks_processed}/{total_chunks}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Show live graph if we have data
            if graph_data and graph_data.get('entities'):
                components = init_components()
                components['enhanced_viz'].create_animated_graph(graph_data, height="400px")
        
        with col2:
            st.metric("Entities Discovered", len(graph_data.get('entities', [])))
            st.metric("Relationships Found", len(graph_data.get('relationships', [])))
            st.metric("Progress", f"{(chunks_processed/total_chunks)*100:.1f}%")
            
            # Animated progress ring
            progress = chunks_processed / total_chunks
            st.markdown(f"""
            <svg width="100" height="100" style="margin: auto; display: block;">
                <circle cx="50" cy="50" r="40" stroke="#E5E7EB" stroke-width="8" fill="none"/>
                <circle cx="50" cy="50" r="40" 
                    stroke="url(#gradient)" 
                    stroke-width="8" 
                    fill="none"
                    stroke-dasharray="{251.2 * progress} 251.2"
                    stroke-linecap="round"
                    transform="rotate(-90 50 50)"/>
                <defs>
                    <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stop-color="#667EEA"/>
                        <stop offset="100%" stop-color="#764BA2"/>
                    </linearGradient>
                </defs>
                <text x="50" y="55" text-anchor="middle" font-size="20" font-weight="bold" fill="#667EEA">
                    {int(progress * 100)}%
                </text>
            </svg>
            """, unsafe_allow_html=True)

def main():
    logger.info("=== Starting enhanced app session ===")
    
    st.markdown("<h1 class='main-header'>🧠 Universal Knowledge Graph Builder</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #6B7280; font-size: 1.1rem;'>✨ Enhanced with Real-time Animations, 3D Visualization & Story Mode</p>", unsafe_allow_html=True)
    
    components = init_components()
    
    # Initialize session state
    if 'graph_data' not in st.session_state:
        st.session_state.graph_data = None
    if 'processing' not in st.session_state:
        st.session_state.processing = False
    if 'loaded_content' not in st.session_state:
        st.session_state.loaded_content = {}
    if 'source_info' not in st.session_state:
        st.session_state.source_info = []
    if 'visualization_mode' not in st.session_state:
        st.session_state.visualization_mode = '2D'
    if 'story_analysis' not in st.session_state:
        st.session_state.story_analysis = None
    if 'chunks_metadata' not in st.session_state:
        st.session_state.chunks_metadata = []
    
    with st.sidebar:
        st.header("🎯 Data Input")
        
        # API Key checks
        api_key = os.getenv('OPENAI_API_KEY')
        neo4j_uri = os.getenv('NEO4J_URI')
        
        if not api_key:
            st.warning("⚠️ OpenAI API key not configured")
            openai_key = st.text_input("Enter OpenAI API Key:", type="password")
            if openai_key:
                os.environ['OPENAI_API_KEY'] = openai_key
                st.rerun()
        else:
            st.success("✅ OpenAI API configured")
        
        if not neo4j_uri:
            st.info("ℹ️ Neo4j not configured (using in-memory mode)")
        else:
            st.success("✅ Neo4j configured")
        
        st.divider()
        
        # Enhanced input options
        input_type = st.radio(
            "Choose input type:", 
            ["📄 Single Document", "📚 Multiple Documents", "🌐 Enter URL", "📝 Use Sample Data"]
        )
        
        if input_type == "📄 Single Document":
            uploaded_file = st.file_uploader("Choose a TXT file", type=["txt"])
            if uploaded_file is not None:
                text_content = uploaded_file.read()
                if components['processor'].validate_input_size(text_content.decode('utf-8', errors='ignore')):
                    st.session_state.loaded_content[uploaded_file.name] = text_content
                    if uploaded_file.name not in st.session_state.source_info:
                        st.session_state.source_info.append(uploaded_file.name)
                    st.success(f"✅ Loaded: {uploaded_file.name}")
                else:
                    st.error("❌ File too large (>100 MB)")
        
        elif input_type == "📚 Multiple Documents":
            uploaded_files = st.file_uploader(
                "Choose multiple TXT files", 
                type=["txt"], 
                accept_multiple_files=True
            )
            if uploaded_files:
                for uploaded_file in uploaded_files:
                    text_content = uploaded_file.read()
                    if components['processor'].validate_input_size(text_content.decode('utf-8', errors='ignore')):
                        st.session_state.loaded_content[uploaded_file.name] = text_content
                        if uploaded_file.name not in st.session_state.source_info:
                            st.session_state.source_info.append(uploaded_file.name)
                
                if st.session_state.loaded_content:
                    st.success(f"✅ Loaded {len(st.session_state.loaded_content)} documents")
        
        elif input_type == "🌐 Enter URL":
            url_input = st.text_input("Enter URL:")
            if url_input and st.button("Fetch Content"):
                with st.spinner("Fetching content..."):
                    try:
                        processed = components['processor'].process_url(url_input)
                        st.session_state.loaded_content[url_input] = processed['content'].encode('utf-8')
                        if url_input not in st.session_state.source_info:
                            st.session_state.source_info.append(url_input)
                        st.success(f"✅ Content fetched from URL")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
        
        else:  # Sample data
            if st.button("Load Sample Data"):
                sample_path = "data/sample.txt"
                if os.path.exists(sample_path):
                    with open(sample_path, 'rb') as f:
                        text_content = f.read()
                    st.session_state.loaded_content["Sample: AI in Healthcare"] = text_content
                    if "Sample: AI in Healthcare" not in st.session_state.source_info:
                        st.session_state.source_info.append("Sample: AI in Healthcare")
                    st.success("✅ Sample data loaded")
        
        # Show loaded content
        if st.session_state.loaded_content:
            st.info(f"📚 {len(st.session_state.loaded_content)} document(s) loaded")
            for source in st.session_state.source_info:
                st.caption(f"• {source}")
        
        # Enhanced build options
        if st.session_state.loaded_content:
            st.divider()
            st.subheader("⚙️ Processing Options")
            
            enable_animation = st.checkbox("Enable real-time animation", value=True)
            enable_3d = st.checkbox("Enable 3D visualization", value=True)
            enable_story = st.checkbox("Enable Story Mode (for literature)", value=False)
            
            if st.button("🚀 Build Knowledge Graph", type="primary", disabled=st.session_state.processing):
                st.session_state.processing = True
                process_documents(components, enable_animation, enable_3d, enable_story)
    
    # Main content area
    if st.session_state.graph_data:
        display_graph_results(components)
    else:
        display_welcome_screen()

def process_documents(components, enable_animation, enable_3d, enable_story):
    """
    Process documents with enhanced features
    """
    import hashlib
    
    # Create animation placeholder
    if enable_animation:
        animation_placeholder = st.empty()
    
    all_graphs = []
    all_sources = []
    
    # Process each document
    for source, content in st.session_state.loaded_content.items():
        logger.info(f"Processing: {source}")
        
        # Calculate document hash
        doc_hash = hashlib.sha256(content).hexdigest()
        
        # Check if already processed in Neo4j
        if components['builder'].driver and components['builder'].check_if_processed(doc_hash):
            st.info(f"📚 Found existing graph for {source} in database!")
            
            # Retrieve existing graph from Neo4j
            graph_data = components['builder'].get_graph_from_neo4j()
            
            # Still process chunks for story mode if needed
            if enable_story:
                processed_doc = components['processor'].process_text_file(content)
                st.session_state.chunks_metadata.append({
                    'source': source,
                    'chunks': processed_doc['chunks']
                })
        else:
            # Process document
            processed_doc = components['processor'].process_text_file(content)
            chunks = processed_doc['chunks']
            st.session_state.chunks_metadata.append({
                'source': source,
                'chunks': chunks
            })
            
            # Build graph with real-time updates
            if enable_animation:
                graph_data = build_with_animation(
                    components, 
                    chunks, 
                    animation_placeholder, 
                    source
                )
            else:
                with st.spinner(f"Processing {source}..."):
                    graph_data = components['builder'].build_graph_from_chunks(
                        chunks, 
                        use_parallel=len(chunks) > 5
                    )
            
            # Store in Neo4j if available
            if components['builder'].driver:
                components['builder'].store_in_neo4j(graph_data)
                components['builder'].store_document_hash(doc_hash, source)
        
        all_graphs.append(graph_data)
        all_sources.append(source)
    
    # Merge graphs if multiple documents
    if len(all_graphs) > 1:
        st.info("🔄 Merging knowledge graphs...")
        merged_graph = components['merger'].merge_graphs(all_graphs, all_sources)
        st.session_state.graph_data = merged_graph
        st.success(f"✅ Merged {len(all_graphs)} graphs successfully!")
    else:
        st.session_state.graph_data = all_graphs[0]
    
    # Story analysis if enabled
    if enable_story and st.session_state.chunks_metadata:
        with st.spinner("📖 Analyzing narrative structure..."):
            story_analysis = components['story'].analyze_narrative_arc(
                st.session_state.chunks_metadata[0]['chunks']
            )
            st.session_state.story_analysis = story_analysis
    
    # Update QA engine
    components['qa'].set_in_memory_graph(st.session_state.graph_data)
    
    st.session_state.processing = False
    st.rerun()

def build_with_animation(components, chunks, placeholder, source):
    """
    Build graph with real-time animation updates
    """
    total_chunks = len(chunks)
    current_graph = {'entities': [], 'relationships': [], 'stats': {}}
    
    for i, chunk in enumerate(chunks):
        # Extract entities and relationships for this chunk
        extracted = components['builder'].extract_entities_and_relationships(chunk['text'])
        
        # Update current graph
        current_graph = components['enhanced_viz'].create_incremental_update(
            current_graph,
            extracted['entities'],
            extracted['relationships']
        )
        
        # Update animation
        create_real_time_animation(
            placeholder, 
            current_graph, 
            i + 1, 
            total_chunks
        )
        
        # Small delay for visual effect
        time.sleep(0.1)
    
    return current_graph

def display_graph_results(components):
    """
    Display graph results with enhanced visualizations
    """
    graph_data = st.session_state.graph_data
    
    # Ensure stats exist
    if 'stats' not in graph_data:
        graph_data['stats'] = {
            'total_entities': len(graph_data.get('entities', [])),
            'total_relationships': len(graph_data.get('relationships', [])),
            'chunks_processed': 0
        }
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Entities", graph_data['stats'].get('total_entities', len(graph_data.get('entities', []))))
    with col2:
        st.metric("Total Relationships", graph_data['stats'].get('total_relationships', len(graph_data.get('relationships', []))))
    with col3:
        st.metric("Documents Processed", len(st.session_state.source_info))
    with col4:
        if 'shared_entities' in graph_data.get('stats', {}):
            st.metric("Shared Entities", graph_data['stats']['shared_entities'])
        else:
            entities_count = len(graph_data.get('entities', []))
            relationships_count = len(graph_data.get('relationships', []))
            density = relationships_count / (entities_count ** 2) if entities_count > 0 else 0
            st.metric("Graph Density", f"{density:.3f}")
    
    # Enhanced tabs
    tabs = ["📊 Knowledge Graph", "🎮 3D Visualization", "📖 Story Mode", "🔍 Compare", "💬 Q&A", "📈 Analytics"]
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(tabs)
    
    with tab1:
        display_2d_graph(components, graph_data)
    
    with tab2:
        display_3d_graph(components, graph_data)
    
    with tab3:
        display_story_mode(components, graph_data)
    
    with tab4:
        display_comparison_mode(components)
    
    with tab5:
        display_qa_interface(components, graph_data)
    
    with tab6:
        display_analytics(components, graph_data)

def display_2d_graph(components, graph_data):
    """
    Display 2D interactive graph
    """
    st.subheader("Interactive Knowledge Graph")
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        st.markdown("### Filters")
        entity_types = list(set(e.get('type', 'Unknown') for e in graph_data['entities']))
        selected_entities = st.multiselect("Entity Types:", entity_types, default=entity_types)
        
        rel_types = list(set(r.get('type', 'RELATES_TO') for r in graph_data['relationships']))
        selected_rels = st.multiselect("Relationship Types:", rel_types, default=rel_types)
    
    with col1:
        # Use original visualizer with proper height
        filtered_data = components['visualizer'].filter_graph(
            graph_data, selected_entities, selected_rels
        )
        
        # Create visualization with proper size
        if filtered_data['entities']:
            with st.spinner("Generating visualization..."):
                try:
                    html_file = components['visualizer'].create_network_graph(filtered_data, height="700px")
                    
                    with open(html_file, 'r', encoding='utf-8') as f:
                        html_content = f.read()
                    
                    st.components.v1.html(html_content, height=700, scrolling=True)
                    
                    if os.path.exists(html_file):
                        os.unlink(html_file)
                except Exception as e:
                    st.error(f"Error generating visualization: {str(e)}")
        else:
            st.info("No data to visualize.")

def display_3d_graph(components, graph_data):
    """
    Display 3D visualization
    """
    st.subheader("🎮 3D Knowledge Graph Explorer")
    
    if len(graph_data.get('entities', [])) > 0:
        fig = components['enhanced_viz'].create_3d_graph(graph_data)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data to visualize in 3D")

def display_story_mode(components, graph_data):
    """
    Display story analysis
    """
    st.subheader("📖 Story Mode Analysis")
    
    if st.session_state.story_analysis:
        analysis = st.session_state.story_analysis
        
        # Narrative arc
        st.markdown("### 🎭 Narrative Arc")
        for stage in analysis.get('stages', []):
            with st.expander(f"{stage['name']} (Chunks {stage['chunk_range'][0]}-{stage['chunk_range'][1]})"):
                st.write(f"**Summary:** {stage.get('summary', 'N/A')}")
                st.write(f"**Key Entities:** {', '.join(stage.get('key_entities', []))}")
                st.write(f"**Dominant Emotion:** {stage.get('dominant_emotion', 'N/A')}")
        
        # Character tracking
        st.markdown("### 👥 Character Analysis")
        main_characters = [e['name'] for e in graph_data['entities'] if e.get('type') == 'Person'][:10]
        
        if main_characters:
            selected_character = st.selectbox("Select a character to track:", main_characters)
            if st.button("Analyze Character Journey"):
                journey = components['story'].track_character_journey(graph_data, selected_character)
                
                st.metric("Importance Score", journey['importance_score'])
                st.write(f"**Key Interactions:** {journey['key_interactions']}")
                st.write(f"**Relationship Types:** {list(journey.get('relationship_types', {}).keys())}")
    else:
        st.info("Enable Story Mode and reprocess to see narrative analysis")

def display_comparison_mode(components):
    """
    Display document comparison
    """
    st.subheader("🔍 Document Comparison")
    
    if len(st.session_state.source_info) > 1:
        col1, col2 = st.columns(2)
        
        with col1:
            source1 = st.selectbox("Select first document:", st.session_state.source_info)
        
        with col2:
            source2 = st.selectbox("Select second document:", 
                                  [s for s in st.session_state.source_info if s != source1])
        
        if st.button("Compare Documents"):
            st.info("Comparison feature would show differences here")
            # Implement comparison visualization
    else:
        st.info("Load multiple documents to enable comparison")

def display_qa_interface(components, graph_data):
    """
    Display Q&A interface
    """
    st.subheader("💬 Natural Language Q&A")
    
    col1, col2 = st.columns([2, 1])
    
    with col2:
        st.markdown("### 💡 Suggested Questions")
        suggestions = components['qa'].suggest_questions(graph_data)
        for i, suggestion in enumerate(suggestions[:5]):
            if st.button(suggestion, key=f"sugg_{i}"):
                st.session_state.current_question = suggestion
    
    with col1:
        question = st.text_input(
            "Ask a question about the knowledge graph:",
            value=st.session_state.get('current_question', ''),
            placeholder="e.g., What are the main themes?"
        )
        
        if question:
            with st.spinner("Searching knowledge graph..."):
                answer = components['qa'].answer_question(question)
                st.markdown("### Answer:")
                st.markdown(answer)

def display_analytics(components, graph_data):
    """
    Display graph analytics
    """
    st.subheader("📈 Graph Analytics")
    
    metrics = components['enhanced_viz'].get_graph_metrics(graph_data)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Graph Density", f"{metrics.get('density', 0):.3f}")
        st.metric("Connected Components", metrics.get('connected_components', 0))
    
    with col2:
        st.metric("Average Degree", f"{metrics.get('avg_degree', 0):.2f}")
        st.metric("Max Degree", metrics.get('max_degree', 0))
    
    with col3:
        st.metric("Clustering Coefficient", f"{metrics.get('avg_clustering', 0):.3f}")
        st.metric("Min Degree", metrics.get('min_degree', 0))
    
    # Top central nodes
    st.markdown("### 🎯 Most Connected Entities")
    if 'top_central_nodes' in metrics:
        for node, centrality in metrics['top_central_nodes']:
            st.write(f"• **{node}**: {centrality:.3f} centrality score")

def display_welcome_screen():
    """
    Display welcome screen with instructions
    """
    # Center the welcome message
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## 👋 Welcome to the Enhanced Knowledge Graph Builder!")
        st.markdown("*Transform your documents into interactive, animated knowledge graphs with AI*")
    
    st.markdown("---")
    
    # Feature columns
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### ✨ New Features")
        st.markdown("""
        - 🎬 Real-time graph animation
        - 🎮 3D visualization
        - 📚 Multi-document comparison
        - 📖 Story mode for literature
        - 📊 Advanced analytics
        """)
    
    with col2:
        st.markdown("### 🚀 Get Started")
        st.markdown("""
        1. Upload documents or enter URLs
        2. Enable desired features
        3. Click "Build Knowledge Graph"
        4. Explore your data!
        """)
    
    st.markdown("---")
    
    # Performance metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Speed Boost", "2.7x", "Parallel Processing")
    with col2:
        st.metric("Max Chunks", "600+", "War & Peace tested")
    with col3:
        st.metric("Documents", "Multiple", "Merge & Compare")
    
    # Info box
    st.info("""
    💡 **Pro Tip**: Try the enhanced version with War and Peace! 
    The app will automatically use parallel processing for large documents and show real-time animations as the graph builds.
    """)

if __name__ == "__main__":
    logger.info("Enhanced application started")
    main()