"""Select the test database before pytest imports any application module."""
import os
import uuid
from pathlib import Path

if not os.getenv('TEST_DATABASE_URL'):
    folder=Path(__file__).resolve().parents[1]/'tmp'
    folder.mkdir(exist_ok=True)
    os.environ['TEST_DATABASE_URL']='sqlite:///'+(folder/('pytest-'+uuid.uuid4().hex+'.sqlite')).as_posix()
os.environ['DATABASE_URL']=os.environ['TEST_DATABASE_URL']
os.environ['DB_CREATE_TABLES']='false'
