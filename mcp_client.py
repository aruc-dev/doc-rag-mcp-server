import asyncio
import os
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import AnyMessage, add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import tools_condition, ToolNode
from typing import Annotated, List
from typing_extensions import TypedDict

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from langchain_mcp_adapters.tools import load_mcp_tools

# Load environment variables
load_dotenv()

# MCP server launch config
server_params = StdioServerParameters(
    command=".venv/bin/python",
    args=["rag_mcp_server.py"]
)

# LangGraph state definition
class State(TypedDict):
    messages: Annotated[List[AnyMessage], add_messages]


async def create_graph(session):
    # Load tools from MCP server
    tools = await load_mcp_tools(session)

    # LLM configuration based on provider
    llm_provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    
    if llm_provider == "ollama":
        # Ollama configuration
        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        ollama_model = os.getenv("OLLAMA_MODEL", "llama2")
        
        llm = ChatOllama(
            base_url=ollama_base_url,
            model=ollama_model,
            temperature=0
        )
    elif llm_provider == "gemini":
        # Google Gemini configuration
        google_api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
        if not google_api_key:
            raise ValueError("GOOGLE_GEMINI_API_KEY environment variable is not set. Please add it to your .env file.")
        
        llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, google_api_key=google_api_key)
    else:
        raise ValueError(f"Unsupported LLM provider: {llm_provider}. Supported providers are 'gemini' and 'ollama'.")
    
    llm_with_tools = llm.bind_tools(tools)

    # Prompt template with provider-specific instructions
    if llm_provider == "ollama":
        system_prompt = """You are a helpful RAG assistant. Your role is to answer questions using the content of documents provided by the user.

Available tools:
- ingest_document: Use when user provides a file path to load a document
- query_rag_store: Use when user asks questions about previously loaded documents

Instructions:
1. When a user gives you a file path, use the ingest_document tool to load it
2. When they ask a question, use the query_rag_store tool to find relevant information
3. Provide clear, direct answers based on the retrieved content
4. Do not include any formatting tags or code blocks in your tool calls
5. Be concise and helpful in your responses"""
    else:
        system_prompt = "You are a helpful RAG assistant. Your role is to answer questions using the content of documents provided by the user. When a user gives you a file path, use your tool to ingest it into your memory. When they ask a question, use your search tool to find the relevant context within the ingested documents and use that context to form a clear answer."
    
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder("messages")
    ])

    chat_llm = prompt_template | llm_with_tools

    # Define chat node
    def chat_node(state: State) -> State:
        state["messages"] = chat_llm.invoke({"messages": state["messages"]})
        return state

    # Build LangGraph with tool routing
    graph = StateGraph(State)
    graph.add_node("chat_node", chat_node)
    graph.add_node("tool_node", ToolNode(tools=tools))
    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges("chat_node", tools_condition, {
        "tools": "tool_node",
        "__end__": END
    })
    graph.add_edge("tool_node", "chat_node")

    return graph.compile(checkpointer=MemorySaver())


# Entry point
async def main():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            agent = await create_graph(session)
            # --- Print statement for clarity ---
            print("""
            Hello! I'm your document assistant.

            To get started, tell me which document to read by providing its path, like:
                Example: ingest_document /usercode/Guides/employee_handbook.txt

            Once it's loaded, I can answer any questions you have about it!
            """)


            while True:
                user_input = input("\nYou: ").strip()
                if user_input.lower() in {"exit", "quit", "q"}:
                    break

                try:
                    response = await agent.ainvoke(
                        {"messages": user_input},
                        # ---  Thread ID for clarity ---
                        config={"configurable": {"thread_id": "weather-session"}}
                    )
                    print("AI:", response["messages"][-1].content)
                except Exception as e:
                    print("Error:", e)


if __name__ == "__main__":
    asyncio.run(main())