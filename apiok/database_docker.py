from bson.objectid import ObjectId
from decouple import config
from dotenv import load_dotenv
from databases import Database
from motor.motor_asyncio import AsyncIOMotorClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
import os

# Cargar las variables de entorno
load_dotenv()

POSTGRES_URL = f"postgresql+asyncpg://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
database = Database(POSTGRES_URL)
# Crear el motor de base de datos
engine = create_async_engine(POSTGRES_URL, echo=True)
# Crear un sessionmaker para crear instancias de AsyncSession
SessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
# Función de dependencia para obtener una sesión de base de datos
async def get_db():
    async with SessionLocal() as session:
        yield session
#GENIAL = f"mongodb://{os.getenv('MONGODB_USERNAME')}:{os.getenv('MONGODB_PASSWORD')}@{os.getenv('MONGODB_URI')}/{os.getenv('MONGODB_DB')}"
GENIAL = f"mongodb://{os.getenv('MONGODB_USERNAME')}:{os.getenv('MONGODB_PASSWORD')}@{os.getenv('MONGODB_URI')}/{os.getenv('MONGODB_DB_OFICIAL')}"

print("*********")
print(GENIAL)
print("**********")
mongo_db_name=os.getenv('MONGODB_DB_OFICIAL')
client = AsyncIOMotorClient(GENIAL)
mongo_db = client[mongo_db_name] 

def conexion_externa(data):
    data_collection = mongo_db.get_collection(data)
    return data_collection

def collection(data):
    data_collection = mongo_db.get_collection(data)
    return data_collection


