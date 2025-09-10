import httpx
from bs4 import BeautifulSoup
import pinecone
from sentence_transformers import SentenceTransformer
import PyPDF2
from io import BytesIO
import google.generativeai as genai
import os

class WebsiteIndexer:
    def __init__(self, pinecone_api_key: str, pinecone_environment: str, index_name: str):
        # Check if we're using local Pinecone
        if pinecone_environment == "local":
            pinecone.init(api_key=pinecone_api_key, host="http://pinecone:5080")
        else:
            pinecone.init(api_key=pinecone_api_key, environment=pinecone_environment)
        self.index = pinecone.Index(index_name)
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.gemini_model = genai.GenerativeModel('gemini-pro') # Using gemini-pro as a placeholder for gemini-flash

    def scrape_website(self, url: str):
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

    def index_content(self, content: str, url: str):
        if not content:
            return
        
        sentences = content.split('\n')
        embeddings = self.embedding_model.encode(sentences)
        
        vectors = []
        for i, (sentence, embedding) in enumerate(zip(sentences, embeddings)):
            vectors.append({
                "id": f"{url}#{i}",
                "values": embedding.tolist(),
                "metadata": {"text": sentence, "url": url}
            })
        
        if vectors:
            self.index.upsert(vectors=vectors)

    def generate_response_with_gemini_flash(self, query: str, search_results: list):
        context = "\n".join(search_results)
        prompt = f"""Based on the following context, answer the query. If the answer is not in the context, state that you don't have enough information.

Context:
{context}

Query: {query}
Answer:"""
        try:
            response = self.gemini_model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error generating response with Gemini Flash: {e}")
            return "I apologize, but I could not generate a response at this time."

    def search(self, query: str, top_k: int = 3):
        query_embedding = self.embedding_model.encode([query])[0].tolist()
        results = self.index.query(vector=query_embedding, top_k=top_k, include_metadata=True)
        
        search_texts = [result['metadata']['text'] for result in results['matches']]
        
        # Use Gemini Flash to generate a natural language response
        natural_language_response = self.generate_response_with_gemini_flash(query, search_texts)
        return natural_language_response

    def process_url(self, url: str):
        if url.lower().endswith('.pdf'):
            content = self.scrape_pdf(url)
        else:
            content = self.scrape_website(url)
        
        if content:
            self.index_content(content, url)
            return "Indexing complete."
        else:
            return "Failed to scrape content from URL."