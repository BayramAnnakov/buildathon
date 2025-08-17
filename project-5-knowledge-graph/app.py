import streamlit as st
import os
from dotenv import load_dotenv
import tempfile
from src.document_processor import DocumentProcessor
from src.graph_builder import GraphBuilder
from src.visualizer import GraphVisualizer
from src.qa_engine import QAEngine
from src.logger import logger

load_dotenv()

st.set_page_config(
    page_title="Universal Knowledge Graph Builder",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Modern light theme with improved readability
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Light theme with gradient background */
    .stApp {
        background: linear-gradient(135deg, #F8FAFC 0%, #E2E8F0 100%);
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    
    /* Main header with modern styling */
    .main-header {
        font-size: clamp(1.75rem, 4vw, 2.25rem);
        font-weight: 700;
        color: #1F2937;
        text-align: center;
        padding: 2rem 0 1rem 0;
        margin-bottom: 2rem;
        position: relative;
    }
    
    .main-header::after {
        content: '';
        position: absolute;
        bottom: 0;
        left: 50%;
        transform: translateX(-50%);
        width: 60px;
        height: 4px;
        background: linear-gradient(90deg, #2563EB, #8B5CF6);
        border-radius: 2px;
    }
    
    /* Enhanced stats cards with hover effects */
    .stats-card {
        background: #FFFFFF;
        padding: 1.5rem;
        border-radius: 12px;
        margin: 0.75rem 0;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05), 0 1px 2px rgba(0, 0, 0, 0.1);
        border: 1px solid #E5E7EB;
        transition: all 0.2s ease-in-out;
    }
    
    .stats-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #2563EB, #1D4ED8);
        color: white !important;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        transition: all 0.2s ease;
        box-shadow: 0 2px 4px rgba(37, 99, 235, 0.2);
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #1D4ED8, #1E40AF);
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(37, 99, 235, 0.3);
    }
    
    /* Metrics styling */
    [data-testid="metric-container"] {
        background: #FFFFFF;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        border: 1px solid #E5E7EB;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        background-color: #F3F4F6;
        border-radius: 8px;
        padding: 0.25rem;
    }
    
    .stTabs [data-baseweb="tab"] {
        color: #6B7280;
        font-weight: 500;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #2563EB !important;
        border-radius: 6px;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background: #F8FAFC;
        border-right: 1px solid #E5E7EB;
    }
    
    /* Text inputs and select boxes */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > select {
        background-color: #FFFFFF;
        color: #1F2937;
        border: 1px solid #D1D5DB;
        border-radius: 6px;
    }
    
    /* File uploader */
    .stFileUploader > div {
        background-color: #F9FAFB;
        border: 2px dashed #D1D5DB;
        border-radius: 8px;
    }
    
    /* Success/Error/Warning/Info messages */
    .stSuccess {
        background-color: #ECFDF5;
        color: #065F46;
        border-left: 4px solid #10B981;
    }
    
    .stError {
        background-color: #FEF2F2;
        color: #991B1B;
        border-left: 4px solid #EF4444;
    }
    
    .stWarning {
        background-color: #FFF7ED;
        color: #92400E;
        border-left: 4px solid #F59E0B;
    }
    
    .stInfo {
        background-color: #EFF6FF;
        color: #1E40AF;
        border-left: 4px solid #3B82F6;
    }
    
    /* Responsive design */
    @media (max-width: 768px) {
        .stats-card {
            padding: 1rem;
        }
        
        .main-header {
            font-size: 1.75rem;
            padding: 1rem 0;
        }
    }
    
    /* Focus states for accessibility */
    button:focus,
    input:focus,
    textarea:focus,
    select:focus {
        outline: 2px solid #2563EB;
        outline-offset: 2px;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def init_components():
    logger.info("Initializing components...")
    components = {
        'processor': DocumentProcessor(),
        'builder': GraphBuilder(),
        'visualizer': GraphVisualizer(),
        'qa': QAEngine()
    }
    logger.info("Components initialized successfully")
    return components

def main():
    logger.info("=== Starting new app session ===")
    st.markdown("<h1 class='main-header'>🧠 Universal Knowledge Graph Builder</h1>", unsafe_allow_html=True)
    
    components = init_components()
    
    # Initialize session state
    if 'graph_data' not in st.session_state:
        st.session_state.graph_data = None
        logger.debug("Initialized graph_data in session state")
    
    if 'processing' not in st.session_state:
        st.session_state.processing = False
        logger.debug("Initialized processing flag in session state")
    
    if 'loaded_content' not in st.session_state:
        st.session_state.loaded_content = None
        logger.debug("Initialized loaded_content in session state")
    
    if 'source_info' not in st.session_state:
        st.session_state.source_info = ""
        logger.debug("Initialized source_info in session state")
    
    with st.sidebar:
        st.header("📁 Data Input")
        
        # API Key checks
        api_key = os.getenv('OPENAI_API_KEY')
        neo4j_uri = os.getenv('NEO4J_URI')
        
        if not api_key:
            st.warning("⚠️ OpenAI API key not configured")
            logger.warning("OpenAI API key not configured")
            openai_key = st.text_input("Enter OpenAI API Key:", type="password")
            if openai_key:
                os.environ['OPENAI_API_KEY'] = openai_key
                logger.info("OpenAI API key set by user")
                st.rerun()
        else:
            st.success("✅ OpenAI API configured")
            logger.debug("OpenAI API key found")
        
        if not neo4j_uri:
            st.info("ℹ️ Neo4j not configured (using in-memory mode)")
            logger.info("Neo4j not configured - using in-memory mode")
        else:
            st.success("✅ Neo4j configured")
            logger.info(f"Neo4j configured: {neo4j_uri[:20]}...")
        
        st.divider()
        
        # Input type selection
        input_type = st.radio("Choose input type:", ["📄 Upload TXT File", "🌐 Enter URL", "📝 Use Sample Data"])
        logger.debug(f"Input type selected: {input_type}")
        
        # File upload
        if input_type == "📄 Upload TXT File":
            uploaded_file = st.file_uploader("Choose a TXT file", type=["txt"])
            if uploaded_file is not None:
                logger.info(f"File uploaded: {uploaded_file.name}")
                text_content = uploaded_file.read()
                
                if components['processor'].validate_input_size(text_content.decode('utf-8', errors='ignore')):
                    st.session_state.loaded_content = text_content
                    st.session_state.source_info = f"File: {uploaded_file.name}"
                    st.success(f"✅ File loaded: {uploaded_file.name}")
                    logger.info(f"File loaded successfully: {len(text_content)} bytes")
                else:
                    st.error("❌ File too large (>100 MB)")
                    logger.error(f"File too large: {len(text_content)} bytes")
                    st.session_state.loaded_content = None
        
        # URL input
        elif input_type == "🌐 Enter URL":
            url_input = st.text_input("Enter URL:")
            if url_input:
                if st.button("Fetch Content"):
                    logger.info(f"Fetching URL: {url_input}")
                    with st.spinner("Fetching content..."):
                        try:
                            processed = components['processor'].process_url(url_input)
                            st.session_state.loaded_content = processed['content'].encode('utf-8')
                            st.session_state.source_info = f"URL: {url_input}"
                            st.success(f"✅ Content fetched from URL")
                            logger.info(f"URL content fetched: {len(processed['content'])} chars")
                        except Exception as e:
                            st.error(f"❌ Error: {str(e)}")
                            logger.error(f"Error fetching URL: {str(e)}", exc_info=True)
                            st.session_state.loaded_content = None
        
        # Sample data
        else:  # "📝 Use Sample Data"
            if st.button("Load Sample Data"):
                sample_path = "data/sample.txt"
                logger.info(f"Loading sample data from: {sample_path}")
                
                if os.path.exists(sample_path):
                    try:
                        with open(sample_path, 'rb') as f:
                            text_content = f.read()
                        st.session_state.loaded_content = text_content
                        st.session_state.source_info = "Sample: AI in Healthcare"
                        st.success("✅ Sample data loaded")
                        logger.info(f"Sample data loaded: {len(text_content)} bytes")
                    except Exception as e:
                        st.error(f"❌ Error loading sample: {str(e)}")
                        logger.error(f"Error loading sample file: {str(e)}", exc_info=True)
                        st.session_state.loaded_content = None
                else:
                    st.error(f"❌ Sample file not found at {sample_path}")
                    logger.error(f"Sample file not found: {sample_path}")
                    logger.debug(f"Current directory: {os.getcwd()}")
                    logger.debug(f"Directory contents: {os.listdir('.')}")
                    st.session_state.loaded_content = None
        
        # Show loaded content status
        if st.session_state.loaded_content:
            st.info(f"📄 Content loaded: {st.session_state.source_info}")
            content_size = len(st.session_state.loaded_content)
            st.caption(f"Size: {content_size:,} bytes")
            logger.debug(f"Content ready for processing: {content_size} bytes")
        
        # Build Knowledge Graph button
        if st.session_state.loaded_content and st.button(
            "🚀 Build Knowledge Graph", 
            type="primary", 
            disabled=st.session_state.processing
        ):
            st.session_state.processing = True
            logger.info("Starting knowledge graph building process")
            
            # Create progress containers
            progress_container = st.container()
            status_container = st.container()
            
            with progress_container:
                progress_bar = st.progress(0)
                progress_text = st.empty()
            
            try:
                # Process document
                with status_container:
                    st.info("📄 Processing document...")
                
                logger.info("Processing document...")
                processed_doc = components['processor'].process_text_file(st.session_state.loaded_content)
                num_chunks = len(processed_doc['chunks'])
                logger.info(f"Document processed: {num_chunks} chunks")
                
                # Show document stats
                with status_container:
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Chunks", num_chunks)
                    with col2:
                        st.metric("Total Tokens", f"{processed_doc['metadata']['total_tokens']:,}")
                    with col3:
                        est_time = components['processor'].estimate_processing_time(num_chunks)
                        st.metric("Est. Time", f"{est_time:.0f}s")
                
                # Extract entities and relationships with progress
                progress_text.text("Extracting entities and relationships...")
                logger.info("Extracting entities and relationships...")
                
                # Define progress callback
                def update_progress(current, total, message):
                    progress = current / total
                    progress_bar.progress(progress)
                    progress_text.text(f"{message}")
                
                # Determine if we should use parallel processing
                use_parallel = num_chunks > 5  # Use parallel for more than 5 chunks
                
                if use_parallel:
                    st.info(f"🚀 Using parallel processing with 10 workers for {num_chunks} chunks")
                    logger.info(f"Using parallel processing for {num_chunks} chunks")
                else:
                    st.info(f"📝 Using sequential processing for {num_chunks} chunks")
                    logger.info(f"Using sequential processing for {num_chunks} chunks")
                
                # Process chunks with progress tracking
                graph_data = components['builder'].build_graph_from_chunks(
                    processed_doc['chunks'],
                    progress_callback=update_progress,
                    use_parallel=use_parallel
                )
                
                logger.info(f"Extraction complete: {graph_data['stats']['total_entities']} entities, {graph_data['stats']['total_relationships']} relationships")
                
                # Update progress for completion
                progress_bar.progress(1.0)
                progress_text.text("✅ Entity extraction complete!")
                
                with status_container:
                    st.success(f"✅ Extracted {graph_data['stats']['total_entities']} entities and {graph_data['stats']['total_relationships']} relationships")
                
                # Store in Neo4j if available
                if components['builder'].driver:
                    progress_text.text("Storing in Neo4j...")
                    logger.info("Storing graph in Neo4j...")
                    
                    if components['builder'].store_in_neo4j(graph_data, progress_callback=update_progress):
                        st.success("✅ Graph stored in Neo4j")
                        logger.info("Graph successfully stored in Neo4j")
                    else:
                        st.warning("⚠️ Could not store in Neo4j")
                        logger.warning("Failed to store graph in Neo4j")
                
                # Update session state
                st.session_state.graph_data = graph_data
                components['qa'].set_in_memory_graph(graph_data)
                logger.info("Graph data stored in session state")
                
                # Final success message
                progress_text.text("✅ Knowledge graph built successfully!")
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                logger.error(f"Error building knowledge graph: {str(e)}", exc_info=True)
            finally:
                st.session_state.processing = False
                st.rerun()
    
    # Main content area
    if st.session_state.graph_data:
        graph_data = st.session_state.graph_data
        logger.debug(f"Displaying graph with {len(graph_data.get('entities', []))} entities")
        
        # Display metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Entities", graph_data['stats']['total_entities'])
        with col2:
            st.metric("Total Relationships", graph_data['stats']['total_relationships'])
        with col3:
            st.metric("Chunks Processed", graph_data['stats']['chunks_processed'])
        with col4:
            st.metric("Source", st.session_state.source_info)
        
        # Tabs for different views
        tab1, tab2, tab3 = st.tabs(["📊 Knowledge Graph", "💬 Q&A Interface", "📈 Statistics"])
        
        with tab1:
            st.subheader("Interactive Knowledge Graph Visualization")
            
            col1, col2 = st.columns([3, 1])
            
            with col2:
                st.markdown("### Filter Options")
                
                entity_types = list(set(e.get('type', 'Unknown') for e in graph_data['entities']))
                selected_entity_types = st.multiselect("Entity Types:", entity_types, default=entity_types)
                
                rel_types = list(set(r.get('type', 'RELATES_TO') for r in graph_data['relationships']))
                selected_rel_types = st.multiselect("Relationship Types:", rel_types, default=rel_types)
                
                if st.button("Apply Filters"):
                    logger.info(f"Applying filters - Entity types: {selected_entity_types}, Relationship types: {selected_rel_types}")
                    filtered_data = components['visualizer'].filter_graph(
                        graph_data,
                        selected_entity_types if selected_entity_types else None,
                        selected_rel_types if selected_rel_types else None
                    )
                    graph_data = filtered_data
            
            with col1:
                if graph_data['entities']:
                    with st.spinner("Generating visualization..."):
                        try:
                            logger.info("Generating graph visualization...")
                            html_file = components['visualizer'].create_network_graph(graph_data, height="600px")
                            
                            with open(html_file, 'r', encoding='utf-8') as f:
                                html_content = f.read()
                            
                            st.components.v1.html(html_content, height=600, scrolling=True)
                            logger.info("Graph visualization rendered")
                            
                            os.unlink(html_file)
                        except Exception as e:
                            st.error(f"Error generating visualization: {str(e)}")
                            logger.error(f"Visualization error: {str(e)}", exc_info=True)
                else:
                    st.info("No data to visualize.")
        
        with tab2:
            st.subheader("Natural Language Q&A over Knowledge Graph")
            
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
                    placeholder="e.g., What AI technologies are mentioned?"
                )
                
                if question:
                    with st.spinner("Searching knowledge graph..."):
                        try:
                            logger.info(f"Processing question: {question}")
                            answer = components['qa'].answer_question(question)
                            
                            st.markdown("### Answer:")
                            st.markdown(answer)
                            logger.info(f"Answer generated: {answer[:100]}...")
                            
                            if 'current_question' in st.session_state:
                                del st.session_state.current_question
                        except Exception as e:
                            st.error(f"Error answering question: {str(e)}")
                            logger.error(f"Q&A error: {str(e)}", exc_info=True)
        
        with tab3:
            st.subheader("Graph Statistics")
            
            stats = components['visualizer'].get_graph_stats(graph_data)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### Entity Types Distribution")
                for entity_type, count in stats['entity_types'].items():
                    st.write(f"**{entity_type}**: {count}")
            
            with col2:
                st.markdown("### Relationship Types Distribution")
                for rel_type, count in stats['relationship_types'].items():
                    st.write(f"**{rel_type}**: {count}")
            
            st.markdown("### Top Connected Nodes")
            for node, degree in stats['top_connected_nodes']:
                st.write(f"**{node}**: {degree} connections")
    
    else:
        st.info("👈 Please upload a document or enter a URL to begin building your knowledge graph")
        logger.debug("No graph data - waiting for user input")
        
        with st.expander("ℹ️ How to use this app"):
            st.markdown("""
            1. **Configure API Keys**: Make sure OpenAI API key is set (Neo4j is optional)
            2. **Input Data**: Upload a TXT file, enter a URL, or use sample data
            3. **Build Graph**: Click the "Build Knowledge Graph" button
            4. **Explore**: View the interactive graph, ask questions, and analyze statistics
            
            **Features:**
            - Extract entities and relationships from text
            - Interactive graph visualization
            - Natural language Q&A over the graph
            - Graph statistics and filtering
            """)

if __name__ == "__main__":
    logger.info("Application started")
    main()