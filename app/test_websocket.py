import asyncio
import websockets

async def send_message(websocket):
    await websocket.send("Hello from Python WebSocket client!")

async def receive_message(websocket):
    response = await websocket.recv()
    print(f"Received: {response}")

async def test_websocket():
    uri = "ws://localhost:8000/chat/1/2"  # Replace with correct sender_id and receiver_id
    async with websockets.connect(uri) as websocket:
        send_task = asyncio.create_task(send_message(websocket))
        receive_task = asyncio.create_task(receive_message(websocket))
        await asyncio.gather(send_task, receive_task)

asyncio.run(test_websocket())
