from enum import StrEnum, auto
from fastapi import FastAPI, Query, status, Depends, Path, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
import random

from .infrastructure.inventory_repository import InventoryRepository

app = FastAPI(
    title="PyStore Inventory API",
    description="Inventory management service",
    version="0.1.0",
)

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/api/v1/inventory")
async def list_inventory(
    low_stock: bool = False,
    limit: int = 100,
):
    return {
        "low_stock": low_stock,
        "limit": limit,
        "items": [
            {
                "product_id": 123,
                "quantity": 10,
                "reserved": 8,
                "available": 2,
            },
            {
                "product_id": 456,
                "quantity": 50,
                "reserved": 10,
                "available": 40,
            },
        ],
    }

class MovementType(StrEnum):
    ENTRY = auto()       # Entrada de mercancía (compras, recepción)
    EXIT = auto()        # Salida de mercancía (ventas, envíos)
    ADJUSTMENT = auto()  # Ajuste manual por inventario físico o error
    RETURN = auto()      # Devolución (de cliente o hacia proveedor)
    TRANSFER = auto()    # Traslado entre almacenes o ubicaciones
    DAMAGED = auto()     # Baja por rotura, merma o caducidad

@app.get("/api/v1/inventory/{product_id}/movements")
async def inventory_movements(product_id: int, limit: int = Query(default=20, gt=0), movement_type: MovementType | None = None):
    movement_types = (
        [movement_type]
        if movement_type is not None
        else list(MovementType)
    )

    return {
        "product_id": product_id,
        "limit": limit,
        "movement_type": movement_type,
        "items": [
            {
                "type": random.choice(movement_types),
                "quantity": random.randint(1, 100),
            }
            for _ in range(random.randint(0, limit))
        ]
    }

class CreateProductCommand(BaseModel):
    sku: str = Field(min_length=3, max_length=30)
    name: str = Field(min_length=3, max_length=100)
    initial_quantity: int = Field(ge=0)
    minimum_stock: int = Field(ge=0)

class CreateProductResponse(BaseModel):
    id: int
    sku: str
    name: str
    initial_quantity: int
    minimum_stock: int
    created_at: datetime

@app.post(
    "/api/v1/inventory",
    status_code=status.HTTP_201_CREATED,
    response_model=CreateProductResponse # Declaramos que el contrato de reespuesta es CreateProductResponse
)
async def add_product(command: CreateProductCommand):
    return {
        "id": random.randint(1,100), # Probar a comentar aquí un campo de los que son obligatorios: tendremos error 500 por incumplir el contrato de respuesta
        "sku": command.sku,
        "name": command.name,
        "initial_quantity": command.initial_quantity,
        "minimum_stock": command.minimum_stock,
        "created_at": datetime.now(timezone.utc),
        "internal_cost": 123.45 # Este campo no se incluye en la respuesta porque no está en CreateProductResponse (el contrato de respuesta)
    }

def get_inventory_repository():
    return InventoryRepository()

def product_exists(product_id: int, repository: InventoryRepository = Depends(get_inventory_repository)):
    product = repository.get_product_by_id(product_id)
    if product is None:
        raise HTTPException(status_code=404,  detail="Product not found")

@app.get(
    "/api/v1/inventory/{product_id}",
    dependencies=[Depends(product_exists)]
)
async def get_inventory(
    product_id: int = Path(gt=0),
    repository: InventoryRepository = Depends(get_inventory_repository)
):
    return repository.get_stock_by_product_id(product_id)