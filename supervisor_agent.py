"""Compatibility wrapper around the LangGraph supervisor (dynamic locality parsing)."""

class EstateAISupervisor:
    async def process_query(self, query: str):
        from backend.langgraph_supervisor import run_estateai
        return await run_estateai(query)