import asyncio
from agent.graph import create_graph
from langchain_core.messages import HumanMessage

async def main():
    print("Initializing graph...")
    app = create_graph()
    
    print("Running agent...")
    inputs = {"messages": [HumanMessage(content="List the files in the current directory")]}
    config = {"configurable": {"thread_id": "1"}}
    
    async for event in app.astream(inputs, config=config):
        for key, value in event.items():
            print(f"\nNode '{key}':")
            if "messages" in value:
                print(value["messages"][-1].content)
            elif "plan" in value:
                print(f"Plan: {value['plan']}")

if __name__ == "__main__":
    asyncio.run(main())
