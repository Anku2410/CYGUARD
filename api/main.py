from fastapi import FastAPI,HTTPException
from src.schemas import AnalysisInput,AnalysisResult
from src.pipeline.engine import CYGUARDEngine
from src.exceptions import CYGUARDError
from src.logging_config import get_logger
log=get_logger(__name__)
app=FastAPI(title="CYGUARD API",version="1.0")
engine=CYGUARDEngine()
@app.get("/health")
def health(): return {"status":"ok","text_model":engine.text_model is not None,"url_model":engine.url_model is not None}
@app.post("/analyze",response_model=AnalysisResult)
def analyze(inp:AnalysisInput):
    try:return engine.analyze(inp)
    except CYGUARDError as e: raise HTTPException(status_code=400,detail=str(e))
    except Exception as e:   # never leak internals or the submitted content
        log.error("Unhandled analysis error: %s",type(e).__name__); raise HTTPException(status_code=500,detail="Internal analysis error.")
if __name__=="__main__":
    import uvicorn; from config.settings import API_HOST,API_PORT; uvicorn.run(app,host=API_HOST,port=API_PORT)
