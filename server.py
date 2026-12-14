# Nour Diab
# Importing socket and threading libraries
import socket
import threading

# Specifying the port number and host IP address
HOST = '127.0.0.1'
PORT = 1199

# Demo admin accounts. A real deployment would load credentials from a
# config file or environment variables, never from source code.
admins = {'admin1': 'demo123', 'admin2': 'demo456'}

# Maps client socket to its username
usernames = {}

# Maps client socket to the room they are in
clients = {}

# Maps room name to client set in that room
rooms = {"Main Room": set()}

# Guards the shared state above (usernames, clients, rooms).
# Every client runs in its own thread, so all mutations and iterations
# of these structures happen under this lock to prevent race conditions.
lock = threading.Lock()

# Send private message to another client (if found)
def privateChat(receiver, msg, sender):
    # Snapshot under the lock so another thread can't resize the dict mid-iteration
    with lock:
        targets = list(usernames.items())
    for client, nickname in targets:
        if nickname == receiver:
            client.send(msg.encode())
            return
    sender.send(("Error! " + receiver + " does not exist.").encode())

# Displays message or notification to all clients in the room except the sender
def display(msg, room, sender):
    # Snapshot the room under the lock so another thread can't resize the set mid-iteration
    with lock:
        members = list(rooms.get(room, ()))
    for client in members:
        if client != sender:
            client.send(msg.encode())

# Removes a disconnected client from all shared state and notifies their room
def disconnect(client, username):
    with lock:
        room = clients.pop(client, None)
        usernames.pop(client, None)
        if room is not None:
            rooms[room].discard(client)
    if room is not None:
        display(username + " went offline.", room, client)
    client.close()

# Handles all client actions and commands
def handle(client):
    # Ask for username. If the client disconnects mid-negotiation, close and exit quietly
    try:
        username = client.recv(1024).decode()
        # Check if it's an admin and already logged in
        while username in admins and username in usernames.values():
            client.send("Error! This admin is already logged in. Please enter another username".encode())
            username = client.recv(1024).decode()
        # If admin, authenticate
        if username in admins:
            while True:
                client.send("Please enter your password:".encode())
                password = client.recv(1024).decode()
                if admins[username] == password:
                    break
                else:
                    client.send("Incorrect password. Please try again.".encode())
        # If not an admin and username is taken
        while username not in admins and username in usernames.values():
            client.send("Error! This nickname is already taken. Please enter another username:".encode())
            username = client.recv(1024).decode()
    except (ConnectionResetError, ConnectionAbortedError, OSError):
        client.close()
        return

    # Register the client atomically: map the socket to its username and place it in the Main Room
    with lock:
        usernames[client] = username
        rooms["Main Room"].add(client)
        clients[client] = "Main Room"

    # Announce to all that this user is online (presence update)
    display(username + " is now online.", "Main Room", client)
    client.send("Welcome!\nYou are currently in the Main Room.\nPlease use any of the following commands to get started:\n• JOIN room_name: To join/create a room\n• MSG user:message: To privately message this user\n• MSG: To send a message to the current room\n• LEAVE: To leave the current room\n• LIST: To list all currently active users and rooms\n• HELP: To show a list of all available commands".encode())

    while True:
        try:
            # Receive and decode incoming message from client
            msg = client.recv(1024).decode()

            # An empty read means the client closed the connection
            if not msg:
                break

            # In case the client sends a JOIN command to change rooms
            if msg.startswith("JOIN"):
                # Check that room name was actually provided
                parts = msg.split(" ", 1)
                if len(parts) < 2 or not parts[1].strip():
                    client.send("Error! Please provide a room name.".encode())
                    continue
                roomName = parts[1].strip()
                # Move the client between rooms atomically:
                # leave the current room, then join (or create) the new one
                with lock:
                    currentRoom = clients[client]
                    rooms[currentRoom].remove(client)
                    if roomName not in rooms:
                        rooms[roomName] = set()
                    rooms[roomName].add(client)
                    clients[client] = roomName
                # Notify the old room, the new room, and confirm to the client
                display(username + " left the room.", currentRoom, client)
                display(username + " joined the room.", roomName, client)
                client.send(("Joined room " + roomName).encode())

            # In case the client uses the MSG command to send a message
            elif msg.startswith("MSG"):
                content = msg[4:]
                # Send as a private message if ":" is present
                if ":" in content:
                    user, message = content.split(":", 1)
                    privateChat(user.strip(), "[Private] " + username + ": " + message.strip(), client)
                # Else, broadcast to everyone in the current room
                else:
                    with lock:
                        room = clients[client]
                    display(username + ": " + content, room, client)

            # In case the client enters a LEAVE command to exit the room
            # If the user is in the Main Room, send an error message
            # Otherwise, remove them from the current room, notify others, and move them to the Main Room
            elif msg == "LEAVE":
                with lock:
                    currRoom = clients[client]
                    if currRoom != "Main Room":
                        rooms[currRoom].remove(client)
                        rooms["Main Room"].add(client)
                        clients[client] = "Main Room"
                if currRoom == "Main Room":
                    client.send("Error! You are already in the Main Room.".encode())
                else:
                    display(username + " left the room.", currRoom, client)
                    client.send("You have left the room and returned to the Main Room.".encode())

            # In case the client uses a LIST command to display all active users and rooms
            elif msg == "LIST":
                with lock:
                    users = ", ".join(usernames.values())
                    roomList = ", ".join(rooms.keys())
                client.send(("Users: " + users + "\nRooms: " + roomList).encode())

            # In case the client enters HELP command to see all valid commands
            elif msg == "HELP":
                client.send("Available commands:\n• JOIN room_name\n• MSG user:message\n• MSG message\n• LEAVE\n• LIST\n• HELP".encode())

            # In case the client enters an unknown command
            else:
                client.send("Error! Please enter a valid command.".encode())

        # In case the connection drops, exit the loop; cleanup happens below
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            break

    # Remove the client from their room, notify others, and close the connection
    disconnect(client, username)

# Accept and handle incoming client connections in individual threads
def receive(serverSocket):
    while True:
        client, addr = serverSocket.accept()
        thread = threading.Thread(target=handle, args=(client,), daemon=True)
        thread.start()

# Run the server only when executed directly (not when imported)
if __name__ == "__main__":
    # Creating the TCP welcoming socket
    serverSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # Binding socket to IP address and port number and start listening for incoming connections
    serverSocket.bind((HOST, PORT))
    serverSocket.listen()
    print("Server listening on " + HOST + ":" + str(PORT))
    receive(serverSocket)
