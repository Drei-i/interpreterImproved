import http.server
import socketserver
import subprocess
import json
import os
import sys
import platform

PORT = 8000
# Determine executable name based on OS
if platform.system() == "Windows":
    EXEC_NAME = "ExpressionInterpreter_Mac.exe"
else:
    EXEC_NAME = "ExpressionInterpreter_Mac"

EXEC_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), EXEC_NAME)

class Handler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/execute':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length).decode('utf-8')
            
            try:
                # Parse JSON input
                data = json.loads(post_data)
                code = data.get('code', '')
                
                # Prepare input for C process: Code + Dump Vars + Exit
                full_input = code + "\ndump_vars\nexit\n"
                
                # Run C executable
                process = subprocess.Popen(
                    [EXEC_PATH],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                try:
                    stdout, stderr = process.communicate(input=full_input, timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    stdout, stderr = process.communicate()
                    stderr += "\nError: Execution timed out (limit: 5 seconds)"
                
                # Process Output (Separate vars from print output)
                output_lines = []
                vars_arr = []
                
                for line in stdout.splitlines():
                    clean_line = line.replace("> ", "")
                    if clean_line.startswith("__VAR|"):
                        parts = clean_line.split('|')
                        if len(parts) >= 3:
                            vars_arr.append({"name": parts[1], "value": parts[2]})
                    elif "MiniLang Interpreter" in line or "Type 'exit'" in line:
                         # Keep header or skip? Let's skip basic header to keep output clean
                         pass
                    elif clean_line.strip() == "":
                        continue
                    else:
                        output_lines.append(clean_line)
                
                response = {
                    "output": "\n".join(output_lines),
                    "variables": vars_arr,
                    "error": stderr
                }
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(response).encode('utf-8'))
                
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(e).encode('utf-8'))
        else:
            self.send_error(404)

    def do_GET(self):
        if self.path == '/':
            self.path = '/gui_index.html'
        return http.server.SimpleHTTPRequestHandler.do_GET(self)

class ThreadedReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

print(f"Starting server at http://localhost:{PORT}")
print("Press Ctrl+C to stop.")
with ThreadedReusableTCPServer(("", PORT), Handler) as httpd:
    httpd.serve_forever()
