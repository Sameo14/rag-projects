from .server import app
from dotenv import load_dotenv
load_dotenv()
import uvicorn

def main():
    uvicorn.run(app, host="127.0.0.1", port=8000)


main()