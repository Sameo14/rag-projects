from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI,Query
from .clients.rq_client import queue
from .queues.worker import process_query
app=FastAPI()

@app.get("/")
def root():
    return{"server":"running"}
@app.post("/chat")
def chat(
        query: str = Query(..., description="The query to process")
):
    job=queue.enqueue(process_query, query)
    return {"job_id": job.id, "status": "queued"}
@app.get("/result")
def get_result(job_id:str=Query(..., description="The job ID ")):
    job=queue.fetch_job(job_id=job_id)
    result=job.return_value()
    return {"result":result}
   