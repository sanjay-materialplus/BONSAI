from sqlalchemy.orm import Session
from . import models, schemas
from datetime import datetime
from typing import List, Optional
from sqlalchemy import text
from . import models, schemas
import pandas as pd
from io import StringIO
from sqlalchemy import create_engine, inspect 
# Agent CRUD
def get_agent(db: Session, agent_id: str):
    return db.query(models.Agent).filter(models.Agent.id == agent_id).first()

def get_agents(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Agent).offset(skip).limit(limit).all()

def create_agent(db: Session, agent: schemas.AgentCreate):
    db_agent = models.Agent(**agent.model_dump())
    db.add(db_agent)
    db.commit()
    db.refresh(db_agent)
    return db_agent

def update_agent(db: Session, agent_id: str, agent_update: schemas.AgentCreate):
    db_agent = get_agent(db, agent_id)
    if db_agent:
        update_data = agent_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_agent, key, value)
        db.commit()
        db.refresh(db_agent)
    return db_agent

def delete_agent(db: Session, agent_id: str):
    db_agent = get_agent(db, agent_id)
    if db_agent:
        db.delete(db_agent)
        db.commit()
    return db_agent

def get_or_create_session(db: Session, session_id: str, user_id: str):
    db_session = get_session(db, session_id)
    if db_session:
        return db_session
    else:
        new_session = schemas.SessionBase(name=f"Session {datetime.utcnow().isoformat()}")
        return create_session(db, user_id, new_session)

# Session CRUD
def get_session(db: Session, session_id: str):
    return db.query(models.Session).filter(models.Session.id == session_id).first()

def get_sessions(db: Session, user_id: str, skip: int = 0, limit: int = 10):
    return db.query(models.Session).filter(models.Session.user_id == user_id).order_by(models.Session.last_active.desc()).offset(skip).limit(limit).all()

def create_session(db: Session, user_id: str, session: schemas.SessionBase):
    db_session = models.Session(**session.model_dump(), user_id=user_id)
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

# Message CRUD
def create_message(db: Session, session_id: str, content: str, sender_type: str, agent_ids: Optional[List[str]] = None, attached_files: Optional[List[str]] = None):
    if agent_ids:
        messages = []
        for agent_id in agent_ids:
            db_message = models.Message(
                session_id=session_id, 
                content=content, 
                sender_type=sender_type, 
                agent_id=agent_id,
                # attached_files=attached_files # This line will be added later
            )
            db.add(db_message)
            messages.append(db_message)
    else:
        db_message = models.Message(
            session_id=session_id, 
            content=content, 
            sender_type=sender_type,
            # attached_files=attached_files # This line will be added later
        )
        db.add(db_message)
        messages = [db_message]
    
    db_session = get_session(db, session_id)
    if db_session:
        db_session.last_active = datetime.utcnow()
    
    db.commit()
    for msg in messages:
        db.refresh(msg)
        
    return messages[0] if messages else None

def get_messages_for_session(db: Session, session_id: str):
    return db.query(models.Message).filter(models.Message.session_id == session_id).order_by(models.Message.timestamp.asc()).all()

# File CRUD
def get_files(db: Session, user_id: str):
    return db.query(models.File).filter(models.File.user_id == user_id).all()

def create_file(db: Session, user_id: str, file: schemas.FileBase, storage_path: str):
    db_file = models.File(**file.model_dump(), user_id=user_id, storage_path=storage_path)
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    return db_file

def delete_file(db: Session, file_id: str):
    db_file = db.query(models.File).filter(models.File.id == file_id).first()
    if db_file:
        # Here you would also delete the file from the actual storage (e.g., S3)
        db.delete(db_file)
        db.commit()
    return db_file

# Connection CRUD
def get_connections(db: Session, user_id: str, conn_type: str):
    return db.query(models.Connection).filter(models.Connection.user_id == user_id, models.Connection.type == conn_type).all()

def create_connection(db: Session, user_id: str, connection: schemas.ConnectionBase):
    # In a real app, encrypt credentials before saving
    db_connection = models.Connection(**connection.model_dump(), user_id=user_id, status="connected")
    db.add(db_connection)
    db.commit()
    db.refresh(db_connection)
    return db_connection

def create_table_from_dataframe(db: Session, df: pd.DataFrame, table_name: str):
    """
    Creates and populates a table in the database from a pandas DataFrame,
    handling column names correctly.
    """
    # Sanitize the table name to prevent SQL injection
    sanitized_table_name = "".join(c for c in table_name if c.isalnum() or c == '_')
    if not sanitized_table_name:
        raise ValueError("Invalid table name")

    # The pandas to_sql function can create the table and insert data in one step.
    # It correctly handles column names, data types, and quoting.
    # This replaces the manual CREATE TABLE and INSERT logic.
    try:
        with db.begin():
            # Let pandas handle the table creation and data insertion.
            # 'if_exists='replace'' will drop the table if it already exists and create a new one.
            # Use 'if_exists='append'' if you want to add data to an existing table.
            df.to_sql(
                name=sanitized_table_name,
                con=db.get_bind(),
                if_exists='replace', # Or 'append' based on your needs
                index=False,       # Don't write the DataFrame index as a column
                chunksize=1000,    # Process in chunks for larger files
                method='multi'     # Use multi-value INSERT for efficiency
            )
    except Exception as e:
        # Re-raise the exception to be caught by the API endpoint
        raise e

def get_agents_for_session(db: Session, session_id: str) -> List[models.Agent]:
    """
    Retrieves the unique agents who have sent messages in a specific session.
    """
    # Find all unique agent_ids from messages in the session
    agent_ids = db.query(models.Message.agent_id)\
                  .filter(models.Message.session_id == session_id)\
                  .filter(models.Message.agent_id.isnot(None))\
                  .distinct().all()
    
    # The result is a list of tuples, so we extract the first element of each tuple
    agent_id_list = [agent_id[0] for agent_id in agent_ids]
    
    if not agent_id_list:
        return []

    # Fetch the full agent objects for these IDs
    return db.query(models.Agent).filter(models.Agent.id.in_(agent_id_list)).all()


def get_all_table_names(db: Session) -> List[str]:
    """
    Retrieves a list of all table names from the connected database.
    """
    inspector = inspect(db.get_bind())
    return inspector.get_table_names()


def get_tables_for_connection(db: Session, connection_id: str) -> List[str]:
    """
    Connects to a database using stored credentials and retrieves a list of table names.
    """
    connection = db.query(models.Connection).filter(models.Connection.id == connection_id).first()
    if not connection:
        raise ValueError("Connection not found")

    # Reconstruct the database URL from the stored (and hopefully encrypted) credentials
    # NOTE: You must have a way to decrypt credentials if they are encrypted in the DB
    db_url = (
        f"postgresql://{connection.credentials['username']}:{connection.credentials['password']}"
        f"@{connection.credentials['host']}:{connection.credentials['port']}"
        f"/{connection.credentials['dbname']}"
    )
    
    engine = create_engine(db_url)
    inspector = inspect(engine)
    return inspector.get_table_names()
