from neo4j import GraphDatabase
from openai import OpenAI
import json
import os
import time
from typing import List, Dict, Optional, Tuple
from dotenv import load_dotenv
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock, Semaphore
from src.logger import logger

load_dotenv()

class GraphBuilder:
    def __init__(self):
        self.openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.model = os.getenv('OPENAI_MODEL', 'gpt-4.1')
        
        neo4j_uri = os.getenv('NEO4J_URI')
        neo4j_user = os.getenv('NEO4J_USERNAME', 'neo4j')
        neo4j_password = os.getenv('NEO4J_PASSWORD')
        
        if neo4j_uri and neo4j_password:
            self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
            logger.info("Neo4j driver initialized")
        else:
            self.driver = None
            logger.info("Neo4j not configured - using in-memory mode")
        
        # Rate limiting settings
        self.max_retries = 3
        self.retry_delay = 2.0
        
        # Batch processing settings
        self.batch_size = 100  # Neo4j batch size
        
        # Parallel processing settings
        self.max_workers = 10  # Maximum concurrent API calls
        self.rate_limit_semaphore = Semaphore(10)  # Control concurrent requests
        self.merge_lock = Lock()  # Thread-safe entity/relationship merging
            
    def extract_entities_and_relationships(self, text: str, retry_count: int = 0) -> Dict:
        """
        Extract entities and relationships with retry logic for rate limiting.
        Now processes full chunk text instead of truncating.
        """
        # Use full text up to 8000 chars (well within GPT-4 context)
        text_to_process = text[:8000] if len(text) > 8000 else text
        
        prompt = """Extract entities and their relationships from the following text.
        
        Return a JSON object with:
        1. "entities": A list of entities, each with:
           - "name": The entity name
           - "type": The entity type (Person, Organization, Technology, Concept, Location, Product, etc.)
           - "description": A brief description
        
        2. "relationships": A list of relationships, each with:
           - "source": Source entity name
           - "target": Target entity name
           - "type": Relationship type (USES, DEVELOPS, PARTNERS_WITH, LOCATED_IN, WORKS_ON, etc.)
           - "description": Brief description of the relationship
        
        Be comprehensive but avoid duplicates. Focus on the most important entities and relationships.
        
        Text: {text}
        
        Return only valid JSON.""".format(text=text_to_process)
        
        try:
            # Acquire semaphore for rate limiting
            with self.rate_limit_semaphore:
                response = self.openai_client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a knowledge extraction expert. Extract entities and relationships from text and return structured JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.2,
                    response_format={"type": "json_object"},
                    timeout=30
                )
            
            result = json.loads(response.choices[0].message.content)
            
            if 'entities' not in result:
                result['entities'] = []
            if 'relationships' not in result:
                result['relationships'] = []
                
            return result
            
        except Exception as e:
            if retry_count < self.max_retries:
                logger.warning(f"Retry {retry_count + 1}/{self.max_retries} after error: {str(e)}")
                time.sleep(self.retry_delay * (retry_count + 1))  # Exponential backoff
                return self.extract_entities_and_relationships(text, retry_count + 1)
            else:
                logger.error(f"Failed after {self.max_retries} retries: {str(e)}")
                return {"entities": [], "relationships": []}
    
    def process_chunk_parallel(self, chunk_data: Tuple[int, Dict]) -> Tuple[int, Dict]:
        """
        Process a single chunk for parallel execution.
        Returns tuple of (chunk_index, extracted_data)
        """
        chunk_index, chunk = chunk_data
        logger.debug(f"Processing chunk {chunk_index + 1} in thread")
        
        try:
            extracted = self.extract_entities_and_relationships(chunk['text'])
            return (chunk_index, extracted)
        except Exception as e:
            logger.error(f"Error processing chunk {chunk_index}: {str(e)}")
            return (chunk_index, {"entities": [], "relationships": []})
    
    def build_graph_from_chunks_parallel(self, chunks: List[Dict], progress_callback=None) -> Dict:
        """
        Build graph with parallel chunk processing for faster extraction.
        
        Args:
            chunks: List of text chunks to process
            progress_callback: Optional callback function for progress updates
        """
        all_entities = {}
        all_relationships = []
        
        total_chunks = len(chunks)
        logger.info(f"Starting parallel processing of {total_chunks} chunks with {self.max_workers} workers")
        
        # Prepare chunks with indices
        indexed_chunks = list(enumerate(chunks))
        completed_count = 0
        
        # Process chunks in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all chunks to the executor
            futures = {
                executor.submit(self.process_chunk_parallel, chunk_data): chunk_data[0]
                for chunk_data in indexed_chunks
            }
            
            # Process results as they complete
            for future in as_completed(futures):
                chunk_index = futures[future]
                completed_count += 1
                
                try:
                    _, extracted = future.result(timeout=60)
                    
                    # Thread-safe merging of results
                    with self.merge_lock:
                        # Process entities
                        for entity in extracted['entities']:
                            name = entity['name'].strip()
                            if name:
                                if name not in all_entities:
                                    all_entities[name] = entity
                                    logger.debug(f"Added new entity: {name}")
                                else:
                                    # Merge descriptions if new one is longer
                                    if len(entity.get('description', '')) > len(all_entities[name].get('description', '')):
                                        all_entities[name]['description'] = entity['description']
                                        logger.debug(f"Updated entity description: {name}")
                        
                        # Process relationships
                        for rel in extracted['relationships']:
                            rel['source'] = rel['source'].strip()
                            rel['target'] = rel['target'].strip()
                            
                            if rel['source'] and rel['target']:
                                rel_key = f"{rel['source']}-{rel.get('type', 'RELATES_TO')}-{rel['target']}"
                                if not any(f"{r['source']}-{r.get('type', 'RELATES_TO')}-{r['target']}" == rel_key for r in all_relationships):
                                    all_relationships.append(rel)
                                    logger.debug(f"Added relationship: {rel_key}")
                    
                    # Update progress
                    if progress_callback:
                        progress_callback(
                            completed_count, 
                            total_chunks, 
                            f"Processing chunks ({completed_count}/{total_chunks}) - {self.max_workers} parallel workers"
                        )
                    
                    logger.info(f"Completed chunk {chunk_index + 1}/{total_chunks} ({completed_count} total completed)")
                    
                except Exception as e:
                    logger.error(f"Error processing future for chunk {chunk_index}: {str(e)}")
        
        logger.info(f"Parallel extraction complete: {len(all_entities)} entities, {len(all_relationships)} relationships")
        
        return {
            'entities': list(all_entities.values()),
            'relationships': all_relationships,
            'stats': {
                'total_entities': len(all_entities),
                'total_relationships': len(all_relationships),
                'chunks_processed': len(chunks),
                'parallel_workers': self.max_workers
            }
        }
    
    def build_graph_from_chunks(self, chunks: List[Dict], progress_callback=None, use_parallel: bool = True) -> Dict:
        """
        Build graph with option for parallel or sequential processing.
        
        Args:
            chunks: List of text chunks to process
            progress_callback: Optional callback function for progress updates
            use_parallel: Whether to use parallel processing (default: True)
        """
        # Use parallel processing for large chunk counts
        if use_parallel and len(chunks) > 5:
            return self.build_graph_from_chunks_parallel(chunks, progress_callback)
        
        # Fall back to sequential for small chunk counts
        all_entities = {}
        all_relationships = []
        
        total_chunks = len(chunks)
        logger.info(f"Starting sequential processing of {total_chunks} chunks")
        
        for i, chunk in enumerate(chunks):
            chunk_num = i + 1
            logger.info(f"Processing chunk {chunk_num}/{total_chunks} (progress: {chunk.get('progress', 0):.1f}%)")
            
            # Update progress if callback provided
            if progress_callback:
                progress_callback(chunk_num, total_chunks, f"Processing chunk {chunk_num}/{total_chunks}")
            
            # Extract entities and relationships
            extracted = self.extract_entities_and_relationships(chunk['text'])
            
            # Process entities with better deduplication
            for entity in extracted['entities']:
                name = entity['name'].strip()
                if name:  # Skip empty names
                    if name not in all_entities:
                        all_entities[name] = entity
                        logger.debug(f"Added new entity: {name}")
                    else:
                        # Merge descriptions if new one is longer
                        if len(entity.get('description', '')) > len(all_entities[name].get('description', '')):
                            all_entities[name]['description'] = entity['description']
                            logger.debug(f"Updated entity description: {name}")
            
            # Process relationships with deduplication
            for rel in extracted['relationships']:
                rel['source'] = rel['source'].strip()
                rel['target'] = rel['target'].strip()
                
                if rel['source'] and rel['target']:  # Skip empty relationships
                    rel_key = f"{rel['source']}-{rel.get('type', 'RELATES_TO')}-{rel['target']}"
                    if not any(f"{r['source']}-{r.get('type', 'RELATES_TO')}-{r['target']}" == rel_key for r in all_relationships):
                        all_relationships.append(rel)
                        logger.debug(f"Added relationship: {rel_key}")
        
        logger.info(f"Extraction complete: {len(all_entities)} entities, {len(all_relationships)} relationships")
        
        return {
            'entities': list(all_entities.values()),
            'relationships': all_relationships,
            'stats': {
                'total_entities': len(all_entities),
                'total_relationships': len(all_relationships),
                'chunks_processed': len(chunks),
                'parallel_workers': 1
            }
        }
    
    def store_in_neo4j(self, graph_data: Dict, progress_callback=None) -> bool:
        """
        Store graph data in Neo4j with batch processing for performance.
        """
        if not self.driver:
            logger.warning("Neo4j driver not initialized")
            return False
        
        try:
            with self.driver.session() as session:
                # Clear existing data
                logger.info("Clearing existing Neo4j data")
                session.run("MATCH (n) DETACH DELETE n")
                
                # Batch insert entities
                entities = graph_data['entities']
                total_entities = len(entities)
                logger.info(f"Inserting {total_entities} entities in batches of {self.batch_size}")
                
                for i in range(0, total_entities, self.batch_size):
                    batch = entities[i:i + self.batch_size]
                    batch_num = i // self.batch_size + 1
                    total_batches = (total_entities + self.batch_size - 1) // self.batch_size
                    
                    if progress_callback:
                        progress_callback(batch_num, total_batches, f"Storing entities batch {batch_num}/{total_batches}")
                    
                    # Use UNWIND for batch insert
                    session.run(
                        """
                        UNWIND $entities AS entity
                        MERGE (e:Entity {name: entity.name})
                        ON CREATE SET 
                            e.type = entity.type,
                            e.description = entity.description
                        ON MATCH SET
                            e.type = entity.type,
                            e.description = entity.description
                        """,
                        entities=[{
                            'name': e['name'],
                            'type': e.get('type', 'Unknown'),
                            'description': e.get('description', '')
                        } for e in batch]
                    )
                    logger.debug(f"Inserted entity batch {batch_num}/{total_batches}")
                
                # Create index for faster lookups
                logger.info("Creating Neo4j index on Entity.name")
                session.run("CREATE INDEX entity_name IF NOT EXISTS FOR (e:Entity) ON (e.name)")
                
                # Batch insert relationships
                relationships = graph_data['relationships']
                total_relationships = len(relationships)
                logger.info(f"Inserting {total_relationships} relationships in batches of {self.batch_size}")
                
                for i in range(0, total_relationships, self.batch_size):
                    batch = relationships[i:i + self.batch_size]
                    batch_num = i // self.batch_size + 1
                    total_batches = (total_relationships + self.batch_size - 1) // self.batch_size
                    
                    if progress_callback:
                        progress_callback(batch_num, total_batches, f"Storing relationships batch {batch_num}/{total_batches}")
                    
                    # Use UNWIND for batch insert
                    session.run(
                        """
                        UNWIND $relationships AS rel
                        MATCH (source:Entity {name: rel.source})
                        MATCH (target:Entity {name: rel.target})
                        MERGE (source)-[r:RELATES_TO]->(target)
                        ON CREATE SET
                            r.type = rel.type,
                            r.description = rel.description
                        ON MATCH SET
                            r.type = rel.type,
                            r.description = rel.description
                        """,
                        relationships=[{
                            'source': r['source'],
                            'target': r['target'],
                            'type': r.get('type', 'RELATES_TO'),
                            'description': r.get('description', '')
                        } for r in batch]
                    )
                    logger.debug(f"Inserted relationship batch {batch_num}/{total_batches}")
                
                logger.info(f"Successfully stored {total_entities} entities and {total_relationships} relationships in Neo4j")
                return True
                
        except Exception as e:
            logger.error(f"Error storing in Neo4j: {str(e)}", exc_info=True)
            return False
    
    def check_if_processed(self, document_hash: str) -> bool:
        """Check if document has already been processed in Neo4j."""
        if not self.driver:
            return False
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    "MATCH (d:Document {hash: $hash}) RETURN d",
                    hash=document_hash
                )
                return result.single() is not None
        except Exception as e:
            logger.error(f"Error checking document: {str(e)}")
            return False
    
    def store_document_hash(self, document_hash: str, source: str) -> None:
        """Store document hash in Neo4j to track processed documents."""
        if not self.driver:
            return
        
        try:
            with self.driver.session() as session:
                session.run(
                    """
                    MERGE (d:Document {hash: $hash})
                    ON CREATE SET
                        d.source = $source,
                        d.processed_at = datetime()
                    ON MATCH SET
                        d.source = $source,
                        d.processed_at = datetime()
                    """,
                    hash=document_hash,
                    source=source
                )
                logger.info(f"Stored document hash: {document_hash}")
        except Exception as e:
            logger.error(f"Error storing document hash: {str(e)}")
    
    def get_graph_from_neo4j(self, document_hash: str = None) -> Dict:
        """Retrieve graph data from Neo4j, optionally filtered by document hash."""
        if not self.driver:
            return {'entities': [], 'relationships': [], 'stats': {}}
        
        try:
            with self.driver.session() as session:
                # Get entities
                entities_result = session.run(
                    "MATCH (e:Entity) RETURN e.name as name, e.type as type, e.description as description"
                )
                entities = [dict(record) for record in entities_result]
                
                # Get relationships
                relationships_result = session.run(
                    """
                    MATCH (source:Entity)-[r:RELATES_TO]->(target:Entity)
                    RETURN source.name as source, target.name as target, 
                           r.type as type, r.description as description
                    """
                )
                relationships = [dict(record) for record in relationships_result]
                
                logger.info(f"Retrieved {len(entities)} entities and {len(relationships)} relationships from Neo4j")
                
                return {
                    'entities': entities,
                    'relationships': relationships,
                    'stats': {
                        'total_entities': len(entities),
                        'total_relationships': len(relationships),
                        'chunks_processed': 0  # Unknown when loading from DB
                    }
                }
                
        except Exception as e:
            logger.error(f"Error retrieving from Neo4j: {str(e)}", exc_info=True)
            return {'entities': [], 'relationships': [], 'stats': {}}
    
    def close(self):
        """Close Neo4j driver connection."""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j driver connection closed")