from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from .... import crud, schemas
from ..deps import get_db, get_current_user_id
import httpx
import os

router = APIRouter()

@router.get("/", response_model=List[schemas.Agent])
def read_agents(db: Session = Depends(get_db)):
    """
    Retrieve all agents (system and custom).
    """
    agents = crud.get_agents(db)
    return agents

@router.post("/", response_model=schemas.Agent, status_code=201)
def create_agent(agent: schemas.AgentCreate, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Create a new custom agent.
    """
    agent.created_by = user_id
    agent.is_custom = True
    return crud.create_agent(db=db, agent=agent)

@router.put("/{agent_id}", response_model=schemas.Agent)
def update_agent(agent_id: str, agent_update: schemas.AgentCreate, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Update an existing custom agent.
    """
    db_agent = crud.get_agent(db, agent_id)
    if not db_agent or not db_agent.is_custom or db_agent.created_by != user_id:
        raise HTTPException(status_code=404, detail="Custom agent not found or not authorized")
    return crud.update_agent(db, agent_id, agent_update)

@router.delete("/{agent_id}", status_code=204)
def delete_agent(agent_id: str, db: Session = Depends(get_db)):
    """
    Delete a custom agent.
    """
    db_agent = crud.get_agent(db, agent_id)
    if not db_agent or not db_agent.is_custom:
        raise HTTPException(status_code=404, detail="Custom agent not found")
    crud.delete_agent(db, agent_id)
    return

@router.post("/sql-query", response_model=schemas.SQLQueryResponse)
async def handle_sql_query(query: schemas.SQLQueryRequest, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Receives a natural language query, converts it to SQL, executes it,
    and returns a natural language response.
    """
    session = crud.get_or_create_session(db, session_id=query.session_id, user_id=user_id)

    SQL_AGENT_N8N_WEBHOOK_URL = os.getenv("SQL_AGENT_N8N_WEBHOOK_URL", "http://localhost:5678/webhook/get_sql_info")
    if not SQL_AGENT_N8N_WEBHOOK_URL:
        raise HTTPException(status_code=500, detail="SQL_AGENT_N8N_WEBHOOK_URL is not configured.")

    # 1. Log the user's original message to the database first
    crud.create_message(
        db=db,
        session_id=session.id,
        content=query.query,
        sender_type='user'
    )

    payload = {
        "session_id": session.id,
        "query": query.query
    }
    
    print(f"Calling n8n webhook at {SQL_AGENT_N8N_WEBHOOK_URL} with payload: {payload}")

    try:
        # 2. Call the n8n webhook
        async with httpx.AsyncClient() as client:
            response = await client.post(SQL_AGENT_N8N_WEBHOOK_URL, json=payload, timeout=120.0)
            response.raise_for_status()
            n8n_response_data = response.json()

        # 3. Process and log the agent's response(s) to the database
        if isinstance(n8n_response_data, list):
            for item in n8n_response_data:
                # Ensure content is a string before creating the message
                content_to_save = str(item.get("result", ""))
                crud.create_message(
                    db=db,
                    session_id=session.id,
                    content=content_to_save,
                    sender_type='agent',
                    agent_ids=['sql'] # Associate the message with the sql agent
                )
            # 4. Transform the n8n response to match the frontend's expected structure
            frontend_result = [
                {
                    "type": item.get("type", "text"),
                    "content": item.get("result", ""),
                    "format": "base64" if item.get("type") == "image" else None
                }
                for item in n8n_response_data
            ]
        elif isinstance(n8n_response_data, dict):
            # If n8n_response_data is a dictionary, treat it as a single item
            content_to_save = str(n8n_response_data.get("result", ""))
            crud.create_message(
                db=db,
                session_id=session.id,
                content=content_to_save,
                sender_type='agent',
                agent_ids=['sql'] # Associate the message with the sql agent
            )
            frontend_result = [
                {
                    "type": "text",
                    "content": n8n_response_data,
                    "format": None
                }
            ]
        else:
            # Handle other unexpected types, perhaps log a warning or raise an error
            error_detail = f"Unexpected response format from n8n webhook: {type(n8n_response_data)}"
            print(error_detail)
            raise HTTPException(status_code=500, detail=error_detail)

        # Assuming frontend_result will always have at least one item with the main response
        # and that the 'content' field holds the natural language response.
        nl_response = ""
        if frontend_result and isinstance(frontend_result, list) and len(frontend_result) > 0:
            first_item_content = frontend_result[0].get("content", "")
            if isinstance(first_item_content, dict) and "result" in first_item_content:
                nl_response = first_item_content["result"]
            elif isinstance(first_item_content, str):
                nl_response = first_item_content
            
        return schemas.SQLQueryResponse(
            sql_query="",  # Placeholder, as n8n webhook doesn't provide this directly
            result=nl_response,
            natural_language_response=nl_response
        )
        
    except httpx.RequestError as e:
        error_detail = f"An error occurred while communicating with the n8n webhook: {str(e)}"
        print(error_detail)
        raise HTTPException(status_code=502, detail=error_detail)
    except Exception as e:
        error_detail = f"An unexpected error occurred: {str(e)}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=error_detail)

@router.post("/martech-query", response_model=schemas.MartechQueryResponse)
async def handle_martech_query(query: schemas.MartechQueryRequest, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Receives a session ID and query, calls the n8n webhook, saves the conversation,
    and returns the response in a frontend-compatible format.
    """
    crud.get_or_create_session(db, session_id=query.session_id, user_id=user_id)

    N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://n8n:5678/webhook/generate_custom_segmentation")
    if not N8N_WEBHOOK_URL:
        raise HTTPException(status_code=500, detail="N8N_WEBHOOK_URL is not configured.")

    # 1. Log the user's original message to the database first
    crud.create_message(
        db=db,
        session_id=query.session_id,
        content=query.query,
        sender_type='user'
    )

    payload = {
        "session_id": query.session_id,
        "query": query.query
    }
    
    print(f"Calling n8n webhook at {N8N_WEBHOOK_URL} with payload: {payload}")

    try:
        # 2. Call the n8n webhook
        async with httpx.AsyncClient() as client:
            response = await client.post(N8N_WEBHOOK_URL, json=payload, timeout=120.0)
            response.raise_for_status()
            n8n_response_data = response.json()

        # 3. Process and log the agent's response(s) to the database
        if isinstance(n8n_response_data, list):
            for item in n8n_response_data:
                # Ensure content is a string before creating the message
                content_to_save = str(item.get("result", ""))
                crud.create_message(
                    db=db,
                    session_id=query.session_id,
                    content=content_to_save,
                    sender_type='agent',
                    agent_ids=['martech_agent'] # Associate the message with the martech agent
                )

        # 4. Transform the n8n response to match the frontend's expected structure
        frontend_result = [
            {
                "type": item.get("type", "text"),
                "content": item.get("result", ""),
                "format": "base64" if item.get("type") == "image" else None
            }
            for item in n8n_response_data
        ]

        return {"result": frontend_result}
        
    except httpx.RequestError as e:
        error_detail = f"An error occurred while communicating with the n8n webhook: {str(e)}"
        print(error_detail)
        raise HTTPException(status_code=502, detail=error_detail)
    except Exception as e:
        error_detail = f"An unexpected error occurred: {str(e)}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=error_detail)