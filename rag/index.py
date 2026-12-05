from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore  
from dotenv import load_dotenv
load_dotenv()
pdf_path=Path(__file__).parent /"PDF-Guide-Node-Andrew-Mead-v3.pdf"


loader=PyPDFLoader(pdf_path)
docs=loader.load()

text_splitter=RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=400
    )
chunks=text_splitter.split_documents(documents=docs)


embedding_model=OpenAIEmbeddings(
  model="text-embedding-3-large"
 )

vector_store=QdrantVectorStore.from_documents(
    documents=chunks, 
    embedding=embedding_model,
    url="http://localhost:6333",
    collection_name="rag"
)
print("Indexing of documents rag......")

