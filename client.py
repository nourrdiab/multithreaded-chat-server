# Nour Diab
# Importing socket and threading libraries
import socket
import threading

# Specifying the port number and host IP address
HOST = '127.0.0.1'
PORT = 1199

# Waits for client inputs and sends them to the server for handling
def msg(clientSocket):
    while True:
        try:
            text = input()
            clientSocket.send(text.encode())
        except (EOFError, KeyboardInterrupt):
            # User closed the input (Ctrl+C or Ctrl+D): shut down cleanly
            clientSocket.close()
            break
        except OSError:
            # Socket was already closed by the receive thread
            break

# Listens to any incoming messages from the server and prints them
def receive(clientSocket):
    while True:
        try:
            message = clientSocket.recv(1024).decode()
            # An empty read means the server closed the connection
            if not message:
                print("Disconnected from server. Press Enter to exit.")
                break
            print(message)
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            print("Connection closed. Press Enter to exit.")
            break

# Run the client only when executed directly (not when imported)
if __name__ == "__main__":
    # Creating the TCP client socket and connecting to the server
    clientSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    clientSocket.connect((HOST, PORT))

    # When the client starts, it asks for a username and sends it to server
    username = input("Please enter your username: ")
    clientSocket.send(username.encode())

    # Receiving runs in a background daemon thread so the program can exit
    # when the input loop in the main thread ends
    recvThread = threading.Thread(target=receive, args=(clientSocket,), daemon=True)
    recvThread.start()

    # Sending runs in the main thread
    msg(clientSocket)
