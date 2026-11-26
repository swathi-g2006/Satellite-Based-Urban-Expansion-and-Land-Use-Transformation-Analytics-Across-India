"""Serve only the packaged dashboard on localhost."""
import argparse
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler

class DashboardHandler(SimpleHTTPRequestHandler):
 def end_headers(self):
  self.send_header('Cache-Control','no-store')
  super().end_headers()

def main():
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8767);args=p.parse_args()
 folder=Path(__file__).resolve().parent/'dist'
 if not (folder/'data.js').exists():raise SystemExit('Build the dashboard data snapshot first.')
 server=ThreadingHTTPServer(('127.0.0.1',args.port),partial(DashboardHandler,directory=str(folder)))
 print(f'Dashboard: http://127.0.0.1:{args.port} — press Ctrl+C to stop.',flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()
if __name__=='__main__':main()
