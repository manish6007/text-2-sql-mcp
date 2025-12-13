# Text-to-SQL MCP Demo 🏦

A proof-of-concept banking assistant that uses the **Model Context Protocol (MCP)** to securely access AWS data tools. This project demonstrates how natural language queries can be translated into SQL and executed against AWS Athena.

## ✨ Features

- **Intelligent Intent Detection**: The agent understands your request and responds appropriately:
  - Simple queries (list databases, list buckets) get direct answers
  - Data queries trigger the full workflow

- **Enhanced Schema Discovery**: View table structures with column details
  - Shows all tables with their columns and data types
  - Drill down to specific table schemas

- **Multi-step Agent Workflow**: For data queries, the agent automatically:
  1. Lists available databases
  2. Retrieves table schemas
  3. Generates SQL from natural language
  4. Executes the query and returns results

- **MCP Server Tools**:
  - `list_s3_buckets`: List all S3 buckets in your AWS account
  - `list_athena_databases`: Discover available Glue/Athena databases
  - `get_athena_schema`: Get table schemas with column details
  - `get_table_schema`: Get detailed schema for a specific table
  - `run_athena_query`: Execute read-only SQL queries on Athena

- **Security First**: Only `SELECT` queries are allowed - no data modification permitted

## 🏗️ Architecture

```
┌─────────────────────┐          ┌─────────────────────┐
│   Streamlit App     │  stdio   │    MCP Server       │
│   (MCP Client)      │◄────────►│  (FastMCP + boto3)  │
│                     │          │                     │
│   User Interface    │          │  AWS Tool Registry  │
└─────────────────────┘          └─────────────────────┘
                                           │
                                           ▼
                                 ┌─────────────────────┐
                                 │      AWS APIs       │
                                 │  (S3, Athena, Glue) │
                                 └─────────────────────┘
```

## 📸 Screenshots

### Home Page
The main chat interface where users interact with the banking assistant.

![Home Page](assets/home_page.png)

### List Databases
Simple request that returns just the database list without executing queries.

![List Databases](assets/list_databases.png)

### Show Schema with Columns
Enhanced schema display showing tables with their column names and data types.

![Schema with Columns](assets/schema_with_columns.png)

### Query Execution
Full agent workflow showing reasoning steps, SQL generation, and query results.

![Query Result](assets/query_result.png)

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- AWS credentials configured (via environment variables or `~/.aws/credentials`)
- An Athena database with tables (for query functionality)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/manish6007/text-2-sql-mcp.git
   cd text-2-sql-mcp
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the Streamlit app:
   ```bash
   streamlit run streamlit_app.py
   ```

4. Open your browser to `http://localhost:8501`

## 📁 Project Structure

```
text-2-sql-mcp/
├── mcp_server.py       # MCP Server with AWS tools
├── streamlit_app.py    # Streamlit UI (MCP Client)
├── requirements.txt    # Python dependencies
├── assets/             # Screenshots and media
│   ├── home_page.png
│   ├── list_databases.png
│   ├── schema_with_columns.png
│   └── query_result.png
└── README.md           # This file
```

## 🔧 Configuration

### AWS Region
The default AWS region is set in `mcp_server.py`. Modify this line to change it:
```python
def get_aws_client(service: str, region: str = "us-east-1"):
```

### S3 Output Bucket
Athena requires an S3 bucket for query results. Update the bucket name in `mcp_server.py`:
```python
bucket_name = "your-bucket-name"
output_location = f"s3://{bucket_name}/athena-results/"
```

## 🛡️ Security

- **Read-only queries**: Only `SELECT` statements are permitted
- **No hardcoded credentials**: Uses AWS environment variables or IAM roles
- **Explicit tool invocation**: All actions are logged with clear tool names

## 📄 License

MIT License

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
