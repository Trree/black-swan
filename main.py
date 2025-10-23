from fastapi import FastAPI

from services.gateway import query_all

app = FastAPI()


@app.get("/")
async def root():
    #return query_all()
    return "ok"


@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}
