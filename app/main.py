import socket
from typing import Dict, LiteralString, ByteString, Any, List

HOST = "127.0.0.1"
PORT = 4221
CRLF = "\r\n"

server_socket = socket.create_server((HOST, PORT))
print(f"Server listening on port {PORT}")


def extract_request_line(request_line: LiteralString) -> Dict:
  """
  This should take in request_line and return a dictionary of
  http_method, request_target, http_version.

  Example:
  Args:
    GET 
    /index.html 
    HTTP/1.1
    \r\n

  Returns:
    {
      "http_method": "GET",
      "request_target": "/index.html",
      "http_version": "HTTP/1.1",
    }
  """
  request_line = request_line.removesuffix(CRLF)
  http_method, request_target, http_version = request_line.split(' ')
  
  return {
    "http_method": http_method,
    "request_target": request_target,
    "http_version": http_version
  }


def extract_headers(headers: LiteralString) -> Dict:
  """
  Returns the key-value pairs of the request headers.
  Each header is separate by a crlf.
  The headers section also ends with another crlf.

  Example:
  Args:
    Host: localhost:4221\r\n
    User-Agent: curl/7.64.1\r\n
    Accept: */*\r\n
    \r\n
  Returns:
  {
    "Host": "localhost:4221",
    "User-Agent": "curl/7.64.1",
    "Accept": "*/*"
  }
  """
  pass


# TODO
def extract_body(body: LiteralString) -> Dict:
  pass



def parse_request(request: ByteString) -> List:
  """
  Parse the raw request and return a list of processed parts
  -> [line, headers, body]
  """
  request = request.decode()
  parts = request.split(CRLF)

  result = []
  i = 0

  # TODO: get headers and body
  while i < len(parts):
    if i == 0:
      line = parts[i]
      result.append(extract_request_line(line))
    i += 1

  return result



def run() -> Any:
  """Looping the server"""
  while True:
    connection, address = server_socket.accept()
    print(f"Connection {connection} with address {address}")

    request = connection.recv(1024)
    print(f"Request: {request}")

    parsed_result = parse_request(request)
    line = parsed_result[0]
    target = line["request_target"]

    not_found_res = "HTTP/1.1 404 Not Found\r\n\r\n".encode()
    ok_res = "HTTP/1.1 200 OK\r\n\r\n".encode()

    if target == "/":
      connection.sendall(ok_res)
    else:
      connection.sendall(not_found_res)

    connection.close()
    print("Connection is closed")



if __name__ == "__main__":
  run()
