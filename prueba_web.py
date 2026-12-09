"""Pruebas de la web: primera vez, contraseña, sesiones, protecciones, ajustes y textos en los dos idiomas."""
import atexit
import http.client
import json
import logging
import os
import shutil
import socket
import re
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from contextlib import closing

os.environ["PANEL_DATOS"] = tempfile.mkdtemp(prefix="prueba-panel-")
atexit.register(shutil.rmtree, os.environ["PANEL_DATOS"], True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nucleo as N  # noqa: E402
import router  # noqa: E402
import web  # noqa: E402

router.CONF_ANTIGUA = os.path.join(N.DATOS, "no-existe.conf")  # nunca la de verdad

N.preparar()
ROUTER, PC = "00:00:5e:00:53:01", "00:00:5e:00:53:03"
with closing(N.abrir()) as c, c:
    for mac, ip, padre in ((ROUTER, "192.168.0.1", "internet"), (PC, "192.168.0.11", "")):
        c.execute("INSERT INTO equipos(mac,ip,padre,visto_1,visto_n,online,auto) VALUES(?,?,?,0,0,1,1)", (mac, ip, padre))
    N.meta(c, "router_mac", ROUTER)

srv = web.Servidor(("127.0.0.1", 0), web.Web)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_port}"
HOST = f"127.0.0.1:{srv.server_port}"
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def pedir(ruta, datos=None, cookie=None, origen=HOST, host=None):
    cab = {}
    cuerpo = None
    if datos is not None:
        cuerpo = json.dumps(datos).encode()
        cab.update({"Content-Type": "application/json", "Origin": f"http://{origen}"})
    if cookie:
        cab["Cookie"] = cookie
    if host:
        cab["Host"] = host
    pet = urllib.request.Request(BASE + ruta, cuerpo, cab)
    try:
        with NO_PROXY.open(pet, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}") if "json" in r.headers.get("Content-Type", "") else r.read(), r.headers.get("Set-Cookie")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}"), e.headers.get("Set-Cookie")


def cookie_de(set_cookie):
    return set_cookie.split(";")[0]


# Pagina y textos accesibles sin sesion; datos no
assert pedir("/")[0] == 200 and pedir("/i18n/en.json")[0] == 200
with NO_PROXY.open(BASE + "/", timeout=10) as r:
    csp = r.headers["Content-Security-Policy"]
assert all(x in csp for x in ("object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'")), csp
s, d, _ = pedir("/api/sesion")
assert s == 200 and d["configurado"] is False and d["autenticado"] is False
assert pedir("/api/estado")[0] == 401

# DNS rebinding: un nombre de Host ajeno no pasa
assert pedir("/api/sesion", host="evil.example.com")[0] == 403
# En el navegador, una pagina que explica que pasa (y no pinta como HTML lo que venga en el Host)
try:
    NO_PROXY.open(urllib.request.Request(BASE + "/", headers={"Host": "panel<b>.lan"}), timeout=10)
    raise AssertionError("deberia ser 403")
except urllib.error.HTTPError as e:
    pagina = e.read().decode()
    assert e.code == 403 and "text/html" in e.headers["Content-Type"] and "PANEL_HOSTS" in pagina
    assert "panel&lt;b&gt;.lan" in pagina and "panel<b>" not in pagina


def pagina_403(cabeceras):
    try:
        NO_PROXY.open(urllib.request.Request(BASE + "/", headers=cabeceras), timeout=10)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    raise AssertionError("deberia ser 403")


# Un dominio publico (tunel, engaño con DNS) no se sugiere para PANEL_HOSTS; un nombre de la red de casa si
s, pagina = pagina_403({"Host": "panel.ejemplo.com"})
assert s == 403 and "PANEL_HOSTS=" not in pagina and "túnel" in pagina
assert "PANEL_HOSTS=panel-red.home" in pagina_403({"Host": "panel-red.home"})[1]
assert "PANEL_HOSTS=" not in pagina_403({"Host": "panel.tail1234.ts.net"})[1]  # .ts.net solo desde una IP de Tailscale
assert web.nombre_local("panel.tail1234.ts.net", tailscale=True) and web.nombre_local("nas") and not web.nombre_local("")

# Detras de un proxy o tunel la conexion llega desde 127.0.0.1 aunque venga de internet: se rechaza, aun con nombre propio
assert pedir("/api/sesion")[0] == 200  # sin cabeceras de proxy, entra
for cabecera in web.CABECERAS_PROXY:
    pet =urllib.request.Request(BASE + "/api/sesion", headers={cabecera: "203.0.113.50"})
    try:
        NO_PROXY.open(pet, timeout=10)
        raise AssertionError(cabecera)
    except urllib.error.HTTPError as e:
        assert e.code == 403 and json.loads(e.read()) == {"error": "no_permitido"}, cabecera
s, pagina = pagina_403({"X-Forwarded-For": "203.0.113.50"})
assert s == 403 and "proxy" in pagina and "PANEL_HOSTS" not in pagina

# Primera vez: hace falta el codigo que sale en el registro; contraseña corta no; luego bien, con sesion
codigo = web.preparar_codigo()
assert re.fullmatch(r"[A-Z2-9]{8}", codigo) and web.preparar_codigo() == codigo  # el mismo hasta que se usa
assert pedir("/api/configurar", {"clave": "una clave larga"})[:2] == (403, {"error": "codigo_malo"})
assert pedir("/api/configurar", {"clave": "una clave larga", "codigo": "AAAA-AAAA"})[1]["error"] == "codigo_malo"
assert pedir("/api/configurar", {"clave": "corta", "codigo": codigo})[1]["error"] == "clave_corta"
web._fallos.clear()
s, d, sc = pedir("/api/configurar", {"clave": "una clave larga", "nombre": "Casa de prueba", "idioma": "en",
                                     "codigo": f" {codigo[:4].lower()}-{codigo[4:]} "})  # como se copie
assert s == 200 and "HttpOnly" in sc and "SameSite=Strict" in sc
ck = cookie_de(sc)
assert pedir("/api/configurar", {"clave": "otra clave larga", "codigo": codigo})[1]["error"] == "ya_configurado"
assert web.preparar_codigo() == "" and not web.codigo_correcto(codigo)  # con contraseña ya no hay codigo
s, d, _ = pedir("/api/sesion", cookie=ck)
assert d["autenticado"] and d["idioma"] == "en" and d["nombre"] == "Casa de prueba"
s, d, _ = pedir("/api/estado", cookie=ck)
assert s == 200 and len(d["equipos"]) == 2 and d["router_mac"] == ROUTER

# Peticiones que cambian algo: sin Origin propio o sin JSON, nada
assert pedir("/api/equipo", {"mac": PC}, cookie=ck, origen="evil.example.com")[0] == 403

# Editar un equipo: tipos con codigo, bucles impedidos, deja de ser automatico
assert pedir("/api/equipo", {"mac": PC, "nombre": "PC", "tipo": "Ordenador", "padre": "", "medio": "cable"}, cookie=ck)[1]["error"] == "no_valido"
assert pedir("/api/equipo", {"mac": PC, "nombre": "PC", "tipo": "ordenador", "padre": ROUTER, "medio": "cable"}, cookie=ck)[1]["error"] == ""
assert pedir("/api/equipo", {"mac": ROUTER, "nombre": "R", "tipo": "red", "padre": PC, "medio": "cable"}, cookie=ck)[1]["error"] == "bucle"
with closing(N.abrir()) as c:
    assert tuple(c.execute("SELECT tipo, auto, conocido FROM equipos WHERE mac=?", (PC,)).fetchone()) == ("ordenador", 0, 1)

# Ponerle nombre no apaga la colocacion automatica; cambiar a mano donde esta, si
MOVIL = "00:00:5e:00:53:04"
with closing(N.abrir()) as c, c:
    c.execute("INSERT INTO equipos(mac,ip,padre,medio,boca,visto_1,visto_n,online,auto) VALUES(?,?,?,?,?,0,0,1,1)",
              (MOVIL, "192.168.0.12", ROUTER, "wifi", "wifi5"))
auto = lambda: N.abrir().execute("SELECT auto FROM equipos WHERE mac=?", (MOVIL,)).fetchone()["auto"]
movil = {"mac": MOVIL, "nombre": "Movil", "tipo": "movil", "padre": ROUTER, "medio": "wifi", "boca": "wifi5"}
assert pedir("/api/equipo", movil, cookie=ck)[1]["error"] == "" and auto() == 1
assert pedir("/api/equipo", {**movil, "boca": "salon"}, cookie=ck)[1]["error"] == "" and auto() == 0

# Quitar equipos: solo desconectados, sin nada colgando y sin candado; la estrella y el candado no tocan lo demas
VIEJO, HIJO = "00:00:5e:00:53:05", "00:00:5e:00:53:06"
with closing(N.abrir()) as c, c:
    for mac, padre in ((VIEJO, ""), (HIJO, VIEJO)):
        c.execute("INSERT INTO equipos(mac,ip,padre,visto_1,visto_n,online) VALUES(?,?,?,0,0,0)", (mac, "192.168.1.50", padre))
        c.execute("INSERT INTO sesiones(mac,ip,inicio,fin,abierta) VALUES(?,?,0,0,0)", (mac, "192.168.1.50"))
    N.meta_json(c, "bocas", valor={"LAN3": HIJO})
borrar = lambda mac: pedir("/api/equipo", {"mac": mac, "borrar": True}, cookie=ck)[1]["error"]
assert borrar(MOVIL) == "conectado" and borrar("00:00:5e:00:53:99") == "no_existe" and borrar(VIEJO) == "tiene_hijos"
marcar = lambda **k: pedir("/api/equipo", {"mac": HIJO, **k}, cookie=ck)[1]["error"]
assert marcar(fijo="si") == "no_valido" and marcar(bloqueado=1) == "no_valido"
assert marcar(bloqueado=True) == "" and borrar(HIJO) == "bloqueado"
assert marcar(fijo=True) == ""
with closing(N.abrir()) as c:
    assert tuple(c.execute("SELECT fijo, bloqueado, conocido, padre FROM equipos WHERE mac=?", (HIJO,)).fetchone()) == (1, 1, 0, VIEJO)
assert marcar(bloqueado=False) == ""  # un favorito sin candado si se puede quitar
assert borrar(HIJO) == "" and borrar(VIEJO) == ""  # sin el hijo, el padre ya se puede quitar
with closing(N.abrir()) as c:
    assert not c.execute("SELECT 1 FROM equipos WHERE mac IN (?,?) UNION SELECT 1 FROM sesiones WHERE mac IN (?,?)",
                         (VIEJO, HIJO, VIEJO, HIJO)).fetchone()
    assert N.meta_json(c, "bocas", {}) == {}  # la boca que lo tenia queda libre

# Nodos sin IP y bocas
assert pedir("/api/nodo", {"nombre": "Switch", "padre": ROUTER, "boca": ""}, cookie=ck)[1]["error"] == ""
nid = pedir("/api/estado", cookie=ck)[1]["nodos"][0]["id"]
assert pedir("/api/equipo", {"mac": PC, "nombre": "PC", "tipo": "ordenador", "padre": nid, "medio": "cable"}, cookie=ck)[1]["error"] == ""
assert pedir("/api/nodo", {"id": nid, "borrar": True}, cookie=ck)[1]["error"] == "tiene_hijos"
assert pedir("/api/bocas", {"LAN4": nid, "wifi": ""}, cookie=ck)[1]["error"] == ""
assert pedir("/api/bocas", {"LAN4": "no-existe"}, cookie=ck)[1]["error"] == "padre_no_existe"
assert pedir("/api/bocas", {"<script>": ""}, cookie=ck)[1]["error"] == "no_valido"
assert pedir("/api/bocas", {"LAN1": ["x"]}, cookie=ck)[:2] == (400, {"error": "no_valido"})

# Un fallo inesperado responde 500 con un error que la web sabe mostrar, en vez de cortar la conexion
original, web.guardar_nodo = web.guardar_nodo, lambda d: 1 / 0
logging.disable(logging.CRITICAL)
assert pedir("/api/nodo", {"nombre": "x"}, cookie=ck)[:2] == (500, {"error": "interno"})
logging.disable(logging.NOTSET)
web.guardar_nodo = original
s, d, _ = pedir("/api/ajustes", cookie=ck)
assert d["bocas"] == {"LAN4": nid} and "zte_f6600p" in d["modelos"] and d["router"]["tipo"] == ""
assert d["escaneo"] == {"rango": "", "red": ""}

# Router: sin datos no; quitarlo si
assert pedir("/api/router", {"tipo": "zte_f6600p", "usuario": "", "clave": ""}, cookie=ck)[1]["error"] == "faltan_datos"
assert pedir("/api/router", {"tipo": "otro"}, cookie=ck)[1]["error"] == "no_valido"
assert pedir("/api/router", {"tipo": ""}, cookie=ck)[1]["error"] == ""

# Cambiar la contraseña: hace falta la actual; las demas sesiones caducan
s, d, sc2 = pedir("/api/entrar", {"clave": "una clave larga"})
ck2 = cookie_de(sc2)
assert pedir("/api/clave", {"actual": "mala", "nueva": "nueva clave larga"}, cookie=ck)[1]["error"] == "clave_mala"
assert pedir("/api/clave", {"actual": "una clave larga", "nueva": "nueva clave larga"}, cookie=ck)[1]["error"] == ""
assert pedir("/api/estado", cookie=ck)[0] == 200 and pedir("/api/estado", cookie=ck2)[0] == 401

# Salir invalida la sesion
assert pedir("/api/salir", {}, cookie=ck)[0] == 200 and pedir("/api/estado", cookie=ck)[0] == 401

# Muchas entradas a la vez: como mucho dos scrypt (16 MB cada uno) en marcha a la vez
real, vivos, cerrojo = web.hashlib.scrypt, {"n": 0, "max": 0}, threading.Lock()


def contado(*a, **k):
    with cerrojo:
        vivos["n"] += 1
        vivos["max"] = max(vivos["max"], vivos["n"])
    try:
        time.sleep(0.05)
        return real(*a, **k)
    finally:
        with cerrojo:
            vivos["n"] -= 1


web.hashlib.scrypt = contado
hilos = [threading.Thread(target=pedir, args=("/api/entrar", {"clave": "nueva clave larga"})) for _ in range(8)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
web.hashlib.scrypt = real
assert 1 <= vivos["max"] <= 2, vivos

# Fuerza bruta: tras 5 fallos, espera
web._fallos.clear()
for _ in range(5):
    assert pedir("/api/entrar", {"clave": "mala"})[0] == 401
assert pedir("/api/entrar", {"clave": "nueva clave larga"})[0] == 429

# Tope para todos: cambiar de IP no sirve para seguir probando contraseñas
web._fallos.clear()
web._fallos_global.clear()
for i in range(web.MAX_FALLOS_GLOBAL - 1):
    web.anotar_fallo(f"10.0.0.{i + 1}")
assert not web.bloqueado("192.168.0.99")
web.anotar_fallo("10.0.1.1")
assert web.bloqueado("192.168.0.99") and pedir("/api/entrar", {"clave": "nueva clave larga"})[:2] == (429, {"error": "espera"})
web._fallos_global.clear()
assert pedir("/api/entrar", {"clave": "nueva clave larga"})[0] == 200

# Tope de conexiones a la vez: con el cupo lleno de conexiones quietas, la siguiente se cierra; al irse, se atiende
mini = web.Servidor(("127.0.0.1", 0), web.Web, maximo=2)
threading.Thread(target=mini.serve_forever, daemon=True).start()
URL_MINI = f"http://127.0.0.1:{mini.server_port}/api/sesion"
quietas = [socket.create_connection(("127.0.0.1", mini.server_port)) for _ in range(2)]
time.sleep(0.3)
try:
    NO_PROXY.open(URL_MINI, timeout=5)
    raise AssertionError("deberia cerrarse")
except (urllib.error.URLError, http.client.RemoteDisconnected, ConnectionError):
    pass
for q in quietas:
    q.close()
for _ in range(30):
    try:
        with NO_PROXY.open(URL_MINI, timeout=5) as r:
            assert r.status == 200
        break
    except (urllib.error.URLError, http.client.RemoteDisconnected, ConnectionError):
        time.sleep(0.1)
else:
    raise AssertionError("el cupo no se libera")
mini.shutdown()

# Textos: mismas claves en los dos idiomas, y todas las que usa la pagina existen
base = os.path.dirname(os.path.abspath(__file__))
es = json.load(open(os.path.join(base, "web/i18n/es.json"), encoding="utf-8"))
en = json.load(open(os.path.join(base, "web/i18n/en.json"), encoding="utf-8"))
assert set(es) == set(en), sorted(set(es) ^ set(en))
for k in es:
    assert set(re.findall(r"\{(\w+)\}", es[k])) == set(re.findall(r"\{(\w+)\}", en[k])), k
js = open(os.path.join(base, "web/app.js"), encoding="utf-8").read()
usadas = {k for k in re.findall(r"\bt\('([^']+)'", js) if not k.endswith((".", "_")) and k not in ("IP", "MAC")}
faltan = usadas - set(es)
assert not faltan, sorted(faltan)
dinamicas = ["nav.ajustes", "tipo.movil", "medio.nada", "error.bucle", "error.interno", "error.codigo_malo", "ev.punto", "evtxt.punto", "bajada.sin_upnp", "rango.7d",
             "graf.titulo.7d", "aj.router_clave", "aj.router_error", "aj.router_sin_configurar", "estado.nuevo", "editar", "identificar",
             "sin_id", "sin_id_privada", "hist.sin_router", "hist.conectado", "f.equipo", "hora", "que_paso"]
assert all(k in es for k in dinamicas), [k for k in dinamicas if k not in es]
srv.shutdown()
print("Pruebas de la web correctas")
