# Multithreaded Chat Server

A TCP chat server and client written in Python from the socket layer up. Supports chat rooms, private messages, and password-protected admin accounts. Each client runs on its own thread, with a lock guarding all shared state.

## Features

- Chat rooms: join or create one with `JOIN room_name`
- Private messaging: `MSG user:message`
- Room broadcast: `MSG message`
- Presence updates: online, offline, join and leave notices
- Admin accounts with password authentication
- `LIST` shows active users and rooms, `HELP` shows all commands

## Running it

```
python server.py
python client.py
```

Run the client in one or more separate terminals. Defaults to `127.0.0.1:1199`; change `HOST` and `PORT` at the top of each file.

## Design notes

- Thread per client: the server accepts connections in a loop and hands each socket to its own handler thread
- Shared state (`usernames`, `clients`, `rooms`) is guarded by a single `threading.Lock`, and broadcasts iterate over snapshots so sets are never resized mid-loop
- Disconnects are detected by empty reads and connection errors, with cleanup handled in one place

## Known limitations

- Passwords travel in plaintext, and the admin credentials in the source are demo placeholders
- No message framing: a message is assumed to fit in one `recv(1024)` call, so very long or rapid messages could coalesce
- Plain TCP on localhost by default, not hardened for the open internet

## Origin

Started as a university networking course project, later refactored for thread safety, specific error handling, and graceful shutdown.
