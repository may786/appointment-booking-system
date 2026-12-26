from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
import json, os
from booking import BookingStore, BookingError, SERVICES, RESOURCES

def application(store):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self,status,data):
            body=json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            u=urlsplit(self.path)
            try:
                if u.path=="/":
                    data=Path(__file__).with_name("index.html").read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type","text/html; charset=utf-8")
                    self.send_header("Content-Length",str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                elif u.path=="/api/options":
                    self.send_json(200,{"services":SERVICES,"resources":RESOURCES})
                elif u.path=="/api/availability":
                    q=parse_qs(u.query)
                    self.send_json(200,store.availability(q.get("resource",[""])[0],q.get("service",[""])[0],q.get("day",[""])[0]))
                else: self.send_json(404,{"error":"Not found"})
            except BookingError as e: self.send_json(422,{"error":str(e)})
        def do_POST(self):
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=8192: raise BookingError("Invalid request size")
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict): raise BookingError("Object required")
                if self.path=="/api/bookings":
                    self.send_json(201,store.book(body.get("resource"),body.get("service"),body.get("start"),body.get("customer")))
                elif self.path=="/api/cancel":
                    self.send_json(200,store.cancel(body.get("id"),body.get("token")))
                else: self.send_json(404,{"error":"Not found"})
            except (BookingError,TypeError,ValueError) as e: self.send_json(422,{"error":str(e)})
    return Handler

if __name__=="__main__":
    store=BookingStore()
    try:
        with HTTPServer(("127.0.0.1",int(os.environ.get("PORT","8081"))),application(store)) as server:
            print("Slotwise: http://127.0.0.1:8081")
            server.serve_forever()
    finally: store.close()
