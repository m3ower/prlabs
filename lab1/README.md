# Gurev Andreea - Lab 1 Report

## Project Structure

```
project/
├── server.py              # Main HTTP server
├── client.py              # HTTP client
├── Dockerfile             # Docker image definition
├── docker-compose.yml     # Docker Compose configuration
└── content/               # Directory to be served
    ├── index.html         # Main page
    ├── doggo.png           # Image file
    ├── 1.0.5-packet-tracer---logical-and-physical-mode-exploration.pdf
    ├── DAS_report_team_13 (2).pdf
    ├── lab 4.pdf
    ├── Lucrare de laborator nr. 2 Criptanaliza cifrurilor monoalfabetice (2).pdf
    └── subdirectory/      # Nested directory
        ├── Assembly Language for x86 Processors 7th Edition.pdf
        └── AA Tournament requirements part 2.pdf
```

## Setup Instructions

### 1. Create Project Directory

```bash
mkdir http-fileserver
cd http-fileserver
```

### 2. Create Files

Create the following files in your project directory:
- `server.py` - The HTTP server code
- `client.py` - The HTTP client code
- `Dockerfile` - Docker image configuration
- `docker-compose.yml` - Docker Compose configuration

### 3. Create Content Directory

```bash
mkdir -p content/subdirectory
```

### 4. Add Content Files

Place your files in the `content/` directory:
- `index.html` - Main HTML page
- `logo.png` - A PNG image (you can create or download one)
- Multiple PDF files
- Create a `subdirectory/` folder with additional PDFs

## Docker Compose File

```yaml
version: '3.8'

services:
  fileserver:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./content:/app/content:ro
      - ./server.py:/app/server.py:ro
      - ./client.py:/app/client.py:ro
    command: python server.py /app/content
    container_name: http_fileserver
    restart: unless-stopped
```

## Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY server.py /app/
COPY client.py /app/

RUN chmod +x /app/server.py /app/client.py

RUN mkdir -p /app/content

EXPOSE 8000

CMD ["python", "server.py", "/app/content"]
```

## Starting the Server

### Build and Start with Docker Compose

```bash
docker-compose up --build
```

This will:
- Build the Docker image
- Start the container
- Map port 8000 from container to host
- Mount the content directory

### View Logs

```bash
docker-compose logs -f
```

### Stop the Server

```bash
docker-compose down
```

## Server Command Inside Container

The server runs with this command:

```bash
python server.py /app/content
```

Command format:
```bash
python server.py <directory_to_serve>
```

## Contents of Served Directory

```
└── content/
    ├── index.html
    ├── doggo.png
    ├── 1.0.5-packet-tracer---logical-and-physical-mode-exploration.pdf
    ├── DAS_report_team_13 (2).pdf
    ├── lab 4.pdf
    ├── Lucrare de laborator nr. 2 Criptanaliza cifrurilor monoalfabetice (2).pdf
    └── subdirectory/      # Nested directory
        ├── Assembly Language for x86 Processors 7th Edition.pdf
        └── AA Tournament requirements part 2.pdf
```

## Testing the Server

### 1. Test 404 (File Not Found)

**URL:** `http://localhost:8000/nonexistent.pdf`

**Expected Response:**
```
404 Not Found
The requested file was not found.
```

![404 Not Found Error](screenshots/404error.png)

---

### 2. Test HTML File with Embedded Image

**URL:** `http://localhost:8000/index.html` or `http://localhost:8000/`

**Expected Response:**
- HTML page displays with clean white card design
- Logo image (doggo.png) loads and displays at the top
- List of PDF files with icons
- Link to subdirectory
- Hover effects work on file items

![index.html ](screenshots/index.png)

---

### 3. Test PDF File

**URL:** `http://localhost:8000/python_guide.pdf`

**Expected Response:**
- PDF opens in browser's PDF viewer, or
- PDF downloads automatically

![browserpdf.html ](screenshots/pdfss.png)

---

### 4. Test PNG Image

**URL:** `http://localhost:8000/cat.png`

**Expected Response:**
- Image displays directly in browser

![browserimage.html ](screenshots/catss.png)

---

### 5. Test Directory Listing

**URL:** `http://localhost:8000/subdirectory/`

**Expected Response:**
- Auto-generated HTML page with directory contents
- Shows "Parent Directory" link
- Lists all files in subdirectory with icons
- Each file is clickable

![directory.html ](screenshots/directory.png)

---

## Using the HTTP Client

### Client Command Format

```bash
python client.py <server_host> <server_port> <url_path> <save_directory>
```

### Running Client in Docker Container

```bash
docker exec -it http_fileserver python client.py localhost 8000 <url_path> downloads
```

### Example 1: Request HTML (displays in terminal)

**Command:**
```bash
docker exec -it http_fileserver python client.py localhost 8000 /index.html downloads
```

**Output:**
```
Status: HTTP/1.1 200 OK
Content-Type: text/html

--- HTML Content ---
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>my files</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        ...
    </style>
</head>
<body>
    <header>
        <img src="logo.png" alt="logo">
        <h1>my files</h1>
        <p class="subtitle">some pdfs i thought were useful</p>
    </header>
    ...
</body>
</html>
```

---

### Example 2: Download PDF

**Command:**
```bash
docker exec -it http_fileserver python client.py localhost 8000 /python_guide.pdf downloads
```

**Output:**
```
Status: HTTP/1.1 200 OK
Content-Type: application/pdf

PDF saved to: downloads/python_guide.pdf
File size: 128934 bytes
```

**Verify File Saved:**
```bash
docker exec -it http_fileserver ls -lh downloads/
```

**Output:**
```
-rw-r--r-- 1 root root 126K Oct 13 14:23 python_guide.pdf
```

---

### Example 3: Download PNG

**Command:**
```bash
docker exec -it http_fileserver python client.py localhost 8000 /logo.png downloads
```

**Output:**
```
Status: HTTP/1.1 200 OK
Content-Type: image/png

Image saved to: downloads/logo.png
File size: 8452 bytes
```

---

### Example 4: Request Directory Listing (displays in terminal)

**Command:**
```bash
docker exec -it http_fileserver python client.py localhost 8000 /subdirectory/ downloads
```

**Output:**
```
Status: HTTP/1.1 200 OK
Content-Type: text/html

--- HTML Content ---
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Directory listing for /subdirectory/</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        h1 { color: #333; }
        ul { list-style: none; padding: 0; }
        li { padding: 8px; border-bottom: 1px solid #eee; }
        a { text-decoration: none; color: #0066cc; }
        .dir { font-weight: bold; }
    </style>
</head>
<body>
    <h1>Directory listing for /subdirectory/</h1>
    <hr>
    <ul>
        <li class="dir"><a href="/">📁 Parent Directory</a></li>
        <li class="file"><a href="/subdirectory/advanced_python.pdf">📄 advanced_python.pdf</a></li>
        <li class="file"><a href="/subdirectory/linux_commands.pdf">📄 linux_commands.pdf</a></li>
    </ul>
    <hr>
</body>
</html>
```

---

### Example 5: Test 404 Error

**Command:**
```bash
docker exec -it http_fileserver python client.py localhost 8000 /nonexistent.pdf downloads
```

**Output:**
```
Status: HTTP/1.1 404 Not Found
Error: Server returned status code 404
<h1>404 Not Found</h1><p>The requested file was not found.</p>
```

---

## Directory Listing Implementation

The server automatically generates HTML pages when a directory is requested. Features include:

- **Parent Directory Navigation** - Link to go up one level
- **File/Folder Icons** - Visual distinction (📁 for folders, 📄 for files)
- **Clickable Links** - Each item links to the resource
- **Clean Styling** - Simple, readable HTML design
- **Works Recursively** - Supports unlimited nesting depth

### Example: Accessing Nested Directory

**Browser:** `http://localhost:8000/subdirectory/`

Shows:
```
Directory listing for /subdirectory/

📁 Parent Directory
📄 AA Tournament requirements part 2.pdf
📄 Assembly Language for x86 Processors 7th Edition.pdf
```

Clicking "AA Tournament requirements part 2.pdf" opens/downloads the PDF.

---

## Testing with Friends on Local Network

### Network Setup

**Topology:**
```
Your Computer (192.168.1.100)          Friend's Computer (192.168.1.101)
┌─────────────────────────┐           ┌─────────────────────────┐
│  HTTP Server            │           │  Browser/Client         │
│  Port: 8000             │◄──────────│  Requests files         │
│  Docker Container       │           │                         │
└─────────────────────────┘           └─────────────────────────┘
            │                                     │
            └─────────────────┬───────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │   Router/Switch   │
                    │   192.168.1.1     │
                    └───────────────────┘
```

### Step 1: Find Your IP Address

**On Windows:**
```powershell
ipconfig
```

Look for "IPv4 Address" under your active network adapter (usually starts with 192.168.x.x)

---

### Step 2: Allow Firewall Access

**Windows:**
```powershell
# Allow port 8000
netsh advfirewall firewall add rule name="HTTP Server" dir=in action=allow protocol=TCP localport=8000
```

Or manually:
1. Open Windows Defender Firewall
2. Advanced Settings
3. Inbound Rules → New Rule
4. Port → TCP → 8000 → Allow


### Step 3: Verify Server is Accessible

The Docker Compose configuration already binds to `0.0.0.0:8000`, which means it's accessible from the network.

Verify:
```bash
docker ps
```

Should show:
```
CONTAINER ID   IMAGE     PORTS                    NAMES
abc123def456   ...       0.0.0.0:8000->8000/tcp   http_fileserver
```

---

### Step 4: Share IP with Friends

Tell your friend to visit in their browser:

http://192.168.0.103:8000


### Step 5: Friend Accesses Your Server

**Using Browser:**
- Navigate to `http://YOUR_IP:8000`
- Browse files and download PDFs
- Navigate directories

**Using Python Client:**
```bash
python client.py 192.168.0.103 8000 / downloads
python client.py 192.168.0.103 8000 /python_guide.pdf downloads
```

---

### Step 6: You Access Friend's Server

Once your friend sets up their server (assuming their IP is 192.168.1.101):

**Find their IP:**
Ask them to run `ipconfig` (Windows) or `ip addr` (Linux/Mac)

**Browse their server:**
```bash
# View their directory listing
python client.py 192.168.1.101 8000 / downloads

# Download a file from their server
python client.py 192.168.1.101 8000 /their_cool_book.pdf downloads
```

**In browser:**
```
http://192.168.1.101:8000
```

---

### Screenshots for Report

I used my phone connected to the same wifi to test this

1. **Your IP Address** 
![ip](screenshots/ip.png)
2. **Phone browser with your server** 
![server](screenshots/homepage.png)
4. **PNG opened on phone**
![pngo](screenshots/pngopen.png)
5. **Subdirectory listing on phone**
![sub](screenshots/subdirectory.png)
6. **Index.html on phone**
![indexph](screenshots/indexphone.png)
7. **PDF opened on phone**
![pdfo](screenshots/pdfopen.png)
8. **Downloaded file on phone**
![pngd](screenshots/pngsaved.png)

---

## Conclusion

This project successfully implements a complete HTTP file server with the following capabilities:

1. **Full HTTP Server** - Handles GET requests, serves multiple file types, generates directory listings
2. **Docker Deployment** - Containerized with Docker Compose for easy deployment
3. **Custom HTTP Client** - Command-line tool for testing and downloading files
4. **Directory Browsing** - Automatic HTML generation for directory navigation
5. **Network Sharing** - Works across local network for file sharing with friends
6. **Security** - Path validation and MIME type restrictions

All requirements met