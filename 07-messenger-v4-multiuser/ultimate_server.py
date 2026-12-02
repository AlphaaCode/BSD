#!/usr/bin/env python3
"""
Ultimate Encrypted Messenger WebSocket Server
Bi-directional communication with 4 cipher methods
Like Telegram - real-time, multi-user support
"""

import asyncio
import websockets
import json
from datetime import datetime

# Store connected clients with usernames
connected_clients = {}
client_counter = 0

async def handler(websocket):
    """Handle incoming WebSocket connections"""
    global client_counter
    client_counter += 1
    client_id = f"User{client_counter}"

    connected_clients[websocket] = {
        "id": client_id,
        "username": client_id,
        "connected_at": datetime.now().isoformat()
    }

    print(f"✓ {client_id} connected. Total clients: {len(connected_clients)}")

    try:
        # Send welcome message with client info
        await websocket.send(json.dumps({
            "type": "connection",
            "message": "Connected to Ultimate Encrypted Messenger",
            "client_id": client_id,
            "total_users": len(connected_clients),
            "timestamp": datetime.now().isoformat()
        }))

        # Broadcast user joined to others
        await broadcast_system_message(f"{client_id} joined the chat", exclude=websocket)

        # Listen for messages from this client
        async for message in websocket:
            try:
                data = json.loads(message)
                msg_type = data.get('type', 'unknown')

                if msg_type == 'set_username':
                    # User sets custom username
                    new_name = data.get('username', client_id)
                    old_name = connected_clients[websocket]['username']
                    connected_clients[websocket]['username'] = new_name
                    print(f"   📝 {old_name} changed name to {new_name}")
                    await broadcast_system_message(f"{old_name} is now known as {new_name}")

                elif msg_type == 'encrypted_message':
                    # Regular encrypted message
                    sender = connected_clients[websocket]['username']
                    data['sender'] = sender
                    data['sender_id'] = connected_clients[websocket]['id']

                    print(f"📨 Message from {sender}")
                    print(f"   Cipher: {data.get('method')}")
                    print(f"   Encrypted: {data.get('encrypted')[:50]}...")

                    # Broadcast to ALL clients (including sender for confirmation)
                    await asyncio.gather(*[
                        client.send(json.dumps(data))
                        for client in connected_clients.keys()
                    ])

                    print(f"   ✓ Broadcasted to {len(connected_clients)} client(s)")

                elif msg_type == 'typing':
                    # Typing indicator
                    sender = connected_clients[websocket]['username']
                    data['sender'] = sender
                    # Send to all except sender
                    await asyncio.gather(*[
                        client.send(json.dumps(data))
                        for client in connected_clients.keys()
                        if client != websocket
                    ])

            except json.JSONDecodeError:
                print("⚠ Received invalid JSON")
            except Exception as e:
                print(f"⚠ Error processing message: {e}")

    except websockets.exceptions.ConnectionClosed:
        print(f"✗ {connected_clients[websocket]['username']} disconnected")
    finally:
        # Remove client and notify others
        username = connected_clients[websocket]['username']
        del connected_clients[websocket]
        print(f"✓ {username} removed. Total clients: {len(connected_clients)}")
        await broadcast_system_message(f"{username} left the chat")

async def broadcast_system_message(message, exclude=None):
    """Broadcast system message to all clients"""
    data = {
        "type": "system_message",
        "message": message,
        "timestamp": datetime.now().isoformat()
    }
    clients_to_notify = [c for c in connected_clients.keys() if c != exclude]
    if clients_to_notify:
        await asyncio.gather(*[
            client.send(json.dumps(data))
            for client in clients_to_notify
        ])

async def main():
    """Start the WebSocket server"""
    print("="*70)
    print("🔐 ULTIMATE ENCRYPTED MESSENGER SERVER")
    print("="*70)
    print("\n🚀 Starting server on ws://localhost:8764")
    print("📡 Waiting for connections...")
    print("\n✅ Features:")
    print("   • 4 Cipher Methods (Caesar, Vigenère, Substitution, Transposition)")
    print("   • Bi-directional messaging")
    print("   • Multi-user support")
    print("   • Real-time notifications")
    print("   • Username customization\n")

    async with websockets.serve(handler, "localhost", 8764):
        await asyncio.Future()  # Run forever

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
