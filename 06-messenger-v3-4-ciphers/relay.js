// TP06 client side of the relay (same as TP05, with four cipher names and port 8763): the frames the pages
// exchange with server_4ciphers.py, and a connection that comes back by itself when the server restarts.
// The ciphers are in caesar.js, vigenere.js, substitution.js, transposition.js and suite.js.
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';

  const URL = 'ws://localhost:8763';
  const MAX_LENGTH = 10000; // same limit as server_4ciphers.py (a chat message, not a file)
  const CIPHERS = ['caesar', 'vigenere', 'substitution', 'transposition'];
  const TOO_LONG_MSG = 'This message is too long: ' + MAX_LENGTH + ' characters at most.';

  // The ONLY thing a page ever sends: the cipher name and the ciphertext. No plaintext, no key.
  function messageFrame(cipher, ciphertext) {
    return JSON.stringify({ type: 'message', cipher: cipher, ciphertext: ciphertext });
  }

  function sizeError(text) {
    return text.length > MAX_LENGTH ? TOO_LONG_MSG : null;
  }

  // Read a frame from the server. Never throws: anything unexpected gives null and is ignored.
  function parseFrame(raw) {
    let d;
    try {
      d = JSON.parse(raw);
    } catch (e) {
      return null;
    }
    if (d === null || typeof d !== 'object') return null;
    if (d.type === 'message' && CIPHERS.includes(d.cipher) && typeof d.ciphertext === 'string' &&
        typeof d.time === 'string') return d;
    if (d.type === 'sent' && Number.isInteger(d.delivered)) return d;
    if (d.type === 'online' && Number.isInteger(d.count)) return d;
    if (d.type === 'error' && typeof d.message === 'string') return d;
    return null;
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
        const frame = parseFrame(event.data);
        if (frame) options.onFrame(frame);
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

  // Short text for the status line of the pages.
  function statusText(state, info, online) {
    if (state === 'open') return 'Connected to the server · ' + online + ' online';
    if (state === 'connecting') return 'Connecting to ' + URL + '...';
    const why = info && info.code === 1009 ? 'the last frame was too big for the server. ' : '';
    return 'Not connected: ' + why + 'is the server running (run.bat)? Retrying in ' +
           Math.round((info ? info.retryIn : 1000) / 1000) + ' s.';
  }

  const api = { URL, MAX_LENGTH, TOO_LONG_MSG, messageFrame, sizeError, parseFrame, retryDelay, connect, statusText };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.Relay = api;
})(this);
