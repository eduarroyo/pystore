from fastapi import FastAPI

app = FastAPI(
    title="PyStore Inventory API",
    description="Inventory management service",
    version="0.1.0",
)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}