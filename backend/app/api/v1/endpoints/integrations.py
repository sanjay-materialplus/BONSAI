from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
from .... import crud, schemas
from ..deps import get_db, get_current_user_id
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel
from .... import crud, schemas
from io import StringIO
router = APIRouter()

@router.get("/{conn_type}", response_model=List[schemas.Connection])
def read_connections(conn_type: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Retrieve all connections of a specific type (vector_db, sql_db, crm).
    """
    if conn_type not in ['vector_db', 'sql_db', 'crm']:
        raise HTTPException(status_code=400, detail="Invalid connection type")
    return crud.get_connections(db, user_id=user_id, conn_type=conn_type)

@router.post("/", response_model=schemas.Connection, status_code=201)
def create_connection(connection: schemas.ConnectionBase, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Create a new integration connection.
    """
    return crud.create_connection(db=db, user_id=user_id, connection=connection)

@router.get("/sql/connections", response_model=List[schemas.Connection])
def get_database_connections(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Retrieve all saved SQL database connections for the user.
    """
    # Assuming you have a function to get connections by type
    return crud.get_connections(db, user_id=user_id, conn_type="sql")

@router.get("/sql/connections/{connection_id}/tables", response_model=List[str])
def get_connection_tables(connection_id: str, db: Session = Depends(get_db)):
    """
    Retrieve all table names for a specific database connection.
    """
    # This requires a new CRUD function
    try:
        tables = crud.get_tables_for_connection(db, connection_id=connection_id)
        return tables
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/sql/upload-csv", response_model=schemas.CSVUploadResponse) # Use a response model
async def upload_csv_to_db(
    table_name: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Receives a CSV file and a table name, creates a table in the database,
    and populates it with the CSV data.
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV.")

    try:
        # Read the file content into a string
        contents = await file.read()
        csv_data = StringIO(contents.decode('utf-8'))
        
        # Use pandas to read the CSV
        df = pd.read_csv(csv_data)

        # Call the CRUD function to create the table
        crud.create_table_from_dataframe(db=db, df=df, table_name=table_name)

        # 👇 THE FIX IS HERE 👇
        # Return a success response with details for the UI
        return {
            "message": "Table created successfully.",
            "table_name": table_name,
            "rows_inserted": len(df)
        }
    except Exception as e:
        # Catch any errors and return a detailed message
        raise HTTPException(status_code=500, detail=f"Failed to process CSV file: {str(e)}")


class DBConnectionRequest(BaseModel):
    host: str
    port: int
    dbname: str
    username: str
    password: str

@router.post("/sql/test-connection")
def test_db_connection(conn_details: DBConnectionRequest):
    """
    Attempts to connect to a database with the given credentials.
    Does NOT save the credentials.
    """
    try:
        # Construct the database URL
        db_url = f"postgresql://{conn_details.username}:{conn_details.password}@{conn_details.host}:{conn_details.port}/{conn_details.dbname}"
        
        # Create an engine and try to connect
        engine = create_engine(db_url)
        connection = engine.connect()
        connection.close() # Close the connection immediately if successful
        
        return {"status": "success", "message": "Connection successful!"}
    except SQLAlchemyError as e:
        # Catch any database-related connection errors
        raise HTTPException(status_code=400, detail=f"Connection failed: {str(e)}")
    except Exception as e:
        # Catch any other unexpected errors
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")
