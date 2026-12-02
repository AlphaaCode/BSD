#!/usr/bin/env python3
"""
Encrypted Messenger WebSocket Server
This server relays encrypted messages between sender and receiver clients.
It does NOT decrypt messages - encryption/decryption happens on the client side.
"""

import asyncio
import websockets
import json
from datetime import datetime

# Store connected clients
connected_clients = set()

async def handler(websocket):
    """Handle incoming WebSocket connections"""
    connected_clients.add(websocket)
    print(f"✓ New client connected. Total clients: {len(connected_clients)}")
    
    try:
        await websocket.send(json.dumps({
            "type": "connection",
            "message": "Connected to Secure Messenger Server",
            "timestamp": datetime.now().isoformat()
        }))
        
        async for message in websocket:
            try:
                data = json.loads(message)
                print(f"📨 Received message: {data.get('type', 'unknown')}")
                
                if data.get('type') == 'encrypted_message':
                    print(f"   Cipher: {data.get('method')}, Key: {data.get('key')}")
                    print(f"   Encrypted: {data.get('encrypted')[:50]}...")
                    
                    websockets_to_send = connected_clients - {websocket}
                    if websockets_to_send:
                        # Broadcast concurrently and properly await coroutines
                        await asyncio.gather(*[
                            client.send(json.dumps(data))
                            for client in websockets_to_send
                        ])
                        print(f"   ✓ Relayed to {len(websockets_to_send)} client(s)")
                    else:
                        print("   ⚠ No other clients connected to receive message")
                        
            except json.JSONDecodeError:
                print("⚠ Received invalid JSON")
            except Exception as e:
                print(f"⚠ Error processing message: {e}")
                
    except websockets.exceptions.ConnectionClosed:
        print("✗ Client disconnected")
    finally:
        connected_clients.remove(websocket)
        print(f"✓ Client removed. Total clients: {len(connected_clients)}")

async def main():
    print("="*60)
    print("🔐 SECURE MESSENGER WEBSOCKET SERVER")
    print("="*60)
    print("\n🚀 Starting server on ws://localhost:8762")
    print("📡 Waiting for client connections...\n")
    
    async with websockets.serve(handler, "localhost", 8762):
        await asyncio.Future()  # Run forever

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
