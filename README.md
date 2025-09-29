# HTTP Server in Python

This is a simple HTTP server built in Python. It is capable of handling GET and POST requests, and has the following routes:

* `/`: Returns a 200 OK response.
* `/echo/{text}`: Returns the text in the URL.
* `/user-agent`: Returns the User-Agent header.
* `/files/{file_name}`: Can be used to GET or POST files.

## Getting Started

To get the server up and running, you will need to have Python 3 installed. You can then run the server using the following command:

```
python3 app/main.py
```

The server will then be running on port 4221.

## Usage

You can use a tool like `curl` to test the server. Here are a few examples:

```
# Get the root path
curl http://localhost:4221/

# Echo some text
curl http://localhost:4221/echo/hello

# Get the User-Agent
curl http://localhost:4221/user-agent -A "my-user-agent"

# Create a file
curl http://localhost:4221/files/my-file -X POST -d "hello world"

# Get a file
curl http://localhost:4221/files/my-file
```
