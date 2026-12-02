// TP04 "channel": the list of messages that the sender and the receiver tabs share through the browser's
// localStorage. It plays the role of the network. Anyone who can read it can see everything in it
// (here: any page opened from the same place, or you with F12 > Application > Local Storage), so the
// channel holds ONLY ciphertext: never the plaintext, never the key. The key is agreed in advance and
// typed on both sides; that is the "pre-shared key" of symmetric encryption.
// The name of the cipher travels with the message: it is not a secret (Kerckhoffs: only the key is).
// Plain script on purpose: works with <script src> on a double-clicked file, and Node can require() it.
(function (root) {
  'use strict';

  const STORAGE_KEY = 'tp04-channel'; // new name: the old version stored plaintext + key under "messages"
  const CIPHERS = ['caesar', 'vigenere'];
  // A chat message, not a file: a huge text would also freeze the page while the browser lays it out.
  const MAX_LENGTH = 10000;
  const TOO_LONG_MSG = 'This message is too long: ' + MAX_LENGTH + ' characters at most.';
  const FULL_MSG = 'The channel is full (a browser keeps only about 5 MB per site). ' +
                   'Clear it on the receiver page, or send a shorter message.';
  const UNAVAILABLE_MSG = 'This browser does not let the page use localStorage (private mode or blocked storage), ' +
                          'so the two tabs cannot talk. Use a normal Chrome or Edge window.';

  // What travels in the channel. Nothing else: no plaintext, no key.
  function makeMessage(cipher, ciphertext, now) {
    return { time: (now || new Date()).toISOString(), cipher: cipher, ciphertext: ciphertext };
  }

  function isMessage(m) {
    return m !== null && typeof m === 'object' && CIPHERS.includes(m.cipher) &&
           typeof m.ciphertext === 'string' && m.ciphertext.length <= MAX_LENGTH && typeof m.time === 'string';
  }

  // Error message to show when a text cannot be sent because of its size, or null.
  function sizeError(text) {
    return text.length > MAX_LENGTH ? TOO_LONG_MSG : null;
  }

  // Read the channel without ever crashing: an empty or broken channel (hand edit, other program) gives
  // no messages, and entries that are not valid messages are counted as skipped instead of breaking the page.
  function parseChannel(raw) {
    if (raw === null || raw === undefined || raw === '') return { messages: [], skipped: 0, broken: false };
    let list;
    try {
      list = JSON.parse(raw);
    } catch (e) {
      return { messages: [], skipped: 0, broken: true };
    }
    if (!Array.isArray(list)) return { messages: [], skipped: 0, broken: true };
    const messages = list.filter(isMessage);
    return { messages: messages, skipped: list.length - messages.length, broken: false };
  }

  function read(storage) {
    return parseChannel(storage.getItem(STORAGE_KEY));
  }

  // Add one message. Throws an Error with a friendly message when the browser refuses (storage full).
  // ponytail: read-modify-write, two senders writing at the same instant could lose one message; the
  // WebSocket server of TP05 removes the problem (one place receives everything in order).
  function append(storage, message) {
    if (!isMessage(message)) throw new Error('Not a valid message.');
    const messages = read(storage).messages;
    messages.push(message);
    try {
      storage.setItem(STORAGE_KEY, JSON.stringify(messages));
    } catch (e) {
      throw new Error(FULL_MSG);
    }
    return messages.length;
  }

  function clear(storage) {
    storage.removeItem(STORAGE_KEY);
  }

  // localStorage can be missing or throw (private mode, blocked cookies): find out once, at start.
  function getStorage(win) {
    try {
      const s = win.localStorage;
      s.getItem(STORAGE_KEY);
      return s;
    } catch (e) {
      return null;
    }
  }

  const api = { STORAGE_KEY, MAX_LENGTH, TOO_LONG_MSG, FULL_MSG, UNAVAILABLE_MSG, makeMessage, isMessage, sizeError, parseChannel, read, append, clear, getStorage };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.Channel = api;
})(this);
