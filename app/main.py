import socket
import threading
import re
from typing import Dict, Tuple, Callable, Optional, Any
from dataclasses import dataclass

import os
base_dir = os.path.dirname(__file__)

import gzip

HOST = "127.0.0.1"
PORT = 4221

@dataclass
class Request:
  method: str
  path: str
  version: str
  headers: Dict[str, str]
  body: str

@dataclass
class Response:
  status_code: int
  status_text: str
  headers: Dict[str, str] = None
  body: str | bytes = ""

  def __post_init__(self):
    if self.headers is None:
      self.headers = {}

  def to_bytes(self) -> bytes:
    if self.body and "Content-Length" not in self.headers:
      self.headers["Content-Length"] = str(len(self.body))

    header_lines = [f"{key}: {value}" for key, value in self.headers.items()]

    response = (
      f"HTTP/1.1 {self.status_code} {self.status_text}\r\n"
      + "\r\n".join(header_lines)
      + ("\r\n" if header_lines else "")
      + "\r\n"
    ).encode()

    return response + self.body if isinstance(self.body, bytes) else response + self.body.encode()

class Router:
  def __init__(self):
    self.routes = []
  
  def add_route(self, method: str, pattern: str, handler: Callable):
    regex_pattern = re.sub(r'\{(\w+)\}', r'(?P<\1>[^/]+)', pattern)
    regex_pattern = f"^{regex_pattern}$"
    self.routes.append((method, re.compile(regex_pattern), handler))

  def route(self, method: str, pattern: str):
    def wrapper(handler: Callable):
      self.add_route(method, pattern, handler)
      return handler
    return wrapper
  
  def match(self, request: Request) -> Tuple[Optional[Callable], Dict]:
    for method, pattern, handler in self.routes:
      if method != request.method:
        continue
      match = pattern.match(request.path)
      if match:
        return handler, match.groupdict()

    return None, {}


def parse_request(data: bytes) -> Request:
  request_text = data.decode()
  header_section, _, body = request_text.partition("\r\n\r\n")

  lines = header_section.split("\r\n")
  request_line = lines[0]
  method, path, version = request_line.split(' ')

  headers = {}
  for line in lines[1:]:
    if ": " in line:
      key, value = line.split(": ", 1)
      headers[key.strip()] = value.strip()

  return Request(
    method=method,
    path=path,
    version=version,
    headers=headers,
    body=body
  )


router = Router()


@router.route("GET", "/")
def handle_root(request: Request, **kwargs) -> Response:
  return Response(
    status_code=200,
    status_text="OK"
  )


@router.route("GET", "/echo/{text}")
def handle_echo(request: Request, text: str, **kwargs) -> Response:
  return Response(
    status_code=200,
    status_text="OK",
    headers={"Content-Type": "text/plain"},
    body=text
  )


@router.route("GET", "/user-agent")
def handle_user_agent(request: Request, **kwargs) -> Response:
  user_agent = request.headers.get("User-Agent", "")
  return Response(
    status_code=200,
    status_text="OK",
    headers={"Content-Type": "text/plain"},
    body=user_agent
  )


@router.route("GET", "/files/{file_name}")
def handle_get_file(request: Request, file_name: str, **kwargs) -> Response:
  try:
    file_path = os.path.join(base_dir, "../tmp", file_name)

    with open(file_path, "r") as file:
      content = file.read()
      return Response(
        status_code=200,
        status_text="OK",
        headers={"Content-Type": "application/octet-stream"},
        body=content
      )
  except FileNotFoundError as e:
    return Response(
      status_code=404,
      status_text="Not Found"
    )


@router.route("POST", "/files/{file_name}")
def handle_create_file(request: Request, file_name: str, **kwargs) -> Response:
  file_path = os.path.join(base_dir, "../tmp", file_name)

  with open(file_path, "w") as file:
    content = request.body
    file.write(content)
    return Response(
      status_code=201,
      status_text="Created"
    )


# non-persistent
def handle_client(connection: socket.socket, address: Any) -> None:
  try:
    print(f"Connection from {address}")
    data = connection.recv(1024)

    if not data:
      return
    
    request = parse_request(data)
    print(f"{request.method} {request.path}")

    handler, path_params = router.match(request)

    if handler:
      response = handler(request, **path_params)
    else:
      response = Response(status_code=404, status_text="Not Found")
    
    # gzip compression
    accept_encoding = request.headers.get("Accept-Encoding", "")
    encodings = [enc.strip() for enc in accept_encoding.split(",")]
    if "gzip" in encodings and response.body:
      compressed_body = gzip.compress(response.body.encode())
      response.body = compressed_body
      response.headers["Content-Encoding"] = "gzip"

    connection.sendall(response.to_bytes())

  except Exception as e:
    print(f"Error: {e}")
    error_response = Response(status_code=500, status_text="Internal Server Error")
    connection.sendall(error_response.to_bytes())
  finally:
    connection.close()
    print("Connection closed")


# persistent
def handle_persistent_client(connection: socket.socket, address: Any) -> None:
  print(f"Connection from {address}")
  try:
    while True:
      data = connection.recv(1024)

      if not data:
        break
      
      request = parse_request(data)
      print(f"{request.method} {request.path}")

      handler, path_params = router.match(request)

      if handler:
        response = handler(request, **path_params)
      else:
        response = Response(status_code=404, status_text="Not Found")
      
      # gzip compression
      accept_encoding = request.headers.get("Accept-Encoding", "")
      encodings = [enc.strip() for enc in accept_encoding.split(",")]
      if "gzip" in encodings and response.body:
        compressed_body = gzip.compress(response.body.encode())
        response.body = compressed_body
        response.headers["Content-Encoding"] = "gzip"

      connection.sendall(response.to_bytes())

      # handle "Connection: close" header
      connection_header = request.headers.get("Connection", "").lower()
      if connection_header == "close":
        print(f"Client {address} requested close")
        break
  except Exception as e:
    print(f"Error: {e}")
    error_response = Response(status_code=500, status_text="Internal Server Error")
    connection.sendall(error_response.to_bytes())
  finally:
    connection.close()
    print(f"Connection closed for {address}")


def run() -> None:
  server_socket = socket.create_server((HOST, PORT))
  print(f"Server listening on {HOST}:{PORT}")

  try:
    while True:
      connection, address = server_socket.accept()
      # threading.Thread(target=handle_client, args=(connection, address)).start()
      threading.Thread(target=handle_persistent_client, args=(connection, address)).start()
  except KeyboardInterrupt:
    print("\nShutting down server...")
  finally:
    server_socket.close()


if __name__ == "__main__":
  run()
