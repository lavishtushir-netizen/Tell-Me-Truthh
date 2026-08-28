#!/usr/bin/env python3
"""
Cute Crush Questionnaire Backend
Zero-dependency Python 3 HTTP Server with SQLite persistence.
No subfolders required.
"""

import sys
sys.dont_write_bytecode = True

import http.server
import json
import sqlite3
import os
import mimetypes
import urllib.parse
from datetime import datetime

PORT = int(os.environ.get("PORT", 3000))
ADMIN_PIN = os.environ.get("ADMIN_PIN", "1234")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "responses.db")

def init_db():
    """Initializes SQLite database in the current folder."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    q1_boyfriend TEXT NOT NULL,
                    q2_talk TEXT NOT NULL,
                    q3_cute_date TEXT NOT NULL,
                    q4_more_between_us TEXT NOT NULL,
                    q5_insta_permission TEXT NOT NULL,
                    instagram_handle TEXT DEFAULT '',
                    extra_note TEXT DEFAULT '',
                    ip_address TEXT DEFAULT '',
                    user_agent TEXT DEFAULT '',
                    submitted_at TEXT NOT NULL
                )
            """)
            conn.commit()
    except Exception as e:
        print(f"Database init notice: {e}")

init_db()

def get_page_content(filename):
    """Loads file from the current directory."""
    target = os.path.join(BASE_DIR, filename)
    if os.path.exists(target) and os.path.isfile(target):
        try:
            with open(target, "rb") as f:
                return f.read(), "text/html; charset=utf-8"
        except Exception:
            pass
    return None, None

class CrushRequestHandler(http.server.BaseHTTPRequestHandler):
    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Admin-PIN")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_cors_headers()
        self.end_headers()

    def send_json(self, status_code, data):
        body = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def check_auth(self, query_params=None):
        pin_header = self.headers.get("X-Admin-PIN")
        auth_header = self.headers.get("Authorization")
        
        provided_pin = pin_header
        if not provided_pin and auth_header:
            if auth_header.startswith("Bearer "):
                provided_pin = auth_header[7:].strip()
            else:
                provided_pin = auth_header.strip()

        if not provided_pin and query_params:
            token_val = query_params.get("token", [None])[0] or query_params.get("pin", [None])[0]
            if token_val:
                provided_pin = token_val

        return str(provided_pin) == str(ADMIN_PIN)

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query_params = urllib.parse.parse_qs(parsed_url.query)

        # 1. API Endpoints
        if path == "/api/health":
            self.send_json(200, {"status": "ok", "time": datetime.now().isoformat()})
            return

        if path == "/api/admin/responses":
            if not self.check_auth(query_params):
                self.send_json(401, {"error": "Unauthorized. Invalid Admin PIN."})
                return

            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM responses ORDER BY id DESC")
                rows = cursor.fetchall()
                responses = [dict(row) for row in rows]
                self.send_json(200, {"success": True, "count": len(responses), "responses": responses})
            return

        if path == "/api/admin/export":
            if not self.check_auth(query_params):
                self.send_json(401, {"error": "Unauthorized."})
                return
            
            export_format = query_params.get("format", ["json"])[0]

            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM responses ORDER BY id DESC")
                rows = [dict(r) for r in cursor.fetchall()]

            if export_format == "csv":
                import csv
                import io
                output = io.StringIO()
                fieldnames = ["id", "name", "q1_boyfriend", "q2_talk", "q3_cute_date", "q4_more_between_us", "q5_insta_permission", "instagram_handle", "extra_note", "submitted_at"]
                writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(rows)
                csv_data = output.getvalue().encode("utf-8")

                self.send_response(200)
                self.send_header("Content-Type", "text/csv; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="crush_responses.csv"')
                self.send_header("Content-Length", str(len(csv_data)))
                self.send_cors_headers()
                self.end_headers()
                self.wfile.write(csv_data)
                return
            else:
                self.send_json(200, rows)
                return

        # 2. Static Web Pages
        clean_path = path.strip("/")
        
        # Route to admin page
        if clean_path in ("admin", "admin.html"):
            content, mime = get_page_content("admin.html")
            if content:
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(content)))
                self.send_cors_headers()
                self.end_headers()
                self.wfile.write(content)
                return

        # Route to questionnaire (root)
        if clean_path in ("", "index.html") or not clean_path.startswith("api/"):
            content, mime = get_page_content("index.html")
            if content:
                self.send_response(200)
                self.send_header("Content-Type", mime or "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.send_cors_headers()
                self.end_headers()
                self.wfile.write(content)
                return

        self.send_response(404)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Not Found")

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        content_length = int(self.headers.get("Content-Length", 0))
        post_body = self.rfile.read(content_length) if content_length > 0 else b"{}"

        try:
            data = json.loads(post_body.decode("utf-8"))
        except Exception:
            self.send_json(400, {"error": "Invalid JSON payload"})
            return

        if path.endswith("/api/submit") or path == "/api/submit":
            name = (data.get("name") or "").strip()
            if not name:
                self.send_json(400, {"error": "Please provide a name."})
                return

            answers = data.get("answers", {})
            q1 = answers.get("q1_boyfriend", data.get("q1_boyfriend", "Not answered"))
            q2 = answers.get("q2_talk", data.get("q2_talk", "Not answered"))
            q3 = answers.get("q3_cute_date", data.get("q3_cute_date", "Not answered"))
            q4 = answers.get("q4_more_between_us", data.get("q4_more_between_us", "Not answered"))
            q5 = answers.get("q5_insta_permission", data.get("q5_insta_permission", "Not answered"))
            instagram_handle = (data.get("instagram_handle") or "").strip()
            extra_note = (data.get("extra_note") or "").strip()
            submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ip_address = self.headers.get("X-Forwarded-For", self.client_address[0])
            user_agent = self.headers.get("User-Agent", "")

            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO responses (
                        name, q1_boyfriend, q2_talk, q3_cute_date,
                        q4_more_between_us, q5_insta_permission,
                        instagram_handle, extra_note, ip_address, user_agent, submitted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    name, q1, q2, q3, q4, q5,
                    instagram_handle, extra_note, ip_address, user_agent, submitted_at
                ))
                conn.commit()
                new_id = cursor.lastrowid

            self.send_json(201, {
                "success": True,
                "message": "Response successfully recorded! 💖",
                "id": new_id
            })
            return

        if path.endswith("/api/admin/login") or path == "/api/admin/login":
            pin = str(data.get("pin", "")).strip()
            if pin == str(ADMIN_PIN):
                self.send_json(200, {"success": True, "token": pin, "message": "Authentication successful"})
            else:
                self.send_json(401, {"success": False, "error": "Incorrect PIN. Please try again."})
            return

        self.send_json(404, {"error": "Endpoint not found"})

    def do_DELETE(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        if not self.check_auth():
            self.send_json(401, {"error": "Unauthorized."})
            return

        if path.endswith("/api/admin/responses/all"):
            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM responses")
                conn.commit()
            self.send_json(200, {"success": True, "message": "All responses cleared."})
            return

        if "/api/admin/responses/" in path:
            response_id = path.split("/")[-1]
            try:
                response_id = int(response_id)
            except ValueError:
                self.send_json(400, {"error": "Invalid response ID."})
                return

            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM responses WHERE id = ?", (response_id,))
                conn.commit()
                if cursor.rowcount > 0:
                    self.send_json(200, {"success": True, "message": f"Response #{response_id} deleted."})
                else:
                    self.send_json(404, {"error": "Response not found."})
            return

        self.send_json(404, {"error": "Endpoint not found"})


def run_server():
    server_address = ("0.0.0.0", PORT)
    httpd = http.server.ThreadingHTTPServer(server_address, CrushRequestHandler)
    print(f"✨ Crush Questionnaire Server is running at http://0.0.0.0:{PORT}")
    print(f"💌 Questionnaire: http://localhost:{PORT}/")
    print(f"🔐 Admin Dashboard: http://localhost:{PORT}/admin (PIN: {ADMIN_PIN})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
