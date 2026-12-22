from sqlalchemy import (
    create_engine,
)  # create_engine creates the SQLAlchemy database engine
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
)  # sessionmaker creates databse sessions; declarative_base is the parent class for the database models

DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/tasko_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()



#if __name__ == "__main__":
#    with engine.connect() as connection:
#        print("Successfully connected to PostgreSQL.")


if __name__ == "__main__":

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully.")


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()