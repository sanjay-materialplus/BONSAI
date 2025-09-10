import httpx
from bs4 import BeautifulSoup
import PyPDF2
from io import BytesIO
import google.generativeai as genai
import os
import asyncio
import aiohttp
from sqlalchemy import create_engine, Column, Integer, String, Text, ARRAY, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import TSVECTOR
import numpy as np

# Database setup
DATABASE_URL = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('POSTGRES_DB')}"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Define the database model for indexed documents
class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, index=True)
    content = Column(Text)
    embedding = Column(ARRAY(Float))
    content_vector = Column(TSVECTOR)

# Create tables
Base.metadata.create_all(bind=engine)

# Get vLLM service URLs
VLLM_EMBEDDING_URL = os.getenv("VLLM_EMBEDDING_URL", "http://vllm-embedding:8000")
VLLM_RERANKER_URL = os.getenv("VLLM_RERANKER_URL", "http://vllm-reranker:8000")

class WebsiteIndexer:
    def __init__(self, index_name: str):
        self.index_name = index_name
        self.db = SessionLocal()
        
    async def get_embedding(self, text: str):
        """Get embedding from vLLM embedding service"""
        async with aiohttp.ClientSession() as session:
            try:
                payload = {
                    "model": "Qwen/Qwen3-Embedding-0.6B",
                    "input": text
                }
                async with session.post(f"{VLLM_EMBEDDING_URL}/v1/embeddings", json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data["data"][0]["embedding"]
                    else:
                        print(f"Error getting embedding: {response.status}")
                        return None
            except Exception as e:
                print(f"Error getting embedding: {e}")
                return None

    async def rerank_documents(self, query: str, documents: list):
        """Rerank documents using vLLM reranker service"""
        async with aiohttp.ClientSession() as session:
            try:
                payload = {
                    "model": "Qwen/Qwen3-Reranker-0.6B",
                    "query": query,
                    "documents": documents
                }
                async with session.post(f"{VLLM_RERANKER_URL}/v1/rerank", json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data["results"]
                    else:
                        print(f"Error reranking documents: {response.status}")
                        return None
            except Exception as e:
                print(f"Error reranking documents: {e}")
                return None

    def scrape_website(self, url: str):
        """Scrape website content"""
        try:
            with httpx.Client() as client:
                response = client.get(url)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')
                return soup.get_text()
        except httpx.RequestError as e:
            print(f"Error scraping website: {e}")
            return None

    def scrape_pdf(self, url: str):
        """Scrape PDF content"""
        try:
            with httpx.Client() as client:
                response = client.get(url)
                response.raise_for_status()
                pdf_file = BytesIO(response.content)
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text()
                return text
        except httpx.RequestError as e:
            print(f"Error scraping PDF: {e}")
            return None
        except Exception as e:
            print(f"Error parsing PDF: {e}")
            return None

    async def index_content(self, content: str, url: str):
        """Index content into pgvector database"""
        if not content:
            return
            
        # Split content into sentences
        sentences = content.split('\n')
        
        # Process each sentence
        for i, sentence in enumerate(sentences):
            if sentence.strip():  # Only process non-empty sentences
                # Get embedding for the sentence
                embedding = await self.get_embedding(sentence)
                if embedding:
                    # Store in database
                    doc = Document(
                        url=f"{url}#{i}",
                        content=sentence,
                        embedding=embedding
                    )
                    self.db.add(doc)
        
        # Commit all changes
        self.db.commit()

    def generate_response_with_gemini_flash(self, query: str, search_results: list):
        """Generate response using Gemini Flash"""
        context = "\n".join(search_results)
        prompt = f"""Based on the following context, answer the query. If the answer is not in the context, state that you don't have enough information.

Context:
{context}

Query: {query}
Answer:"""
        try:
            genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
            gemini_model = genai.GenerativeModel('gemini-pro')
            response = gemini_model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error generating response with Gemini Flash: {e}")
            return "I apologize, but I could not generate a response at this time."

    async def search(self, query: str, top_k: int = 3):
        """Search for relevant documents"""
        # Get embedding for the query
        query_embedding = await self.get_embedding(query)
        if not query_embedding:
            return "Error: Could not generate query embedding."
            
        # Convert to numpy array
        query_embedding = np.array(query_embedding)
        
        # Search for similar documents using cosine similarity
        # This is a simplified search - in production, you'd use pgvector's built-in similarity functions
        docs = self.db.query(Document).all()
        
        # Calculate similarities
        similarities = []
        for doc in docs:
            if doc.embedding:
                doc_embedding = np.array(doc.embedding)
                # Cosine similarity
                similarity = np.dot(query_embedding, doc_embedding) / (np.linalg.norm(query_embedding) * np.linalg.norm(doc_embedding))
                similarities.append((doc, similarity))
        
        # Sort by similarity
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Get top_k results
        top_results = similarities[:top_k]
        
        # Extract content
        search_texts = [doc.content for doc, _ in top_results]
        
        # Rerank results
        reranked = await self.rerank_documents(query, search_texts)
        if reranked:
            # Sort by reranker score
            reranked.sort(key=lambda x: x["relevance_score"], reverse=True)
            search_texts = [item["document"]["text"] for item in reranked[:top_k]]
        
        # Use Gemini Flash to generate a natural language response
        natural_language_response = self.generate_response_with_gemini_flash(query, search_texts)
        return natural_language_response

    async def process_url(self, url: str):
        """Process URL and index its content"""
        if url.lower().endswith('.pdf'):
            content = self.scrape_pdf(url)
        else:
            content = self.scrape_website(url)
        
        if content:
            await self.index_content(content, url)
            return "Indexing complete."
        else:
            return "Failed to scrape content from URL."