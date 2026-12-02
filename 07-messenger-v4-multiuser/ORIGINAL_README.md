# 🔐 Ultimate Encrypted Messenger

A real-time, bi-directional encrypted messaging application like Telegram, supporting 4 classical cipher methods.

## ✨ Features

### 🎯 Core Capabilities
- **Bi-directional Communication**: Both users can send and receive messages
- **Real-time Messaging**: Instant delivery via WebSocket
- **Multi-user Support**: Multiple users can join the same chat room
- **4 Cipher Methods**: Caesar, Vigenère, Substitution, Transposition
- **End-to-End Encryption**: Messages encrypted before transmission
- **Dynamic Views**: Simple or detailed view modes
- **Typing Indicators**: See when others are typing
- **System Notifications**: User join/leave alerts
- **Modern UI**: Telegram-inspired interface with gradients and animations

### 🔐 Supported Ciphers

| Cipher         | Description                          | Key Type           |
|----------------|--------------------------------------|-------------------|
| Caesar         | Shift-based substitution             | Number (1-25)     |
| Vigenère       | Polyalphabetic keyword encryption    | Keyword (letters) |
| Substitution   | Monoalphabetic letter mapping        | 26-letter string  |
| Transposition  | Columnar rearrangement               | Keyword (letters) |

## 📦 Files

```
ultimate_server.py        - WebSocket server (Python)
ultimate_messenger.html   - Client interface (HTML/JS)
README.md                 - This documentation
```

## 🚀 Installation & Setup

### Prerequisites
- Python 3.7+
- Modern web browser (Chrome, Firefox, Edge)
- `websockets` Python library

### Step 1: Install Dependencies

```bash
pip install websockets
```

### Step 2: Start the Server

```bash
python ultimate_server.py
```

Expected output:
```
🔐 ULTIMATE ENCRYPTED MESSENGER SERVER
🚀 Starting server on ws://localhost:8765
📡 Waiting for connections...

✅ Features:
   • 4 Cipher Methods (Caesar, Vigenère, Substitution, Transposition)
   • Bi-directional messaging
   • Multi-user support
   • Real-time notifications
   • Username customization
```

### Step 3: Open Client(s)

1. Open `ultimate_messenger.html` in your browser
2. Open another instance in a different browser/tab/window
3. Open on different computers (see Multi-PC Setup below)

## 💬 How to Use

### Sending Messages

1. **Select Cipher Method**: Choose from dropdown (Caesar, Vigenère, etc.)
2. **Enter Key**: 
   - Caesar: Number 1-25
   - Vigenère: Keyword like "SECRET"
   - Substitution: 26-letter alphabet like "PHQGIUMEAYLNOFDXJKRCVSTZWB"
   - Transposition: Keyword like "CRYPTO"
3. **Type Message**: Enter your message in the text area
4. **Send**: Click SEND or press Enter

### Receiving Messages

- Messages appear automatically in real-time
- Your messages appear on the right (cyan)
- Others' messages appear on the left (purple)
- System messages appear in the center (gray)

### View Modes

**Simple View** (💬):
- Shows only decrypted messages
- Clean, distraction-free interface
- Perfect for normal chatting

**Detailed View** (🔍):
- Shows encrypted text
- Displays cipher method and key
- Educational mode to see how encryption works

## 🎨 Interface Overview

```
┌─────────────────────────────────────────┐
│  🔐 Ultimate Encrypted Messenger   🟢   │ ← Header
├─────────────────────────────────────────┤
│                                         │
│  User1: Hello!                          │ ← Other's message
│  ┌──────────────┐                       │
│  │ Caesar | 3   │                       │
│  └──────────────┘                       │
│                                         │
│                        Hi there! ┌─┐   │ ← Your message
│                                  └─┘   │
│                                         │
├─────────────────────────────────────────┤
│ [Caesar ▼] [Key: 3     ]               │ ← Cipher config
│ [Type message here...        ] [SEND]  │ ← Input area
└─────────────────────────────────────────┘
```

## 🌐 Multi-User / Multi-PC Setup

### Same Computer
- Open multiple browser windows/tabs with `ultimate_messenger.html`
- Each tab acts as a separate user
- All messages are shared in real-time

### Different Computers (LAN)

#### Server Setup (PC 1):
1. Find PC 1's IP address:
   ```bash
   # Windows
   ipconfig

   # Linux/Mac
   ifconfig
   ```

2. Edit `ultimate_server.py`, change:
   ```python
   websockets.serve(handler, "localhost", 8765)
   ```
   to:
   ```python
   websockets.serve(handler, "0.0.0.0", 8765)
   ```

3. Start server:
   ```bash
   python ultimate_server.py
   ```

#### Client Setup (All PCs):
1. Open `ultimate_messenger.html` in a text editor
2. Find this line:
   ```javascript
   ws = new WebSocket('ws://localhost:8765');
   ```
3. Change to PC 1's IP:
   ```javascript
   ws = new WebSocket('ws://192.168.1.100:8765');
   ```
4. Save and open in browser

#### Firewall:
- Allow port 8765 through firewall on server PC
- Windows: Settings → Firewall → Allow app
- Linux: `sudo ufw allow 8765`

## 🔧 Technical Details

### WebSocket Communication Flow

```
Client 1                Server              Client 2
   │                      │                    │
   ├──Connect──────────>  │ <──Connect─────────┤
   │  (User1 joins)       │   (User2 joins)    │
   │                      │                    │
   ├──Encrypted Msg────> │                    │
   │  {cipher, key}       │                    │
   │                      ├──Broadcast──────>  │
   │                      │                    │
   │                      │ <──Encrypted Msg───┤
   │ <──Broadcast─────────┤                    │
```

### Message Format

```json
{
  "type": "encrypted_message",
  "sender": "User1",
  "sender_id": "User1",
  "original": "Hello World",
  "encrypted": "Khoor Zruog",
  "method": "caesar",
  "key": "3",
  "timestamp": "10:30:45 PM"
}
```

### Security Architecture

1. **Client-Side Encryption**: Messages encrypted in browser before sending
2. **Server Blindness**: Server only relays encrypted data
3. **End-to-End**: Only sender and receiver can decrypt
4. **Key Management**: Users share keys out-of-band

## 🎓 Educational Value

Perfect for learning:
- **Cryptography**: Classical cipher algorithms
- **WebSocket**: Real-time bidirectional communication
- **Client-Server Architecture**: Modern web application design
- **JavaScript**: DOM manipulation, async programming
- **Python**: Async/await, WebSocket servers

## 🐛 Troubleshooting

### "Disconnected" Status

**Problem**: Client shows disconnected

**Solutions**:
1. Ensure server is running
2. Check WebSocket URL is correct
3. Verify firewall allows port 8765
4. Try reloading the page

### Messages Not Appearing

**Problem**: Sent messages don't show up for other users

**Solutions**:
1. Check both clients are connected (green dot)
2. Verify same server is being used
3. Check browser console for errors (F12)
4. Restart server and reconnect clients

### Decryption Errors

**Problem**: Received messages show garbled text

**Solutions**:
1. Ensure sender and receiver use same key
2. Verify cipher method matches
3. Check key format is correct for cipher type

## 📚 Examples

### Example 1: Caesar Cipher Chat
```
User1 sends: "Meet at noon"
Cipher: Caesar, Key: 5
Encrypted: "Rjjy fy stts"
User2 receives and decrypts: "Meet at noon"
```

### Example 2: Vigenère Cipher Chat
```
User2 sends: "Secret message"
Cipher: Vigenère, Key: "CRYPTO"
Encrypted: "Ugktgv qguucig"
User1 receives and decrypts: "Secret message"
```

## 🚧 Future Enhancements

Ideas for extending the project:
- [ ] User authentication
- [ ] Private rooms/channels
- [ ] File encryption and transfer
- [ ] RSA key exchange
- [ ] AES encryption support
- [ ] Message history persistence
- [ ] User profiles and avatars
- [ ] Dark/light theme toggle
- [ ] Mobile responsive design
- [ ] Voice message encryption

## 📖 References

- Caesar Cipher: https://en.wikipedia.org/wiki/Caesar_cipher
- Vigenère Cipher: https://en.wikipedia.org/wiki/Vigen%C3%A8re_cipher
- Substitution Cipher: https://en.wikipedia.org/wiki/Substitution_cipher
- Transposition Cipher: https://en.wikipedia.org/wiki/Transposition_cipher
- WebSocket API: https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API

## 📄 License

Educational purposes only. Perfect for cryptography and network programming courses.

---

**Made with 🔐 for learning cryptography and real-time communication**
