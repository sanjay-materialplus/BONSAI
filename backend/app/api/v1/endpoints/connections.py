from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from .... import crud, schemas
from ..deps import get_db, get_current_user_id

router = APIRouter()

@router.get("/", response_model=List[schemas.Connection])
def read_connections(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Retrieve all connections for the current user.
    """
    return crud.get_connections(db, user_id=user_id, conn_type='sql_db')

@router.post("/", response_model=schemas.Connection, status_code=201)
def create_connection(connection: schemas.ConnectionBase, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)):
    """
    Create a new database connection.
    """
    return crud.create_connection(db=db, user_id=user_id, connection=connection)

@router.get("/{connection_id}/tables", response_model=List[str])
def read_tables(connection_id: str, db: Session = Depends(get_db)):
    """
    Retrieve all tables for a given database connection.
    """
    try:
        return crud.get_tables_for_connection(db, connection_id=connection_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/tables/all", response_model=List[str])
def get_all_tables(db: Session = Depends(get_db)):
    """
    Retrieve all table names from the connected database.
    """
    return crud.get_all_table_names(db)
