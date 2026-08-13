import asyncio
import websockets
import json

async def main():
    async with websockets.connect("ws://127.0.0.1:8000/ws") as ws:
        # First message is initial state telemetry
        init_msg = await ws.recv()
        print("Initial state:", init_msg)

        # Send start action
        await ws.send(json.dumps({"action": "start"}))
        
        # Read messages for 3 seconds
        for i in range(5):
            msg = await ws.recv()
            print(f"Message {i+1}: {msg}")

if __name__ == "__main__":
    asyncio.run(main())
