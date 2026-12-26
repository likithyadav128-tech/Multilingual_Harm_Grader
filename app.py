"""Local HTTP application. Open http://127.0.0.1:8000."""
import argparse,json,mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from src.common import ROOT
from src.inference import analyze
from src import reviews
class Handler(BaseHTTPRequestHandler):
    def respond(self,status,body,content_type='application/json; charset=utf-8',extra=None):
        if isinstance(body,dict) or isinstance(body,list): body=json.dumps(body,ensure_ascii=False).encode()
        elif isinstance(body,str): body=body.encode()
        self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'")
        for k,v in (extra or {}).items(): self.send_header(k,v)
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        u=urlsplit(self.path)
        try:
            if u.path=='/api/metrics': return self.respond(200,json.loads((ROOT/'reports'/'metrics.json').read_text()))
            if u.path=='/api/progress': return self.respond(200,reviews.progress())
            if u.path=='/api/candidate': return self.respond(200,{'candidate':reviews.next_candidate(parse_qs(u.query).get('language',['Any'])[0])})
            if u.path=='/api/reviews.csv': return self.respond(200,reviews.export_csv(),'text/csv; charset=utf-8',{'Content-Disposition':'attachment; filename="human_reviews.csv"'})
            file={'/':'index.html','/style.css':'style.css','/app.js':'app.js','/model.js':'model.js'}.get(u.path)
            if file: return self.respond(200,(ROOT/'web'/file).read_bytes(),mimetypes.guess_type(file)[0]+'; charset=utf-8')
            self.respond(404,{'error':'Not found'})
        except (ValueError,FileNotFoundError) as e: self.respond(400,{'error':str(e)})
    def do_POST(self):
        try:
            if self.headers.get('Origin') and self.headers['Origin'] not in (f'http://{self.headers.get("Host")}',): return self.respond(403,{'error':'Cross-origin requests are disabled.'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.respond(415,{'error':'JSON required.'})
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=60000: raise ValueError('Invalid request size.')
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict): raise ValueError('JSON object required.')
            if self.path=='/api/analyze': return self.respond(200,analyze(str(data.get('text','')),data.get('language','Auto')))
            if self.path=='/api/review': return self.respond(201,reviews.save_review(data))
            self.respond(404,{'error':'Not found'})
        except (ValueError,TypeError) as e: self.respond(400,{'error':str(e)})
        except FileNotFoundError: self.respond(503,{'error':'Model unavailable. Run python -m src.train.'})
        except Exception:
            self.respond(500,{'error':'Processing failed. Check local server logs.'})
    def log_message(self,format,*args):
        # Only request metadata, never raw text.
        super().log_message(format,*args)
def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8000);p.add_argument('--open',action='store_true');a=p.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
    print(f'HarmGrader: http://127.0.0.1:{a.port}',flush=True)
    if a.open:
        import webbrowser
        webbrowser.open(f'http://127.0.0.1:{server.server_port}/')
    try:server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__':main()

