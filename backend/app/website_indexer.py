import httpx
from bs4 import BeautifulSoup
import PyPDF2
from io import BytesIO
import google.generativeai as genai
import os
import numpy as np
from sqlalchemy import create_engine, Column, Integer, String, Text, ARRAY, Float, event, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import TSVECTOR
from sentence_transformers import SentenceTransformer
import traceback

# Database setup
DATABASE_URL = f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('POSTGRES_DB')}"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Enable pgvector extension
@event.listens_for(Base.metadata, "before_create")
def receive_before_create(target, connection, **kw):
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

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

class WebsiteIndexer:
    def __init__(self, index_name: str):
        self.index_name = index_name
        self.db = SessionLocal()
        # Initialize the sentence transformer model
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
    def get_embedding(self, text: str):
        """Get embedding using sentence-transformers"""
        try:
            if not text.strip():
                return [0.0] * 384  # Return zero vector for empty text
            embedding = self.embedding_model.encode(text)
            return embedding.tolist()
        except Exception as e:
            print(f"Error getting embedding: {e}")
            traceback.print_exc()
            # Fallback to a random embedding of the right size
            return [0.0] * 384  # Assuming 384-dimensional embeddings

    def scrape_website(self, url: str):
        """Scrape website content"""
        try:
            with httpx.Client() as client:
                response = client.get(url, timeout=30.0)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')
                return soup.get_text()
        except httpx.RequestError as e:
            print(f"Error scraping website: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error scraping website: {e}")
            traceback.print_exc()
            return None

    def scrape_pdf(self, url: str):
        """Scrape PDF content"""
        try:
            with httpx.Client() as client:
                response = client.get(url, timeout=30.0)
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
            traceback.print_exc()
            return None

    def index_content(self, content: str, url: str):
        """Index content into pgvector database"""
        if not content:
            return "No content to index"
            
        # Split content into sentences
        sentences = content.split('\n')
        
        # Process each sentence
        indexed_count = 0
        for i, sentence in enumerate(sentences):
            if sentence.strip():  # Only process non-empty sentences
                # Get embedding for the sentence
                embedding = self.get_embedding(sentence)
                if embedding:
                    # Store in database
                    doc = Document(
                        url=f"{url}#{i}",
                        content=sentence,
                        embedding=embedding
                    )
                    self.db.add(doc)
                    indexed_count += 1
        
        # Commit all changes
        self.db.commit()
        return f"Indexed {indexed_count} sentences"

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
            traceback.print_exc()
            return "I apologize, but I could not generate a response at this time."

    def search(self, query: str, top_k: int = 3):
        """Search for relevant documents"""
        # Get embedding for the query
        query_embedding = self.get_embedding(query)
        if not query_embedding:
            return "Error: Could not generate query embedding."
            
        # Convert to numpy array for similarity calculation
        query_embedding = np.array(query_embedding)
        
        # Search for similar documents using cosine similarity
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
        
        # Use Gemini Flash to generate a natural language response
        natural_language_response = self.generate_response_with_gemini_flash(query, search_texts)
        return natural_language_response

    def process_url(self, url: str):
        """Process URL and index its content"""
        try:
            print(f"Starting to process URL: {url}")
            
            if url.lower().endswith('.pdf'):
                print("Detected PDF file, scraping PDF content")
                content = self.scrape_pdf(url)
            else:
                print("Scraping website content")
                content = self.scrape_website(url)
            
            if content:
                print(f"Content scraped successfully, length: {len(content)} characters")
                result = self.index_content(content, url)
                print(f"Indexing completed: {result}")
                return f"Indexing complete. {result}"
            else:
                print("Failed to scrape content from URL")
                return "Failed to scrape content from URL."
        except Exception as e:
            print(f"Error processing URL: {e}")
            traceback.print_exc()
            return f"Error processing URL: {str(e)}"
        finally:
            self.db.close()