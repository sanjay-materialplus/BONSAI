from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from .models import Base
# CORRECTED: Import get_db from the database module where it is defined.
from .database import engine, get_db
from .api.api import api_router
from . import crud, schemas, models
from .website_indexer import WebsiteIndexer, Document, SessionLocal
from langfuse import Langfuse
import os


# Initialize Langfuse
langfuse = Langfuse(
    secret_key=os.getenv("LANGFUSE_SECRET_KEY", "your_secret_key"),
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY", "your_public_key"),
    host="https://cloud.langfuse.com"
)

# Create all database tables on startup
# Note: We're not dropping tables on startup to preserve data between restarts
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="M+ BonsAI API",
    description="Backend services for the M+ BonsAI multi-agent platform.",
    version="1.0.0"
)

# --- Add CORS Middleware ---
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
    "http://localhost:3001",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- SEED DATABASE ON STARTUP ---
@app.on_event("startup")
def seed_initial_data():
    """
    On startup, ensures a default user and default agents exist in the database.
    """
    # CORRECTED: Use the correctly imported get_db function.
    db = next(get_db())
    
    try:
        # 1. Seed Default User
        default_user_id = "00000000-0000-0000-0000-000000000001"
        user = db.query(models.User).filter(models.User.id == default_user_id).first()
        if not user:
            print("Default user not found, creating one...")
            default_user = models.User(
                id=default_user_id,
                name="Default User",
                email="user@example.com",
                password_hash="not_a_real_hash",
                plan="Pro"
            )
            db.add(default_user)
            db.commit()
            print("Default user created.")
        else:
            print("Default user already exists.")

        # 2. Seed Default Agents
        default_agents = [
            schemas.AgentCreate(id="ocr", name="OCR Specialist", description="Extract text from images and documents", avatar="https://api.dicebear.com/7.x/personas/svg?seed=ocr&backgroundColor=b6e3f4&mood=happy", tags=["document", "text"], model="gpt-4-vision", specialty="Document Processing", task="Extract and process text from images, PDFs, and scanned documents with high accuracy", apiAccess=["OpenAI Vision API", "Tesseract OCR"], mcpServers=[], is_custom=False),
            schemas.AgentCreate(id="summarizer", name="Content Summarizer", description="Intelligent document summarization", avatar="https://api.dicebear.com/7.x/personas/svg?seed=summarizer&backgroundColor=c084fc&mood=happy", tags=["summary", "analysis"], model="gpt-4-turbo", specialty="Content Analysis", task="Analyze and summarize long documents, articles, and content with intelligent insights", apiAccess=["OpenAI GPT-4", "Claude API"], mcpServers=[], is_custom=False),
            schemas.AgentCreate(id="analyzer", name="Data Analyst", description="Advanced data analysis and insights", avatar="https://api.dicebear.com/7.x/personas/svg?seed=analyzer&backgroundColor=34d399&mood=happy", tags=["data", "analytics"], model="gpt-4-turbo", specialty="Data Science", task="Analyze data patterns, generate insights, and create comprehensive visualizations", apiAccess=["OpenAI GPT-4", "Python Code Interpreter"], mcpServers=[], is_custom=False),
            schemas.AgentCreate(id="sql", name="SQL Expert", description="Database querying specialist", avatar="https://api.dicebear.com/7.x/personas/svg?seed=sql&backgroundColor=f59e0b&mood=happy", tags=["sql", "database"], model="gpt-4", specialty="Database Management", task="Generate and execute SQL queries, manage database operations efficiently", apiAccess=["OpenAI GPT-4", "Database Connectors"], mcpServers=[], is_custom=False),
            schemas.AgentCreate(id="writer", name="Content Creator", description="Creative writing and content generation", avatar="https://api.dicebear.com/7.x/personas/svg?seed=writer&backgroundColor=ec4899&mood=happy", tags=["writing", "creative"], model="gpt-4-turbo", specialty="Creative Writing", task="Generate creative content, articles, and marketing copy with style", apiAccess=["OpenAI GPT-4", "Claude API"], mcpServers=[], is_custom=False),
            schemas.AgentCreate(id="researcher", name="Research Assistant", description="Comprehensive research and analysis", avatar="https://api.dicebear.com/7.x/personas/svg?seed=researcher&backgroundColor=8b5cf6&mood=happy", tags=["research", "information"], model="gpt-4-turbo", specialty="Research & Analysis", task="Conduct thorough research and gather relevant information from multiple sources", apiAccess=["OpenAI GPT-4", "Web Search API", "Academic APIs"], mcpServers=[], is_custom=False),
            schemas.AgentCreate(
                    id="website_indexer",
                    name="Website Indexer",
                    description="Indexes websites for semantic search",
                    avatar="https://api.dicebear.com/7.x/bottts/svg?seed=indexer&backgroundColor=fde047",
                    tags=["website", "search", "indexing"],
                    model="n/a",
                    specialty="Website Indexing",
                    task="Scrapes and indexes websites into a vector database for semantic search.",
                    apiAccess=["pgvector", "sentence-transformers"],
                    mcpServers=[],
                    is_custom=False,
                ),
            schemas.AgentCreate(
                    id="martech_agent",
                    name="MarTech Automation",
                    description="Executes marketing workflows via n8n",
                    avatar="https://api.dicebear.com/7.x/bottts/svg?seed=martech&backgroundColor=6366f1",
                    tags=["marketing", "automation", "n8n"],
                    model="n/a",
                    specialty="Workflow Automation",
                    task="Connects to n8n webhooks to trigger marketing automation workflows and return results.",
                    apiAccess=["n8n Webhook"],
                    mcpServers=[],
                    is_custom=False,
                ),
            ]
        
        print("Checking for default agents...")
        for agent_data in default_agents:
            db_agent = crud.get_agent(db, agent_id=agent_data.id)
            if not db_agent:
                print(f"Creating agent: {agent_data.name}")
                crud.create_agent(db=db, agent=agent_data)
        print("Default agent check complete.")
    except Exception as e:
        print(f"Error during startup seeding: {e}")
    finally:
        db.close()

class IndexRequest(BaseModel):
    url: str
    index_name: str

@app.post("/api/v1/index-website", tags=["Website Indexer"])
async def index_website(request: IndexRequest):
    indexer = WebsiteIndexer(index_name=request.index_name)
    
    # Process the URL directly (synchronously)
    result = indexer.process_url(request.url)
    
    return {"message": result}

class SearchRequest(BaseModel):
    query: str
    index_name: str

@app.post("/api/v1/search", tags=["Website Indexer"])
async def search(request: SearchRequest):
    indexer = WebsiteIndexer(index_name=request.index_name)
    results = indexer.search(request.query)
    return {"results": results}

class IndexStatusRequest(BaseModel):
    index_name: str

@app.post("/api/v1/index-status", tags=["Website Indexer"])
async def index_status(request: IndexStatusRequest):
    # Create a new session to check the database
    db = SessionLocal()
    try:
        # Count the number of documents in the specified index
        count = db.query(Document).count()
        return {"status": "completed", "document_count": count}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        db.close()

app.include_router(api_router, prefix="/api")

@app.get("/api/health", tags=["System"])
def health_check():
    return {"status": "OK"}