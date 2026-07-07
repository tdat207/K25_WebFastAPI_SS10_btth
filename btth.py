from fastapi import FastAPI, status, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import IntegrityError

# Configuration Database Connection
DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ShipmentModel(Base):
    __tablename__ = "shipments"
    id = Column(Integer, primary_key=True)
    tracking_number = Column(String(50), unique=True, nullable=False)
    status = Column(String(50), default="PREPARING")

class ShipmentCreate(BaseModel):
    tracking_number: str

class ShipmentResponse(BaseModel):
    id: int
    tracking_number: str
    status: str

    class Config:
        from_attributes = True 

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post(
    "/shipments", 
    status_code=status.HTTP_201_CREATED, 
    response_model=ShipmentResponse
)
def create_shipment(shipment_in: ShipmentCreate, db: Session = Depends(get_db)):
    existing_shipment = db.query(ShipmentModel).filter(
        ShipmentModel.tracking_number == shipment_in.tracking_number
    ).first()
    
    if existing_shipment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã vận đơn này đã được khởi tạo trước đó"
        )
    
    new_shipment = ShipmentModel(
        tracking_number=shipment_in.tracking_number
    )
    
    try:
        db.add(new_shipment)      
        db.commit()             
        db.refresh(new_shipment)  
        return new_shipment
        
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã vận đơn này đã được khởi tạo trước đó"
        )

@app.get(
    "/shipments", 
    status_code=status.HTTP_200_OK, 
    response_model=list[ShipmentResponse]
)
def get_all_shipments(db: Session = Depends(get_db)):
    shipments = db.query(ShipmentModel).all()
    return shipments