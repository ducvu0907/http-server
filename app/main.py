import socket

HOST = "127.0.0.1"
PORT = 4221

server_socket = socket.create_server((HOST, PORT))
print(f"Server listening on port {PORT}")

while True:
  connection, client_address = server_socket.accept()
  print(f"Connection {connection} with address {client_address}")

  request = connection.recv(1024)
  print(f"Request: {request}")

  response = f"HTTP/1.1 200 OK\r\n\r\n".encode() # response in bytes
  connection.sendall(response)

  connection.close()
  print("Connection is closed")
