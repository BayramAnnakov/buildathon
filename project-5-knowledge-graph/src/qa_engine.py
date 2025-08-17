from neo4j import GraphDatabase
from openai import OpenAI
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage, SystemMessage
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv
import json

load_dotenv()

class QAEngine:
    def __init__(self):
        self.openai_client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.model = os.getenv('OPENAI_MODEL', 'gpt-4.1')
        self.llm = ChatOpenAI(
            model_name=self.model,
            temperature=0.3,
            api_key=os.getenv('OPENAI_API_KEY')
        )
        
        neo4j_uri = os.getenv('NEO4J_URI')
        neo4j_user = os.getenv('NEO4J_USERNAME', 'neo4j')
        neo4j_password = os.getenv('NEO4J_PASSWORD')
        
        if neo4j_uri and neo4j_password:
            self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        else:
            self.driver = None
            
        self.in_memory_graph = None
    
    def set_in_memory_graph(self, graph_data: Dict):
        self.in_memory_graph = graph_data
    
    def extract_keywords(self, question: str) -> List[str]:
        prompt = f"""Extract key entities and concepts from this question that would help search a knowledge graph.
        Return only the most important keywords as a JSON array.
        
        Question: {question}
        
        Return format: ["keyword1", "keyword2", ...]"""
        
        try:
            response = self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Extract keywords from questions."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            if isinstance(result, dict) and 'keywords' in result:
                return result['keywords']
            elif isinstance(result, list):
                return result
            else:
                keywords = []
                for value in result.values():
                    if isinstance(value, list):
                        keywords.extend(value)
                        break
                return keywords[:5]
                
        except Exception as e:
            print(f"Error extracting keywords: {str(e)}")
            words = question.lower().split()
            return [w for w in words if len(w) > 3][:5]
    
    def get_graph_context_from_neo4j(self, keywords: List[str], limit: int = 20) -> str:
        if not self.driver:
            return ""
        
        try:
            with self.driver.session() as session:
                context_parts = []
                
                for keyword in keywords[:3]:
                    result = session.run(
                        """
                        MATCH (e:Entity)
                        WHERE toLower(e.name) CONTAINS toLower($keyword)
                           OR toLower(e.description) CONTAINS toLower($keyword)
                        OPTIONAL MATCH (e)-[r:RELATES_TO]-(connected)
                        RETURN e.name as entity, e.type as type, e.description as description,
                               collect(DISTINCT {
                                   related: connected.name,
                                   relationship: r.type,
                                   rel_description: r.description
                               }) as connections
                        LIMIT $limit
                        """,
                        keyword=keyword,
                        limit=limit
                    )
                    
                    for record in result:
                        entity_info = f"Entity: {record['entity']} (Type: {record['type']})\n"
                        entity_info += f"Description: {record['description']}\n"
                        
                        connections = record['connections']
                        if connections and connections[0]['related']:
                            entity_info += "Relationships:\n"
                            for conn in connections:
                                if conn['related']:
                                    entity_info += f"  - {conn['relationship']} with {conn['related']}\n"
                        
                        context_parts.append(entity_info)
                
                return "\n".join(context_parts)
                
        except Exception as e:
            print(f"Error getting Neo4j context: {str(e)}")
            return ""
    
    def get_graph_context_from_memory(self, keywords: List[str], limit: int = 20) -> str:
        if not self.in_memory_graph:
            return ""
        
        context_parts = []
        matched_entities = set()
        
        for keyword in keywords[:3]:
            keyword_lower = keyword.lower()
            
            for entity in self.in_memory_graph['entities']:
                if (keyword_lower in entity['name'].lower() or 
                    keyword_lower in entity.get('description', '').lower()):
                    
                    if entity['name'] not in matched_entities:
                        matched_entities.add(entity['name'])
                        
                        entity_info = f"Entity: {entity['name']} (Type: {entity.get('type', 'Unknown')})\n"
                        entity_info += f"Description: {entity.get('description', 'N/A')}\n"
                        
                        relationships = [
                            r for r in self.in_memory_graph['relationships']
                            if r['source'] == entity['name'] or r['target'] == entity['name']
                        ]
                        
                        if relationships:
                            entity_info += "Relationships:\n"
                            for rel in relationships[:5]:
                                if rel['source'] == entity['name']:
                                    entity_info += f"  - {rel.get('type', 'RELATES_TO')} with {rel['target']}\n"
                                else:
                                    entity_info += f"  - {rel['target']} {rel.get('type', 'RELATES_TO')} this entity\n"
                        
                        context_parts.append(entity_info)
                        
                        if len(context_parts) >= limit:
                            break
        
        return "\n".join(context_parts)
    
    def answer_question(self, question: str) -> str:
        keywords = self.extract_keywords(question)
        
        if self.driver:
            context = self.get_graph_context_from_neo4j(keywords, limit=15)
        else:
            context = self.get_graph_context_from_memory(keywords, limit=15)
        
        if not context:
            context = "No relevant information found in the knowledge graph."
        
        prompt_template = """You are a helpful assistant that answers questions based on a knowledge graph.
        
        Use the following context from the knowledge graph to answer the question.
        If the context doesn't contain enough information, say so clearly.
        
        Context from Knowledge Graph:
        {context}
        
        Question: {question}
        
        Answer:"""
        
        prompt = PromptTemplate(
            input_variables=["context", "question"],
            template=prompt_template
        )
        
        formatted_prompt = prompt.format(context=context, question=question)
        
        try:
            messages = [
                SystemMessage(content="You are a knowledge graph assistant. Answer questions based on the provided graph context."),
                HumanMessage(content=formatted_prompt)
            ]
            
            response = self.llm.invoke(messages)
            return response.content
            
        except Exception as e:
            print(f"Error generating answer: {str(e)}")
            return "I encountered an error while processing your question. Please try again."
    
    def suggest_questions(self, graph_data: Dict) -> List[str]:
        if not graph_data or not graph_data.get('entities'):
            return ["What entities are in the knowledge graph?"]
        
        questions = []
        
        entities = graph_data['entities'][:5]
        for entity in entities:
            questions.append(f"What is {entity['name']}?")
            questions.append(f"How does {entity['name']} relate to other entities?")
        
        entity_types = list(set(e.get('type', 'Unknown') for e in graph_data['entities']))[:3]
        for entity_type in entity_types:
            questions.append(f"What {entity_type}s are mentioned?")
        
        if graph_data.get('relationships'):
            rel_types = list(set(r.get('type', 'RELATES_TO') for r in graph_data['relationships']))[:2]
            for rel_type in rel_types:
                questions.append(f"What entities have {rel_type} relationships?")
        
        return questions[:8]
    
    def close(self):
        if self.driver:
            self.driver.close()