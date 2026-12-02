# 🔐 Secure Messenger with WebSocket Server

Complete encrypted messaging system with real WebSocket server communication.

## 📁 Files Included

1. **server.py** - Python WebSocket server (backend)
2. **sender_websocket.html** - Sender client page
3. **receiver_websocket.html** - Receiver client page

## 🎯 Architecture

```
┌─────────────┐          ┌─────────────┐          ┌─────────────┐
│   Sender    │          │   Server    │          │  Receiver   │
│   (HTML)    │  ◄────►  │  (Python)   │  ◄────►  │   (HTML)    │
└─────────────┘          └─────────────┘          └─────────────┘
     Encrypt                  Relay                   Decrypt
```

- **Sender**: Encrypts messages using Caesar or Vigenère cipher
- **Server**: Relays encrypted messages (doesn't decrypt them!)
- **Receiver**: Receives and decrypts messages in real-time

## 🚀 Installation & Setup

### Step 1: Install Python WebSocket Library

```bash
pip install websockets
```
cd messengerV2
### Step 2: Start the WebSocket Server

```bash
python server.py
```

You should see:
```
🔐 SECURE MESSENGER WEBSOCKET SERVER
🚀 Starting server on ws://localhost:8765
📡 Waiting for client connections...
```

**Keep this terminal window open!**

### Step 3: Open the Client Pages

1. Open **sender_websocket.html** in your browser (e.g., Chrome, Firefox)
2. Open **receiver_websocket.html** in another browser window/tab

Both should show "✓ Connected to Server"

### Step 4: Send Encrypted Messages!

**On Sender Page:**
1. Select encryption method (Caesar or Vigenère)
2. Enter encryption key
3. Type your message
4. Click "ENCRYPT & SEND MESSAGE"

**On Receiver Page:**
- Messages appear automatically in real-time!
- Shows both encrypted and decrypted versions

## 🔧 How It Works

### Sender Side:
```javascript
1. User types message: "Hello World"
2. Selects Caesar cipher, shift 3
3. Encrypts: "Khoor Zruog"
4. Sends via WebSocket: ws.send(encrypted_message)
```

### Server Side:
```python
1. Receives encrypted message from sender
2. Does NOT decrypt (maintains security!)
3. Relays to all other connected clients
4. Server only sees encrypted data
```

### Receiver Side:
```javascript
1. Receives encrypted message: "Khoor Zruog"
2. Knows cipher method and key
3. Decrypts: "Hello World"
4. Displays both versions
```

## 🔐 Security Features

✅ **End-to-End Encryption**: Messages encrypted on sender, decrypted on receiver
✅ **Server Blindness**: Server never sees plaintext messages
✅ **Two Cipher Methods**: Caesar (shift-based) and Vigenère (keyword-based)
✅ **Key Validation**: Ensures proper encryption keys
✅ **Real-Time Communication**: Instant message delivery via WebSockets

## 📝 Technical Details

### WebSocket Server (Python)
- **Language**: Python 3.7+
- **Library**: websockets
- **Port**: 8765
- **Protocol**: ws://localhost:8765

### Client Pages (HTML/JavaScript)
- **Connection**: Native WebSocket API
- **Encryption**: Client-side JavaScript
- **No external dependencies**: Pure HTML/CSS/JS

### Message Format:
```json
{
    "type": "encrypted_message",
    "original": "Hello World",
    "encrypted": "Khoor Zruog",
    "method": "caesar",
    "key": "3",
    "timestamp": "10:30:45 AM"
}
```

## 🐛 Troubleshooting

### "Disconnected" Status

**Problem**: Client shows "⚠ Disconnected"

**Solutions**:
1. Make sure server.py is running
2. Check if port 8765 is available
3. Try reloading the page
4. Check browser console for errors

### "Connection Refused"

**Problem**: Cannot connect to ws://localhost:8765

**Solutions**:
1. Restart server: `python server.py`
2. Check firewall settings
3. Try different browser

### Messages Not Appearing

**Problem**: Sender sends but receiver doesn't get messages

**Solutions**:
1. Check both clients show "✓ Connected"
2. Restart the server
3. Reload both pages
4. Check server terminal for errors

## 🎓 Educational Value

This project demonstrates:
- **WebSocket protocol** for real-time communication
- **Caesar cipher** (monoalphabetic substitution)
- **Vigenère cipher** (polyalphabetic substitution)
- **Client-server architecture**
- **End-to-end encryption** principles
- **Event-driven programming**
- **Asynchronous communication**

## 📚 Extending the Project

Ideas for enhancement:
1. Add user authentication
2. Implement RSA key exchange
3. Add message history database
4. Create group chat functionality
5. Add file encryption/transfer
6. Implement more cipher algorithms (AES, etc.)
7. Add message timestamps and read receipts
8. Create mobile-responsive design

## 🌐 Deployment Notes

For production use:
- Use secure WebSocket (wss://) instead of ws://
- Add SSL/TLS certificates
- Implement proper authentication
- Add rate limiting
- Use a production-grade server (e.g., Node.js, Django Channels)
- Deploy on cloud platforms (AWS, Heroku, etc.)

## 📖 References

- Caesar Cipher: https://en.wikipedia.org/wiki/Caesar_cipher
- Vigenère Cipher: https://en.wikipedia.org/wiki/Vigen%C3%A8re_cipher
- WebSocket API: https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API

---

**Made for educational purposes**
Perfect for learning cryptography and real-time communication!
