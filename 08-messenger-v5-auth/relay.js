// TP08 client side: the frames client_v5.html exchanges with server_v5.py, the username / password rules
// (the same as accounts.py, checked in the page only to explain mistakes early: the server decides), and a
// connection that comes back by itself when the server restarts (same connect() as TP05-TP07).
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';

  const URL = 'ws://localhost:8766';
  const MAX_LENGTH = 10000;  // same limits as server_v5.py / accounts.py
  const MIN_NAME = 3;
  const MAX_NAME = 20;
  const MIN_PASSWORD = 8;
  const MAX_PASSWORD = 256;
  const CIPHERS = ['caesar', 'vigenere', 'substitution', 'transposition'];
  const TOO_LONG_MSG = 'This message is too long: ' + MAX_LENGTH + ' characters at most.';

  const frame = (data) => JSON.stringify(data);
  const registerFrame = (username, password) => frame({ type: 'register', username: username, password: password });
  const loginFrame = (username, password) => frame({ type: 'login', username: username, password: password });
  const resumeFrame = (token) => frame({ type: 'resume', token: token }); // after a refresh: the token, not the password
  const logoutFrame = () => frame({ type: 'logout' });
  // A message carries the recipient, the cipher name and the ciphertext ONLY: no plaintext, no key.
  const messageFrame = (target, cipher, ciphertext) =>
    frame({ type: 'message', target: target, cipher: cipher, ciphertext: ciphertext });
  const historyFrame = (target) => frame({ type: 'history', target: target });
  const profileFrame = (displayName, bio, color) =>
    frame({ type: 'profile', profile: { display_name: displayName, bio: bio, color: color } });

  // Same rule as accounts.check_username: 3-20 letters (any alphabet), digits, _ - . and no spaces.
  // Whether the name is already taken, only the server knows.
  function checkUsername(name) {
    const clean = name.trim().normalize('NFC');
    if (clean.length < MIN_NAME || clean.length > MAX_NAME) return 'The username must have ' + MIN_NAME + ' to ' + MAX_NAME + ' characters.';
    if (!/^[\p{L}\p{N}_.-]+$/u.test(clean)) return 'Use only letters, digits and _ - . in a username (no spaces).';
    return null;
  }

  function checkPassword(password, again) {
    if (password.length < MIN_PASSWORD) return 'The password must have at least ' + MIN_PASSWORD + ' characters.';
    if (password.length > MAX_PASSWORD) return 'The password is too long (' + MAX_PASSWORD + ' characters at most).';
    if (password !== again) return 'The two passwords are different.';
    return null;
  }

  function sizeError(text) {
    return text.length > MAX_LENGTH ? TOO_LONG_MSG : null;
  }

  const isText = (v) => typeof v === 'string';
  const isMessage = (m) => m !== null && typeof m === 'object' && isText(m.sender) && isText(m.target) &&
    CIPHERS.includes(m.cipher) && isText(m.ciphertext) && isText(m.time);
  const isProfile = (p) => p !== null && typeof p === 'object' && isText(p.display_name) && isText(p.bio) && isText(p.color);

  // Read a frame from the server. Never throws: anything unexpected gives null and is ignored.
  function parseFrame(raw) {
    let d;
    try {
      d = JSON.parse(raw);
    } catch (e) {
      return null;
    }
    if (d === null || typeof d !== 'object') return null;
    switch (d.type) {
      case 'registered':
        return isText(d.username) ? d : null;
      case 'welcome': // logged in (with the password or with the token)
        return isText(d.username) && isText(d.token) && isProfile(d.profile) ? d : null;
      case 'users': // who is logged in now
        return Array.isArray(d.users) && d.users.every((u) => isProfile(u) && isText(u.username)) ? d : null;
      case 'message':
        return isMessage(d) ? d : null;
      case 'history': // a stored message in an unexpected shape is skipped, not the whole history
        return isText(d.target) && Array.isArray(d.messages) ? { ...d, messages: d.messages.filter(isMessage) } : null;
      case 'profile':
        return isProfile(d.profile) ? d : null;
      case 'logged_out':
        return d;
      case 'error': // about = the type of the refused frame: "login", "register", "message", "profile"...
        return isText(d.about) && isText(d.message) ? d : null;
      default:
        return null;
    }
  }

  // Wait 1 s, 2 s, 4 s, 8 s, then 10 s between attempts: quick when the server comes back,
  // without hammering it while it is down.
  function retryDelay(attempt) {
    return Math.min(10000, 1000 * Math.pow(2, attempt));
  }

  // Open the connection and keep it open.
  //   options.onStatus(state, info): state = 'connecting' | 'open' | 'closed' (info = { code, retryIn })
  //   options.onFrame(frame): a valid frame from the server (see parseFrame)
  //   options.WebSocket / options.setTimeout: only given by the tests (fake network)
  // Returns { send(text) -> true if handed to the browser, false when not connected; close() }.
  function connect(options) {
    const WS = options.WebSocket || root.WebSocket;
    const later = options.setTimeout || setTimeout;
    let ws = null;
    let attempt = 0;
    let stopped = false;

    function open() {
      options.onStatus('connecting');
      ws = new WS(options.url || URL);
      ws.onopen = () => {
        attempt = 0;
        options.onStatus('open');
      };
      ws.onmessage = (event) => {
        const parsed = parseFrame(event.data);
        if (parsed) options.onFrame(parsed);
      };
      // An error is always followed by "close", which does the work: nothing to do in onerror.
      ws.onclose = (event) => {
        if (stopped) return;
        const retryIn = retryDelay(attempt++);
        options.onStatus('closed', { code: event.code, retryIn: retryIn });
        later(open, retryIn);
      };
    }

    open();
    return {
      send(text) {
        if (!ws || ws.readyState !== 1) return false; // 1 = OPEN
        ws.send(text);
        return true;
      },
      close() {
        stopped = true;
        if (ws) ws.close();
      },
    };
  }

  // Short text for the status line of the page.
  function statusText(state, info, username) {
    if (state === 'open') return username ? 'Connected as @' + username : 'Connected: please log in';
    if (state === 'connecting') return 'Connecting to ' + URL + '...';
    const why = info && info.code === 1009 ? 'the last frame was too big for the server. ' : '';
    return 'Not connected: ' + why + 'is the server running (run.bat)? Retrying in ' +
           Math.round((info ? info.retryIn : 1000) / 1000) + ' s.';
  }

  const api = { URL, MAX_LENGTH, MIN_NAME, MAX_NAME, MIN_PASSWORD, MAX_PASSWORD, TOO_LONG_MSG, registerFrame, loginFrame,
                resumeFrame, logoutFrame, messageFrame, historyFrame, profileFrame, checkUsername, checkPassword, sizeError,
                parseFrame, retryDelay, connect, statusText };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.Relay = api;
})(this);
