"""
MCP Server for Regulated Banking Demo
======================================
Utilizes FastMCP to expose AWS tools for S3 and Athena.
"""

from typing import List, Dict, Any
import boto3
from fastmcp import FastMCP
from datetime import datetime

# Initialize FastMCP Server
mcp = FastMCP("BankingHelper")

# AWS Client helper
def get_aws_client(service: str, region: str = "us-east-1"):
    return boto3.client(service, region_name=region)

@mcp.tool()
def list_s3_buckets() -> Dict[str, Any]:
    """
    List all S3 buckets in the AWS account.
    Returns a dictionary with bucket names and creation dates.
    """
    try:
        s3 = get_aws_client("s3")
        response = s3.list_buckets()
        buckets = [
            {"name": b["Name"], "created": b["CreationDate"].isoformat()}
            for b in response.get("Buckets", [])
        ]
        return {
            "success": True,
            "count": len(buckets),
            "buckets": buckets
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_athena_schema() -> Dict[str, Any]:
    """
    Get the full schema of Athena databases and tables including columns.
    Returns databases, tables, and column details for understanding data structure.
    """
    try:
        glue = get_aws_client("glue")
        
        dbs_resp = glue.get_databases()
        schema = {}
        
        for db in dbs_resp.get("DatabaseList", []):
            db_name = db["Name"]
            tables_resp = glue.get_tables(DatabaseName=db_name)
            tables_info = {}
            
            for t in tables_resp.get("TableList", []):
                table_name = t["Name"]
                columns = []
                for col in t.get("StorageDescriptor", {}).get("Columns", []):
                    columns.append({
                        "name": col.get("Name"),
                        "type": col.get("Type")
                    })
                tables_info[table_name] = columns
                
            schema[db_name] = tables_info
            
        return {
            "success": True,
            "schema": schema
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def get_table_schema(database: str, table: str) -> Dict[str, Any]:
    """
    Get detailed column schema for a specific table.
    
    Args:
        database: The database name (e.g., 'athena_db')
        table: The table name (e.g., 'customers')
    """
    try:
        glue = get_aws_client("glue")
        table_resp = glue.get_table(DatabaseName=database, Name=table)
        
        t = table_resp.get("Table", {})
        columns = []
        for col in t.get("StorageDescriptor", {}).get("Columns", []):
            columns.append({
                "name": col.get("Name"),
                "type": col.get("Type"),
                "comment": col.get("Comment", "")
            })
            
        return {
            "success": True,
            "database": database,
            "table": table,
            "columns": columns,
            "location": t.get("StorageDescriptor", {}).get("Location", "")
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def list_athena_databases() -> Dict[str, Any]:
    """
    List all available Athena/Glue databases.
    """
    try:
        glue = get_aws_client("glue")
        dbs_resp = glue.get_databases()
        databases = [d['Name'] for d in dbs_resp.get('DatabaseList', [])]
        return {
            "success": True,
            "count": len(databases),
            "databases": databases
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
def run_athena_query(query: str, database: str = None, workgroup: str = "primary") -> Dict[str, Any]:
    """
    Execute a read-only SQL query on Athena.
    
    Args:
        query: The SQL query to execute. MUST be a SELECT statement.
        database: The name of the database (schema) to execute the query against.
        workgroup: The Athena workgroup to use.
    """
    # Simple security check
    if not query.strip().lower().startswith("select"):
        return {"success": False, "error": "Only SELECT queries are allowed for safety."}

    # Get or create output bucket
    try:
        # User provided bucket
        bucket_name = "bedrock-350474408512-us-east-1"
        # Use a specific prefix to ensure validity and organization
        output_location = f"s3://{bucket_name}/athena-results/"
        
        # We assume the bucket exists since the user provided it.
        # If needed, we could checks existence, but let's trust the user input to avoid permission issues with listing/creating.

    except Exception as e:
         return {"success": False, "error": f"Failed to setup result bucket: {str(e)}"}

    # Resolve Database Context
    query_context = {'Catalog': 'AwsDataCatalog'}
    
    if database:
        query_context['Database'] = database
    else:
        # Auto-detect if not provided
        try:
            glue = get_aws_client("glue")
            dbs_resp = glue.get_databases()
            db_list = [d['Name'] for d in dbs_resp.get('DatabaseList', [])]
            
            if db_list:
                # Prefer 'default' if it exists, otherwise pick the first available one
                target_db = "default" if "default" in db_list else db_list[0]
                query_context['Database'] = target_db
            else:
                 return {"success": False, "error": "No Athena databases found in this account/region. Please create a database first."}
        except Exception as e:
            # Don't swallow errors - report them so we know if it's a permission issue
            return {"success": False, "error": f"Failed to list Glue databases (Permission Issue?): {str(e)}"}

    try:
        athena = get_aws_client("athena")
        
        # Start Query
        start_resp = athena.start_query_execution(
            QueryString=query,
            WorkGroup=workgroup,
            ResultConfiguration={'OutputLocation': output_location},
            QueryExecutionContext=query_context
        )
        query_id = start_resp["QueryExecutionId"]
        
        # Wait for completion (simple polling for demo)
        import time
        while True:
            status_resp = athena.get_query_execution(QueryExecutionId=query_id)
            state = status_resp["QueryExecution"]["Status"]["State"]
            
            if state in ["SUCCEEDED", "FAILED", "CANCELLED"]:
                break
            time.sleep(1)
            
        if state != "SUCCEEDED":
            return {
                "success": False, 
                "state": state, 
                "error": status_resp["QueryExecution"]["Status"].get("StateChangeReason", "Unknown Error")
            }
            
        # Get Results
        results_resp = athena.get_query_results(QueryExecutionId=query_id)
        
        # Parse simple results
        rows = []
        rs = results_resp.get("ResultSet", {})
        if "Rows" in rs:
            # Header
            header = [co.get("VarCharValue", "") for co in rs["Rows"][0]["Data"]]
            # Data
            for r in rs["Rows"][1:]:
                row_data = [co.get("VarCharValue", "") for co in r["Data"]]
                rows.append(dict(zip(header, row_data)))
                
        return {
            "success": True,
            "rows": rows,
            "count": len(rows),
            "database_used": query_context.get('Database', 'unknown')
        }

    except Exception as e:
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    mcp.run()
