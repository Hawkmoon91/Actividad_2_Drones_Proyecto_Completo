"""Vista local. Solo sirve el panel compilado y su estado."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import webbrowser
from .dashboard import build_dashboard


def serve(results, paths, output=None):
    files = [results / 'runs.json', results / 'environment.json', *map(Path, paths)]
    stamp = page = None
    version = 0

    def refresh():
        nonlocal stamp, page, version
        current = [(p.stat().st_mtime_ns, p.stat().st_size) if p.exists() else None for p in files]
        if current != stamp:
            html = build_dashboard(results, paths, output).read_text(encoding='utf8')
            version += 1
            script = """
<script>
const statusLabel = document.getElementById('sync');
statusLabel.textContent = 'En vivo';
setInterval(async () => {
  try {
    const reply = await fetch('/version', {cache:'no-store'});
    if (!reply.ok) throw Error();
    if (Number(await reply.text()) !== VERSION) {
      sessionStorage.setItem('vista', JSON.stringify(['scenario','seed','priority'].map(id=>document.getElementById(id).value).concat(document.querySelector('[aria-selected=true]').dataset.tab)));
      location.reload();
    }
    statusLabel.textContent = 'En vivo';
  } catch { statusLabel.textContent = 'Sin actualizar · última copia válida'; }
}, 1500);
const previous = sessionStorage.getItem('vista');
if (previous) {
  sessionStorage.removeItem('vista');
  const values = JSON.parse(previous);
  ['scenario','seed','priority'].forEach((id,i)=>{
    const el = document.getElementById(id);
    if ([...el.options].some(o=>o.value===values[i])) {
      el.value=values[i];
      el.dispatchEvent(new Event('change'));
    }
  });
  document.getElementById('tab-'+values[3])?.click();
}
</script>""".replace('VERSION', str(version))
            page = html.replace('</body>', script + '</body>').encode()
            stamp = current

    class Panel(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ('/', '/version'):
                return self.send_error(404)
            try:
                refresh()
            except Exception as error:
                print('Datos pendientes de validar:', error, flush=True)
                if self.path == '/version':
                    return self.send_error(503)
            body = page if self.path == '/' else str(version).encode()
            self.send_response(200)
            self.send_header('Content-Type', ('text/html' if self.path == '/' else 'text/plain') + '; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    refresh()
    with HTTPServer(('127.0.0.1', 0), Panel) as server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(url, flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
