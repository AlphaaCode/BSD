#!/usr/bin/env python3
import asyncio
import websockets
import json
import os
import hashlib
import secrets
from datetime import datetime

# Configuration
USERS_FILE = 'users.json'
PORT = 8766 # each messenger TP has its own port (V2 8762, V3 8763, V4 8764)

# Global State
connected_clients = {} # {websocket: {"username": str, "token": str}}
connected_clients = {} # {websocket: {"username": str, "token": str}}
users_db = {} # {username: {"password_hash": str, "salt": str, "profile": dict}}
active_sessions = {} # {username: token}

def load_users():
    global users_db
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r') as f:
                users_db = json.load(f)
            print(f"✓ Loaded {len(users_db)} users from disk.")
        except Exception as e:
            print(f"⚠ Error loading users: {e}")
            users_db = {}
    else:
        print("ℹ No existing user database found. Starting fresh.")

def save_users():
    try:
        with open(USERS_FILE, 'w') as f:
            json.dump(users_db, f, indent=4)
    except Exception as e:
        print(f"⚠ Error saving users: {e}")

# --- CHAT HISTORY ---
CHATS_FILE = 'chats.json'
chats_db = [] # List of message objects

def load_chats():
    global chats_db
    if os.path.exists(CHATS_FILE):
        try:
            with open(CHATS_FILE, 'r') as f:
                chats_db = json.load(f)
            print(f"✓ Loaded {len(chats_db)} messages from disk.")
        except Exception as e:
            print(f"⚠ Error loading chats: {e}")
            chats_db = []
    else:
        print("ℹ No existing chat history found.")

def save_chats():
    try:
        with open(CHATS_FILE, 'w') as f:
            json.dump(chats_db, f, indent=4)
    except Exception as e:
        print(f"⚠ Error saving chats: {e}")

def save_message_to_history(msg):
    chats_db.append(msg)
    save_chats()

def get_chat_history(user1, target):
    if target == 'global':
        return [m for m in chats_db if m.get('target') == 'global']
    else:
        # Private chat between user1 and target
        # Include messages where (sender=user1 AND target=target) OR (sender=target AND target=user1)
        return [
            m for m in chats_db 
            if (m.get('sender') == user1 and m.get('target') == target) or 
               (m.get('sender') == target and m.get('target') == user1)
        ]

def hash_password(password, salt=None):
    if not salt:
        salt = secrets.token_hex(16)
    # Use a simple hash for this prototype (PBKDF2 is better for prod)
    hash_obj = hashlib.sha256((password + salt).encode())
    return hash_obj.hexdigest(), salt

async def broadcast_user_list():
    """Send the list of online users to everyone"""
    online_users = []
    for ws, data in connected_clients.items():
        if data.get("username"):
            user_info = users_db.get(data["username"], {}).get("profile", {})
            user_info["username"] = data["username"]
            user_info["status"] = "online"
            online_users.append(user_info)
    
    message = {
        "type": "user_list",
        "users": online_users
    }
    
    if connected_clients:
        await asyncio.gather(*[
            client.send(json.dumps(message))
            for client in connected_clients.keys()
        ])

async def handler(websocket):
    print(f"→ New connection: {websocket.remote_address}")
    
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                msg_type = data.get('type')

                # --- AUTHENTICATION ---
                if msg_type == 'register':
                    username = data.get('username')
                    password = data.get('password')
                    
                    if not username or not password:
                        await websocket.send(json.dumps({"type": "error", "message": "Missing fields"}))
                        continue
                        
                    if username in users_db:
                        await websocket.send(json.dumps({"type": "error", "message": "Username taken"}))
                        continue
                        
                    p_hash, salt = hash_password(password)
                    users_db[username] = {
                        "password_hash": p_hash,
                        "salt": salt,
                        "profile": {
                            "display_name": username,
                            "bio": "New to Messenger V5",
                            "color": "#00d9ff"
                        }
                    }
                    save_users()
                    print(f"✓ Registered new user: {username}")
                    await websocket.send(json.dumps({"type": "register_success", "message": "Account created!"}))

                elif msg_type == 'login':
                    username = data.get('username')
                    password = data.get('password')
                    
                    user = users_db.get(username)
                    if not user:
                        await websocket.send(json.dumps({"type": "error", "message": "Invalid credentials"}))
                        continue
                        
                    p_hash, _ = hash_password(password, user['salt'])
                    if p_hash == user['password_hash']:
                        # Success
                        token = secrets.token_hex(32)
                        active_sessions[username] = token
                        connected_clients[websocket] = {"username": username, "token": token}
                        print(f"✓ {username} logged in")
                        
                        await websocket.send(json.dumps({
                            "type": "login_success", 
                            "token": token,
                            "username": username,
                            "profile": user['profile']
                        }))
                        await broadcast_user_list()
                    else:
                        await websocket.send(json.dumps({"type": "error", "message": "Invalid credentials"}))

                elif msg_type == 'login_token':
                    username = data.get('username')
                    token = data.get('token')
                    
                    if not username or not token:
                        await websocket.send(json.dumps({"type": "error", "message": "Missing credentials"}))
                        continue
                        
                    # Validate token
                    if username in active_sessions and active_sessions[username] == token:
                        # Success
                        connected_clients[websocket] = {"username": username, "token": token}
                        print(f"✓ {username} logged in via token")
                        
                        user = users_db.get(username)
                        await websocket.send(json.dumps({
                            "type": "login_success", 
                            "token": token,
                            "username": username,
                            "profile": user['profile']
                        }))
                        await broadcast_user_list()
                    else:
                        await websocket.send(json.dumps({"type": "error", "message": "Invalid or expired session"}))

                # --- AUTHENTICATED ACTIONS ---
                elif msg_type == 'message':
                    # Verify Auth
                    if websocket not in connected_clients:
                        await websocket.send(json.dumps({"type": "error", "message": "Not authenticated"}))
                        continue
                        
                    sender = connected_clients[websocket]['username']
                    target = data.get('target', 'global') # 'global' or username
                    payload = {
                        "type": "message",
                        "sender": sender,
                        "target": target,
                        "encrypted": data.get('encrypted'),
                        "method": data.get('method'),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Save to history
                    save_message_to_history(payload)

                    if target == 'global':
                        # Broadcast to all
                        recipients = connected_clients.keys()
                    else:
                        # DM
                        recipients = [ws for ws, meta in connected_clients.items() 
                                    if meta['username'] == target or ws == websocket]
                    
                    if recipients:
                        await asyncio.gather(*[client.send(json.dumps(payload)) for client in recipients])

                elif msg_type == 'get_history':
                    if websocket not in connected_clients: continue
                    username = connected_clients[websocket]['username']
                    target = data.get('target')
                    
                    history = get_chat_history(username, target)
                    await websocket.send(json.dumps({
                        "type": "history",
                        "target": target,
                        "messages": history
                    }))

                elif msg_type == 'update_profile':
                    if websocket not in connected_clients: continue
                    username = connected_clients[websocket]['username']
                    
                    new_profile = data.get('profile', {})
                    # Merge updates
                    users_db[username]['profile'].update(new_profile)
                    save_users()
                    
                    await websocket.send(json.dumps({"type": "profile_updated", "profile": users_db[username]['profile']}))
                    await broadcast_user_list()

            except json.JSONDecodeError:
                pass
            except Exception as e:
                print(f"⚠ Error processing message: {e}")

    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        if websocket in connected_clients:
            username = connected_clients[websocket]['username']
            del connected_clients[websocket]
            print(f"✗ {username} disconnected")
            await broadcast_user_list()

async def main():
    load_users()
    load_chats()
    print("="*60)
    print("🔐 MESSENGER V5 SERVER (Auth & Profiles)")
    print(f"🚀 Running on ws://localhost:{PORT}")
    print("="*60)
    async with websockets.serve(handler, "localhost", PORT):
        await asyncio.Future()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
