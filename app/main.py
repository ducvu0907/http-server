import socket
import threading
from typing import Dict, LiteralString, ByteString, Any, List

HOST = "127.0.0.1"
PORT = 4221
CRLF = "\r\n"
USER_AGENT = "User-Agent"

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
  http_method, request_target, http_version = request_line.split(' ')
  
  return {
    "http_method": http_method,
    "request_target": request_target,
    "http_version": http_version
  }


# TODO: implement extracting request headers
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
  header_lines = headers.strip().split(CRLF)
  header_dict = {}

  for line in header_lines:
    if ": " in line:
      key, value = line.split(": ", 1)
      header_dict[key.strip()] = value.strip()

  return header_dict



# TODO: implement extracting request body
def extract_body(body: LiteralString) -> Dict:
  return { "request_body": body }


def parse_request(request: ByteString) -> List:
  """
  Parse the raw request and return a list of processed parts
  -> [line, headers, body]
  """
  request_text = request.decode()
  header_section, _, body = request_text.partition(CRLF + CRLF)

  lines = header_section.split(CRLF, 1)
  request_line = lines[0]
  headers = lines[1]

  print(f"Request line: {request_line}, {headers}")

  return [
    extract_request_line(request_line),
    extract_headers(headers),
    extract_body(body)
  ]

# GET /echo/{str}
def get_echo_string(string: LiteralString) -> ByteString:
  body = string
  res = (
    f"HTTP/1.1 200 OK\r\n"
    f"Content-Type: text/plain\r\n"
    f"Content-Length: {len(body)}\r\n"
    f"\r\n"
    f"{body}"
  )
  return res.encode()


# GET /* 
def get_not_found() -> ByteString:
  res = "HTTP/1.1 404 Not Found\r\n\r\n"
  return res.encode()


# GET /
def get_ok() -> ByteString:
  res = "HTTP/1.1 200 OK\r\n\r\n"
  return res.encode()


# GET /user-agent
def get_user_agent(user_agent: LiteralString) -> ByteString:
  body = user_agent
  res = (
    f"HTTP/1.1 200 OK\r\n"
    f"Content-Type: text/plain\r\n"
    f"Content-Length: {len(body)}\r\n"
    f"\r\n"
    f"{body}"
  )
  return res.encode()


def handle_client(connection, address):
  try:
    print(f"Connection {connection} with address {address}")
    request = connection.recv(1024)
    if not request:
      return
    print(f"Request: {request}")

    parsed_result = parse_request(request)
    line = parsed_result[0]
    target: str = line["request_target"]
    headers = parsed_result[1]

    if target == "/":
      connection.sendall(get_ok())
    elif target == "/user-agent":
      user_agent = headers[USER_AGENT]
      connection.sendall(get_user_agent(user_agent))
    elif target.startswith("/echo/"):
      echo_str = target[len("/echo/"):]
      connection.sendall(get_echo_string(echo_str))
    else:
      connection.sendall(get_not_found())
  except Exception as e:
    print(f"Error: {e}")
    connection.sendall(get_not_found())
  finally:
    connection.close()
    print("Connection is closed")


def run() -> Any:
  """Main server loop"""
  while True:
    connection, address = server_socket.accept()
    threading.Thread(target=handle_client, args=((connection, address))).start()



if __name__ == "__main__":
  run()
