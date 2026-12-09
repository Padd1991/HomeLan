# Seguridad

Si encuentras un fallo de seguridad, **no abras un issue público**: avisa en privado desde la pestaña **Security** de este repositorio, con **Report a vulnerability**. Solo lo verá quien mantiene el proyecto.

Cuenta qué versión usas, cómo está instalado (Docker, `instalar.sh` o Proxmox) y los pasos para reproducirlo. Se corrige en la última versión; las anteriores no reciben arreglos.

Qué se considera un fallo: que alguien de tu red entre al panel sin la contraseña, que se pueda leer la contraseña del router o la base de datos, que el panel cambie algo de la red (debe solo leer) o que envíe datos fuera de casa. Abrir el panel a internet o ponerlo detrás de un proxy va en contra de lo que pide el [README](README.md#seguridad-y-datos), y no cuenta como fallo.

---

# Security (English)

If you find a security issue, **please do not open a public issue**: report it privately from this repository's **Security** tab, with **Report a vulnerability**. Only the maintainer will see it.

Include the version you use, how it is installed (Docker, `instalar.sh` or Proxmox) and the steps to reproduce it. Fixes go into the latest version; older versions do not get fixes.

What counts as a vulnerability: someone on your network getting into the panel without the password, reading the router password or the database, the panel changing anything on the network (it must only read) or sending data out of your home. Exposing the panel to the internet or putting it behind a proxy goes against the [README](README.md#security-and-data) and is not a vulnerability.
