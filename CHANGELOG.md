# Cambios

Lo que cambia en cada versión publicada en [Releases](../../releases). **[English below](#changes-english)**

## v1.0 (9 de diciembre de 2026)

Cambios sobre la primera versión pública (27 de noviembre de 2026). Para actualizar, ejecuta otra vez `instalar.sh` con la versión nueva, o `docker compose up -d --build`: conserva los datos.

### Nuevo

- **Web rediseñada.** El Resumen abre con un panel de red: una boca por equipo, ordenadas por IP, con su LED de estado. El borde indica si va por cable, WiFi o es virtual. Tema claro u oscuro según el sistema.
- **Dispositivos:** el menú ⋮ de cada fila marca un equipo como favorito (sale el primero), lo bloquea (no se olvida nunca) o lo elimina si está desconectado.
- **El mapa muestra solo lo conectado.** Una nota dice cuántos desconectados hay y enlaza a Dispositivos.
- La primera vez, el panel pide un **código de instalación** que sale en el registro, para que nadie más de tu red ponga la contraseña antes que tú.
- Opciones nuevas: `PANEL_RED` (rangos a escanear) y `PANEL_DNS=0` (sin DNS inverso). Ver [Opciones](README.md#opciones).

### Seguridad

- Rechaza lo que llegue a través de un proxy o un túnel (nginx, Cloudflare Tunnel, Tailscale Funnel...), y explica por qué.
- La contraseña del router queda ligada a su MAC: si la puerta de enlace cambia de equipo, no se le envía.
- Además del límite por IP, un límite global de 30 fallos de acceso cada 15 minutos.
- Servicio de systemd más restringido; como mucho 64 conexiones a la vez; cabeceras CSP más estrictas.
- La imagen de Docker y las acciones de GitHub van fijadas por hash.

### Corregido

- La bajada de internet se medía mal con contadores de 64 bits.
- Poner nombre a un equipo dejaba de colocarlo solo en el mapa.
- La boca WiFi del router se guardaba con el texto traducido (se repara sola al actualizar).
- Los móviles con MAC privada que cambia se acumulaban: los que llevan 30 días sin verse se olvidan.
- En redes mayores que /22 el escaneo no daba tiempo: ahora escanea el /22 propio y el router.

---

<a id="changes-english"></a>

# Changes (English)

## v1.0 (9 December 2026)

Changes since the first public version (27 November 2026). To update, run `instalar.sh` again from the new version, or `docker compose up -d --build`: your data is kept.

### New

- **Redesigned web page.** The Summary opens with a patch panel: one port per device, sorted by IP, with its status LED. The border shows cable, WiFi or virtual. Light or dark theme following the system.
- **Devices:** the ⋮ menu on each row marks a device as a favourite (listed first), locks it (never forgotten) or deletes it when it is offline.
- **The map only shows what is connected.** A note says how many devices are offline and links to Devices.
- The first time, the panel asks for a **setup code** printed in the log, so nobody else on your network can set the password before you.
- New options: `PANEL_RED` (ranges to scan) and `PANEL_DNS=0` (no reverse DNS). See [Options](README.md#options).

### Security

- Rejects anything coming through a proxy or a tunnel (nginx, Cloudflare Tunnel, Tailscale Funnel...), and explains why.
- The router password is tied to the router's MAC: if the gateway becomes another device, it is not sent.
- On top of the per-IP limit, a global limit of 30 failed logins every 15 minutes.
- Tighter systemd service; at most 64 connections at once; stricter CSP headers.
- The Docker image and GitHub actions are pinned by hash.

### Fixed

- Internet download was measured wrongly with 64-bit counters.
- Naming a device stopped it from being placed on the map automatically.
- The router's WiFi port was stored with its translated text (repaired automatically on update).
- Phones with a changing private MAC piled up: those not seen for 30 days are forgotten.
- On networks larger than /22 the scan ran out of time: it now scans its own /22 and the router.
