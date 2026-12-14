"""NOVA development API: read-only host visibility only."""
from __future__ import annotations
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from nova.core.collectors import get_network_info, get_system_info, get_systemd_services
from nova.core.docker import list_containers
from nova.core.network import get_network_diagnostics
from nova.core.systemd import get_service_logs, get_service_unit, list_service_units

app = FastAPI(title="NOVA Server Manager — Development", docs_url=None, redoc_url=None, openapi_url=None)

@app.middleware("http")
async def no_store_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response

@app.get("/api/health")
def health(): return {"status": "ok", "mode": "development-read-only", "timestamp": datetime.now(timezone.utc).isoformat()}
@app.get("/api/system")
def system(): return get_system_info()
@app.get("/api/network")
def network(): return get_network_info()
@app.get("/api/network/diagnostics")
def network_diagnostics(): return get_network_diagnostics()
@app.get("/api/services")
def services(): return get_systemd_services()
@app.get("/api/systemd/units")
def systemd_units(limit: int = 200):
    return list_service_units(limit)
@app.get("/api/systemd/units/{unit}/logs")
def systemd_unit_logs(unit: str, lines: int = 100):
    try:
        return get_service_logs(unit, lines)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
@app.get("/api/systemd/units/{unit}")
def systemd_unit(unit: str):
    try:
        return get_service_unit(unit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
@app.get("/api/docker")
def docker(): return list_containers()
@app.get("/api/overview")
def overview(): return {"mode": "development-read-only", "system": get_system_info(), "network": get_network_info(), "systemd": get_systemd_services(), "docker": list_containers()}

DASHBOARD = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NOVA Server Manager</title>
<style>
:root{color-scheme:dark;--bg:#10151d;--panel:#192331;--line:#2a394b;--muted:#aab8c8;--accent:#75b7ff}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#edf3fa;font:15px/1.5 system-ui,sans-serif}header{padding:24px max(20px,calc((100vw - 1120px)/2));border-bottom:1px solid var(--line);background:#141d29}header h1{margin:0;font-size:25px;letter-spacing:.04em}header p{margin:5px 0 0;color:var(--muted)}main{max-width:1120px;margin:24px auto;padding:0 20px}.notice{padding:12px 15px;border:1px solid #3d604f;background:#14271f;border-radius:10px;color:#b8f0d4;margin-bottom:18px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;min-width:0}h2{font-size:16px;margin:0 0 12px;color:var(--accent)}.value{font-size:20px;font-weight:650;overflow-wrap:anywhere}.muted{color:var(--muted);font-size:13px}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:330px;overflow:auto;font:12px/1.5 ui-monospace,monospace;color:#d2deeb;margin:0}footer{max-width:1120px;margin:18px auto 32px;padding:0 20px;color:var(--muted);font-size:12px}button{background:#263c55;color:#edf3fa;border:1px solid #45617f;border-radius:8px;padding:8px 12px;cursor:pointer}
</style></head><body><header><h1>NOVA</h1><p>Server Manager · Monitorización de desarrollo</p></header><main><div class="notice">Modo de desarrollo de solo lectura. NOVA no modifica la red, los servicios ni los contenedores.</div><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px"><span id="updated" class="muted">Consultando el sistema…</span><button onclick="refresh()">Actualizar</button></div><div class="grid">
<section class="card"><h2>Sistema</h2><div id="system" class="value">—</div><div id="system-detail" class="muted"></div></section><section class="card"><h2>Memoria</h2><div id="memory" class="value">—</div><div id="memory-detail" class="muted"></div></section><section class="card"><h2>Almacenamiento raíz</h2><div id="disk" class="value">—</div><div id="disk-detail" class="muted"></div></section><section class="card"><h2>Procesador</h2><div id="cpu" class="value">—</div><div id="cpu-detail" class="muted"></div></section><section class="card"><h2>Interfaces de red</h2><pre id="network">Cargando…</pre></section><section class="card"><h2>Rutas predeterminadas</h2><pre id="routes">Cargando…</pre></section><section class="card" style="grid-column:1/-1"><h2>Diagnóstico de red · solo lectura</h2><pre id="network-diagnostics">Consultando backends, perfiles y DNS…</pre></section><section class="card"><h2>Servicios systemd activos</h2><div id="services-count" class="value">—</div><pre id="services"></pre></section><section class="card" style="grid-column:1/-1"><h2>Inventario systemd · solo lectura</h2><pre id="systemd-inventory">Cargando…</pre></section><section class="card"><h2>Docker</h2><div id="docker" class="value">—</div><pre id="containers"></pre></section>
</div></main><footer>Vista de desarrollo · API de solo lectura · No es una instalación de producción.</footer><script>
const byId=id=>document.getElementById(id);const fmt=n=>{if(n===null||n===undefined)return 'No disponible';const u=['B','KB','MB','GB','TB'];let i=0;while(n>=1024&&i<u.length-1){n/=1024;i++}return n.toFixed(1)+' '+u[i]};
async function refresh(){try{const [r,ur,nr]=await Promise.all([fetch('/api/overview',{cache:'no-store'}),fetch('/api/systemd/units?limit=200',{cache:'no-store'}),fetch('/api/network/diagnostics',{cache:'no-store'})]);if(!r.ok||!ur.ok||!nr.ok)throw new Error('HTTP '+(!r.ok?r.status:!ur.ok?ur.status:nr.status));const d=await r.json(),u=await ur.json(),n=await nr.json(),s=d.system,m=s.memory,fs=s.root_filesystem;byId('system').textContent=s.hostname||'Host';byId('system-detail').textContent=(s.os||'')+' · '+(s.architecture||'');byId('memory').textContent=m?fmt(m.used_bytes)+' / '+fmt(m.total_bytes):'No disponible';byId('memory-detail').textContent=m?'Disponible: '+fmt(m.available_bytes):'';byId('disk').textContent=fs?fmt(fs.used_bytes)+' / '+fmt(fs.total_bytes):'No disponible';byId('disk-detail').textContent=fs?'Libre: '+fmt(fs.free_bytes):'';byId('cpu').textContent=s.cpu_logical_count??'No disponible';byId('cpu-detail').textContent=(s.cpu_model||'')+' · carga '+(s.load_average||[]).join(' / ');byId('network').textContent=JSON.stringify(d.network.interfaces,null,2);byId('routes').textContent=JSON.stringify(d.network.default_routes,null,2);byId('network-diagnostics').textContent=JSON.stringify(n,null,2);byId('services-count').textContent=d.systemd.available?d.systemd.count+' activos':'No disponible';byId('services').textContent=d.systemd.services.map(x=>x.unit+' — '+x.description).join('\n')||d.systemd.error||'Sin servicios listados';byId('systemd-inventory').textContent=u.available?u.units.map(x=>x.unit+' | '+x.active+'/'+x.sub+' | inicio: '+x.unit_file_state+' | '+x.description).join('\n')+(u.truncated?'\n… inventario limitado':''):(u.error||'systemd no disponible');byId('docker').textContent=d.docker.available?'Docker '+(d.docker.version||'disponible'):'No disponible';byId('containers').textContent=d.docker.available?d.docker.containers.map(x=>x.name+' | '+x.state+' | '+x.image+(x.compose_project?' | Compose: '+x.compose_project:'')).join('\\n')+'\\n\\nProyectos Compose: '+d.docker.compose_projects.map(x=>x.name+' ('+x.containers+')').join(', '):(d.docker.error||'');byId('updated').textContent='Actualizado: '+new Date().toLocaleTimeString()}catch(e){byId('updated').textContent='Error de consulta: '+e.message}}
refresh();setInterval(refresh,15000);
</script></body></html>"""
@app.get("/", response_class=HTMLResponse)
def dashboard(): return HTMLResponse(DASHBOARD)
