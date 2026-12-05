from openai  import OpenAI
from dotenv import load_dotenv
load_dotenv()
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore


openai_client=OpenAI()


embedding_model=OpenAIEmbeddings(
  model="text-embedding-3-large"
 )

vector_db=QdrantVectorStore.from_existing_collection(
    embedding=embedding_model,
    url="http://localhost:6333",
    collection_name="rag"
)


def process_query(query:str):
    print("Searching chunks for the query in the vector database...",query)

    search_results=vector_db.similarity_search(
    query=query
    )
    context="\n\n\n".join([f"{result.page_content}\npagenumber: {result.metadata['page']}\nfilelocation: {result.metadata['source']}" for result in search_results])

    SYSTEM_PROMPT=f"""
    You are a helpful assistant who answers user query based on the available context
    retrieved from a pdf file along with page contents and page number

    YOU Should only answer user based on the following context and navigate
    the user to the right page number.

    CONTEXT:
    {context}
    """
    response=openai_client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": query}
    ]
)
    print(response.choices[0].message.content)
    return response.choices[0].message.content   