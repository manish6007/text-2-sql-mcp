"""
Streamlit Client for MCP Banking Demo
=====================================
Uses Strands Agents to connect to the MCP server and provide a chat interface.
"""

import os
import sys
import subprocess
import streamlit as st
import asyncio
from strands import Agent
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Page Config
st.set_page_config(
    page_title="Banking Assistant (MCP Demo)",
    page_icon="🏦",
    layout="wide"
)

# Title & Description
st.title("🏦 Banking Assistant AI")
st.markdown("""
This AI agent uses the **Model Context Protocol (MCP)** to securely access banking tools.
It can list S3 buckets, discover database schemas, and execute read-only SQL queries on Athena.
""")

# Initialize Session State
if "messages" not in st.session_state:
    st.session_state.messages = []

if "agent" not in st.session_state:
    st.session_state.agent = None

# Sidebar for Configuration
with st.sidebar:
    st.header("Configuration")
    st.info("The agent connects to the local `mcp_server.py` subprocess.")
    if st.button("Reset Conversation"):
        st.session_state.messages = []
        st.rerun()

# --- MCP Client Setup ---
# Note: Strands integration with MCP is standardizing. 
# For this demo, we will use a direct functional approach to bridge Streamlit -> MCP -> Tools
# We will run the MCP server as a subprocess and use the python mcp client to invoke tools.
# In a full Strands Agents implementation, the Agent class would handle this directly.
# Here we simulate the Agent's tool usage logic for transparency in the demo.

async def run_agent_query(user_query: str):
    """
    Orchestrates an intelligent agent workflow based on user intent:
    - Simple requests (list databases, list buckets) get direct answers
    - Data queries trigger the full workflow
    """
    
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["mcp_server.py"],
        env=os.environ
    )

    history = []
    lower_q = user_query.lower()
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # --- Intent Detection ---
            # Check if user just wants to list databases
            if "database" in lower_q and ("list" in lower_q or "show" in lower_q or "what" in lower_q):
                history.append("🤔 **Thinking**: User wants to see available databases.")
                dbs_result = await session.call_tool("list_athena_databases")
                dbs = dbs_result.content[0].text
                history.append(f"🛠️ **Tool Call**: `list_athena_databases`\n\n**Result:**\n```json\n{dbs}\n```")
                return "\n\n".join(history)
            
            # Check if user just wants to list S3 buckets
            if "bucket" in lower_q:
                history.append("🤔 **Thinking**: User wants to see S3 buckets.")
                buckets_result = await session.call_tool("list_s3_buckets")
                buckets = buckets_result.content[0].text
                history.append(f"🛠️ **Tool Call**: `list_s3_buckets`\n\n**Result:**\n```json\n{buckets}\n```")
                return "\n\n".join(history)
            
            # Check if user wants schema for a specific table
            if "schema" in lower_q:
                # Check if user specified a table name
                schema_result = await session.call_tool("get_athena_schema")
                schema_text = schema_result.content[0].text
                
                import ast
                try:
                    schema_dict = ast.literal_eval(schema_text.replace("true", "True").replace("false", "False"))
                    all_tables = []
                    for db, tables in schema_dict.get("schema", {}).items():
                        if isinstance(tables, dict):
                            all_tables.extend(tables.keys())
                        
                    # Check if user mentioned a specific table
                    mentioned_table = None
                    for t in all_tables:
                        if t in lower_q:
                            mentioned_table = t
                            break
                    
                    if mentioned_table:
                        # Get specific table schema
                        history.append(f"🤔 **Thinking**: User wants schema for table `{mentioned_table}`.")
                        table_result = await session.call_tool("get_table_schema", arguments={
                            "database": "athena_db",
                            "table": mentioned_table
                        })
                        history.append(f"🛠️ **Tool Call**: `get_table_schema`\n\n**Result:**\n```json\n{table_result.content[0].text}\n```")
                    else:
                        # Show all tables with columns
                        history.append("🤔 **Thinking**: User wants to see the full database schema.")
                        
                        # Format nicely
                        output = "**Available Tables:**\n\n"
                        for db, tables in schema_dict.get("schema", {}).items():
                            if isinstance(tables, dict) and tables:
                                output += f"📁 **{db}**\n"
                                for table_name, columns in tables.items():
                                    col_str = ", ".join([f"`{c['name']}` ({c['type']})" for c in columns[:5]])
                                    if len(columns) > 5:
                                        col_str += f" ... +{len(columns)-5} more"
                                    output += f"  - 📋 **{table_name}**: {col_str}\n"
                                output += "\n"
                        
                        output += "\n💡 **Tip**: Ask 'show schema for customers' to see full details for a specific table."
                        history.append(f"🛠️ **Tool Call**: `get_athena_schema`\n\n{output}")
                        
                except Exception as e:
                    history.append(f"🛠️ **Tool Call**: `get_athena_schema`\n\n**Result:**\n```json\n{schema_text}\n```")
                    
                return "\n\n".join(history)
            
            # Check if user just wants table list
            if "table" in lower_q and ("list" in lower_q or "show" in lower_q or "what" in lower_q):
                history.append("🤔 **Thinking**: User wants to see available tables.")
                schema_result = await session.call_tool("get_athena_schema")
                schema = schema_result.content[0].text
                history.append(f"🛠️ **Tool Call**: `get_athena_schema`\n\n**Result:**\n```json\n{schema}\n```")
                return "\n\n".join(history)
            
            # --- Full Query Workflow ---
            # For data queries, run the complete workflow
            import ast
            
            # Step 1: Discover Databases
            history.append("🤔 **Thinking**: I need to find the relevant database first.")
            dbs_result = await session.call_tool("list_athena_databases")
            dbs = dbs_result.content[0].text
            
            try:
                db_dict = ast.literal_eval(dbs.replace("true", "True").replace("false", "False"))
                db_names = db_dict.get("databases", [])
            except:
                db_names = []

            target_db = "athena_db" if "athena_db" in db_names else (db_names[0] if db_names else "default")
            history.append(f"🎯 **Decision**: Using database `{target_db}` for context.")

            # Step 2: Get Schema
            schema_result = await session.call_tool("get_athena_schema")
            schema_text = schema_result.content[0].text
            
            try:
                schema_dict = ast.literal_eval(schema_text.replace("true", "True").replace("false", "False"))
                tables = schema_dict.get("schema", {}).get(target_db, [])
                if tables:
                    history.append(f"🛠️ **Tool Call**: `get_athena_schema`\nResult: Found tables in `{target_db}`: `{tables}`")
                else:
                    history.append(f"⚠️ **Warning**: No tables found for `{target_db}`.")
                    history.append(f"🔍 **Debug**: Available schemas: `{list(schema_dict.get('schema', {}).keys())}`")
            except Exception as e:
                tables = []
                history.append(f"❌ **Error**: Failed to parse schema: {e}")

            # Step 3: Generate SQL
            target_table = tables[0] if tables else "unknown_table"
            
            for t in tables:
                if t in lower_q:
                    target_table = t
                    break
            
            if "count" in lower_q:
                sql_query = f"SELECT count(*) FROM {target_table}"
            elif "select" in lower_q:
                start = lower_q.find("select")
                sql_query = user_query[start:]
            else:
                sql_query = f"SELECT * FROM {target_table} LIMIT 5"
                
            history.append(f"🧠 **Reasoning**: Generated SQL: `{sql_query}`")
            
            # Step 4: Execute Query
            history.append(f"🚀 **Action**: Executing SQL on `{target_db}`...")
            
            query_result = await session.call_tool("run_athena_query", arguments={
                "query": sql_query,
                "database": target_db
            })
            
            final_res = query_result.content[0].text
            history.append(f"📊 **Final Result:**\n```json\n{final_res}\n```")
            
            return "\n\n".join(history)

# --- Chat Interface ---

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input Field
if prompt := st.chat_input("Ask the banking assistant..."):
    # User Message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Assistant Response
    with st.chat_message("assistant"):
        with st.spinner("Connecting to MCP Server..."):
            try:
                # Run async event loop
                if sys.platform == "win32":
                    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
                response = asyncio.run(run_agent_query(prompt))
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except Exception as e:
                st.error(f"Error communicating with MCP server: {e}")
