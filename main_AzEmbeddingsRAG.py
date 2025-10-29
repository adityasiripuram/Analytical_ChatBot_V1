# main_AzEmbeddingsRAG.py — Final Version (Conversational + RAG + Intent + SQL Agent + Azure Embeddings)

import os
import pickle
import re
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime
from collections import defaultdict
from urllib.parse import quote_plus

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# LangChain / SQL
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.utilities import SQLDatabase
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

# Embeddings + FAISS
from openai import AzureOpenAI
import numpy as np
import faiss
import tiktoken

from kb_documents import DEFAULT_KB_DOCUMENTS


env_path = Path(r"C:\WorkSpace\AgriAiChatbot\app.env")
load_dotenv(dotenv_path=env_path)
# ==============================
# Tokenizer
# ==============================
enc = tiktoken.encoding_for_model("gpt-35-turbo")

def count_tokens(text: str) -> int:
    return len(enc.encode(text))

# ==============================
# Load ENV
# ==============================
env_path = Path(r"C:\WorkSpace\AgriAiChatbot\app.env")
load_dotenv(dotenv_path=env_path)

# ==============================
# FastAPI setup
# ==============================
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# ==============================
# Conversation Memory Store
# ==============================
conversation_history = defaultdict(list)
MAX_TURNS = 10

def trim_history(session_id: str):
    if len(conversation_history[session_id]) > MAX_TURNS * 2:
        conversation_history[session_id] = conversation_history[session_id][-MAX_TURNS * 2:]

# ==============================
# Azure OpenAI Embeddings + FAISS Vector Store
# ==============================
azure_client = AzureOpenAI(
    api_key=os.getenv('api_key'),
    api_version=os.getenv('api_version'),
    azure_endpoint=os.getenv('azure_endpoint')
)

AZURE_EMBEDDING_MODEL = "text-embedding-3-large"   # or 3-small for cheaper
VECTORSTORE_PATH = Path("faiss_store")

index = None
metadata_list: List[Dict] = []

def get_azure_embeddings(texts: List[str]) -> List[List[float]]:
    response = azure_client.embeddings.create(
        model=AZURE_EMBEDDING_MODEL,
        input=texts
    )
    return [d.embedding for d in response.data]

def build_faiss_index(docs: List[Dict]):
    global index, metadata_list

    texts = [d["text"] for d in docs]
    metadata_list = docs

    print(f"🔹 Building Azure embedding index for {len(texts)} documents...")
    embs = np.array(get_azure_embeddings(texts)).astype("float32")
    faiss.normalize_L2(embs)

    d = embs.shape[1]
    idx = faiss.IndexFlatIP(d)
    idx.add(embs)
    index = idx

    VECTORSTORE_PATH.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(VECTORSTORE_PATH / "index.faiss"))
    with open(VECTORSTORE_PATH / "metadata.pkl", "wb") as f:
        pickle.dump(metadata_list, f)

    print(f"✅ FAISS index built with {len(docs)} documents (dim={d})")

def load_faiss_index():
    global index, metadata_list
    try:
        index = faiss.read_index(str(VECTORSTORE_PATH / "index.faiss"))
        with open(VECTORSTORE_PATH / "metadata.pkl", "rb") as f:
            metadata_list = pickle.load(f)
        print(f"✅ FAISS index loaded with {len(metadata_list)} docs")
        return True
    except Exception as e:
        print(f"❌ Failed to load FAISS index: {e}")
        return False

def similarity_search(query: str, k: int = 8):
    if index is None:
        raise RuntimeError("FAISS index not built. Call /rebuild_kb first.")

    q_emb = np.array(get_azure_embeddings([query])).astype("float32")
    faiss.normalize_L2(q_emb)
    D, I = index.search(q_emb, k)

    results = []
    for idx_i in I[0]:
        if idx_i < len(metadata_list):
            results.append(metadata_list[idx_i])
    return results

# ==============================
# Intent Patterns & Pinning
# ==============================
INTENT_PATTERNS = {
    "dealer": [r"\bdealer\b", r"\bdistributor\b", r"\bshop\b", r"\bfirm\b"],
    "farmer": [r"\bfarmer\b", r"\bfarmers\b", r"\blead farmer\b", r"\bh[n|f]f\b"],
    "retailer": [r"\bretailer\b", r"\bshop\b", r"\bmandal\b"],
    "crop": [r"\bcrop\b", r"\bchilli\b", r"\brice\b", r"\bwheat\b"],
    "dealer_sale": [r"\bsale\b", r"\bcollection\b", r"\bproduct\b", r"\bmonthly\b"],
    "territory": [r"\bterritory\b", r"\bregion\b", r"\bzone\b", r"\bbusiness unit\b", r"\bterritory[- ]wise\b", r"\bregion[- ]wise\b", r"\bzone[- ]wise\b"]
}

INTENT_PIN_DOCS = {
    "dealer": ["example_total_sales_for_dealer_year","relationship_dealer_sales","schema_rawdealers","schema_rawdealerssale"],
    "farmer": ["example_lead_farmer_count","schema_rawtblfarmers","schema_rawtblfarmercrops","relationship_farmer_crops"],
    "retailer": ["example_top5_retailers","schema_rawretailer"],
    "crop": ["example_farmers_by_crop","schema_rawtblfarmers","schema_rawtblfarmercrops","relationship_farmer_crops"],
    "dealer_sale": ["example_sales_and_collection_for_specific_product_year","example_monthly_sales_collection_by_product_year","schema_rawdealerssale","schema_rawdealers"],
    "territory": ["schema_rawdealermappingmaster","relationships_dealer_mapping","example_total_sales_by_territory_year","example_territory_sales_for_specific_dealer_year","example_territory_sales_for_product_year","example_territory_sales_and_collection_year","example_list_of_dealers_in_territory"]
}

def detect_intent(user_query: str) -> str:
    for intent, patterns in INTENT_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, user_query, re.IGNORECASE):
                return intent
    return "none"

# ==============================
# SQL DB + LLM Setup
# ==============================
odbc_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    f"SERVER={os.getenv('DB_SERVER')},1433;"
    f"DATABASE={os.getenv('DB_NAME')};"
    f"UID={os.getenv('DB_USER')};"
    f"PWD={os.getenv('DB_PASSWORD')};"
)
connection_uri = f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc_str)}"

demo_db = SQLDatabase.from_uri(
    connection_uri,
    include_tables=[
        "RAWDealers",
        "RAWDealersSale",
        "RAWRetailer",
        "RawTblFarmers",
        "RawTblFarmerCrops",
        "RawTblActivities",
    ],
    sample_rows_in_table_info=0,
)

llm = AzureChatOpenAI(

        api_key=os.getenv('api_key'),
    api_version=os.getenv('api_version'),
    azure_endpoint=os.getenv('azure_endpoint'),
        deployment_name="gpt-5-mini"
    #temperature=0,

)

toolkit = SQLDatabaseToolkit(db=demo_db, llm=llm)
sql_db_toolkit_tools = toolkit.get_tools()

system_prompt_string = """
You are an expert SQL Assistant for a Microsoft SQL Server database.

Guidelines:
- Use the provided schema and examples to generate the correct SQL query.
- Execute the query and return ONLY the result in plain, conversational language.
- Do not show SQL queries.
- If no data found:
    • Politely inform the user that no matching data was found.
    • Suggest how they can rephrase or narrow their question.
    • Encourage them to include filters like year, location, product, or range.

Example:
"I'm sorry, I couldn’t find any dealers matching that criteria. You may try changing the year, lowering the sales threshold, or specifying a region or product."
"""

sql_agent = create_react_agent(
    model=llm,
    tools=[sql_db_toolkit_tools[0]],
    prompt=system_prompt_string
)

# ==============================
# Build Structured Context (RAG)
# ==============================
def build_structured_context(user_query: str, k: int = 4) -> Tuple[str, List[str]]:
    if index is None and not load_faiss_index():
        build_faiss_index(DEFAULT_KB_DOCUMENTS)

    year_match = re.search(r"\b(20\d{2})\b", user_query)
    year_value = year_match.group(1) if year_match else str(datetime.now().year)
    intent = detect_intent(user_query)
    retrieved = similarity_search(user_query, k=10)

    scored = []
    for rank, d in enumerate(retrieved):
        text = d.get("text", "")
        score = 1000 - rank
        if intent == "dealer" and "Dealer" in text: score += 200
        if intent == "farmer" and "Farmer" in text: score += 200
        if intent == "retailer" and "Retailer" in text: score += 200
        if intent == "crop" and "Crop" in text: score += 200
        if intent == "dealer_sale" and ("Sale" in text or "Collection" in text): score += 200
        scored.append((score, d))
    scored.sort(key=lambda x: x[0], reverse=True)
    picked = [d for _, d in scored[:k]]

    for pid in INTENT_PIN_DOCS.get(intent, []):
        doc = next((d for d in metadata_list if d.get("id") == pid), None)
        if doc and doc not in picked:
            picked.insert(0, doc)

    schemas, relationships, examples = [], [], []
    for d in picked:
        t = d.get("text", "")
        if "{year}" in t:
            t = t.replace("{year}", year_value)
        if "Table:" in t:
            schemas.append(t)
        elif "Relationships:" in t:
            relationships.append(t)
        elif "SELECT" in t or "Example" in t:
            examples.append(t)

    def trunc(t: str, max_len=600): return t if len(t)<=max_len else t[:max_len]+"..."
    schemas = [trunc(s) for s in schemas]
    relationships = [trunc(r) for r in relationships]
    examples = [trunc(e) for e in examples]

    ctx_parts = []
    if schemas: ctx_parts.append("# SCHEMAS\n\n" + "\n\n".join(schemas))
    if relationships: ctx_parts.append("# RELATIONSHIPS\n\n" + "\n\n".join(relationships))
    if examples: ctx_parts.append("# EXAMPLES (SQL patterns)\n\n" + "\n\n".join(examples))

    ctx = "\n\n".join(ctx_parts)
    if len(ctx) > 4000:
        ctx = ctx[:4000] + "\n...[truncated]"

    return ctx, [d.get("id") for d in picked]

# ==============================
# Endpoints
# ==============================
@app.post("/rebuild_kb")
async def rebuild_kb():
    build_faiss_index(DEFAULT_KB_DOCUMENTS)
    return {"status": "ok", "message": "FAISS KB built"}

@app.get("/kb_status")
async def kb_status():
    ok = load_faiss_index()
    return {"kb_loaded": ok, "num_docs": len(metadata_list) if metadata_list else 0}

@app.post("/chat")
async def run_query(request: Request):
    try:
        data = await request.json()
        q = data.get("query")
        session_id = data.get("session_id", "default")

        if not q:
            return {"error": "query is required"}

        # STEP 1: Rephrase follow-up using history
        history = conversation_history[session_id]
        if history:
            recent_history_text = "\n".join(
                [f"User: {h[1]}" if h[0] == "user" else f"Assistant: {h[1]}" for h in history[-8:]]
            )
            rephrase_prompt = f"""
            You are a conversational assistant that reformulates ambiguous or context-dependent user questions into fully self-contained questions.
            Conversation history:
            {recent_history_text}

            User's current question:
            "{q}"

            Rephrased question:
            """
            rephrase_resp = llm.invoke([HumanMessage(content=rephrase_prompt)])
            rephrased_q = rephrase_resp.content.strip()
            if rephrased_q and rephrased_q.lower() != q.lower():
                q = rephrased_q

        # STEP 2: RAG Context
        ctx, sources = build_structured_context(q, k=4)
        # augmented_q = f"{ctx}\n\n# USER QUESTION\n{q}"

        augmented_q = f"{ctx}\n\n# USER QUESTION\n{q}\n\n" \
              "If no results are found, politely explain why and suggest how to rephrase the question."


        # STEP 3: History + Messages
        history_msgs = []
        for role, content in conversation_history[session_id]:
            if role == "user":
                history_msgs.append(HumanMessage(content=content))
            else:
                history_msgs.append(SystemMessage(content=content))
        history_msgs.append(HumanMessage(content=augmented_q))
        history_msgs.append(SystemMessage(content="Answer conversationally and plainly."))

        # STEP 4: Invoke SQL Agent
        response = sql_agent.invoke({"messages": history_msgs}, {"recursion_limit": 20})
        answer = response["messages"][-1].content.strip()

        # STEP 5: Save conversation
        conversation_history[session_id].append(("user", q))
        conversation_history[session_id].append(("assistant", answer))
        trim_history(session_id)

        return {"result": answer, "session_id": session_id}

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"error": str(e)}

@app.post("/reset_session")
async def reset_session(request: Request):
    data = await request.json()
    session_id = data.get("session_id", "default")
    conversation_history.pop(session_id, None)
    return {"status": "ok", "message": f"Session {session_id} cleared"}

@app.get("/")
def root():
    return {"message": "Conversational RAG + SQL Agent Chatbot with Azure Embeddings is running 🚀"}
