# TIGO BUSINESS

Navegador de escritorio real para Windows 10 y Windows 11. Usa el motor
Chromium de Qt WebEngine (la misma base de Microsoft Edge y Google Chrome), por
lo que abre YouTube, Gmail, Google, Facebook, WhatsApp Web y sitios modernos con
HTML5, CSS3, JavaScript, WebGL, video, audio, cookies, sesiones y HTTPS.

La aplicacion no es una pagina web: es un programa de escritorio con motor
Chromium integrado, perfiles persistentes y funciones reales.

---

## 1. Tecnologia elegida

| Opcion | Decision |
| --- | --- |
| CEF | Descartado: integracion y empaquetado mas pesados. |
| WebView2 | Solo Windows, requiere el runtime Edge y ata la app a una version externa. |
| **Qt WebEngine + PySide6** | **Elegido**: Chromium completo, multiplataforma, mantenimiento simple, empaquetado con PyInstaller. |

Motor: Chromium (Qt WebEngine 6.12), con aceleracion por hardware, cifrado TLS y
almacenamiento del perfil en disco.

## 2. Estructura del proyecto

```
main.py                  arranque y perfil persistente
requirements.txt         dependencias
iniciar.bat              instala dependencias y abre el navegador
tigo_business.spec       receta PyInstaller (.EXE)
build_exe.bat            compilacion del ejecutable
assets/                  icono de la aplicacion
tigo/
  config.py              ajustes persistentes, buscadores, interpretacion de la barra
  theme.py               temas claro/oscuro, iconos SVG y logotipo
  main_window.py         ventana principal: pestanas, barra, marcadores, atajos, sesion
  tab.py                 pestana: vista Chromium, zoom, estado, relleno de credenciales
  webpage.py             pagina: permisos, certificados, ventanas emergentes, fullscreen
  newtab.py              puente de la pagina de inicio (comandos locales)
  adblock.py             bloqueo de anuncios y rastreadores (interceptor de peticiones)
  bookmarks.py           marcadores con carpetas
  history.py             historial en SQLite
  vault.py               contrasenas cifradas con DPAPI de Windows
  downloads.py           descargas reales: progreso, pausa, reanudar, cancelar
  dialogs.py             marcadores, historial, contrasenas, cookies, configuracion
  resources/newtab.html  pagina de inicio de TIGO BUSINESS
```

Datos del usuario (nada se envia a servidores propios):

```
%LOCALAPPDATA%\TigoBusiness\
  settings.json     ajustes
  history.db        historial
  bookmarks.json    marcadores
  vault.json        contrasenas cifradas
  session.json      pestanas abiertas
  profile\          cookies, sesiones, localStorage del motor
  cache\            cache del motor
```

## 3. Instalacion

Requisitos: Windows 10/11 de 64 bits y Python 3.10 o posterior.

```bat
python -m pip install -r requirements.txt
```

## 4. Ejecutar

Doble clic en `iniciar.bat`, o desde una consola:

```bat
python main.py
```

En algunos equipos conviene forzar el motor grafico:

```bat
set QTWEBENGINE_CHROMIUM_FLAGS=--enable-features=VaapiVideoDecoder
python main.py
```

## 4b. Version portable (sin instalar Python)

El proyecto genera un unico ejecutable `TigoBusinessPortable.exe` con el motor
Chromium dentro. Se abre con doble clic y no necesita Python ni instalador.

```bat
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean tigo_portable.spec
```

Resultado en `dist\TigoBusinessPortable.exe` (aprox. 215 MB). La primera vez
tarda unos segundos porque descomprime el motor en una carpeta temporal. Si
Windows muestra un aviso de SmartScreen, hay que firmar el archivo con un
certificado de codigo para evitarlo.

Nota: GitHub Pages solo publica la pagina de presentacion. Un sitio web no puede
abrir un programa de escritorio, por eso el navegador se descarga desde la
seccion Releases del repositorio.

## 5. Compilar como .EXE

```bat
build_exe.bat
```

El resultado queda en `dist\TigoBusiness\TigoBusiness.exe` (carpeta portable).
Ese archivo abre el navegador con el motor incluido.

Para un instalador unico con Inno Setup, usa `dist\TigoBusiness\` como origen:

```ini
[Setup]
AppName=TIGO BUSINESS
AppVersion=1.0.0
DefaultDirName={autopf}\TIGO BUSINESS
OutputBaseFilename=TigoBusinessSetup
SetupIconFile=assets\tigo_business.ico
[Files]
Source: "dist\TigoBusiness\*"; DestDir: "{app}"; Flags: recursesubdirs
[Icons]
Name: "{autoprograms}\TIGO BUSINESS"; Filename: "{app}\TigoBusiness.exe"
```

## 6. Funciones implementadas

**Pestanas**: crear, cerrar, cambiar, duplicar, restaurar cerradas (Ctrl+Shift+T),
titulo y favicon reales, sonido por pestana, menu contextual, pestanas en segundo
plano.

**Barra de navegacion**: barra de direcciones funcional con autocompletado de
historial y marcadores, busqueda en Google (o Bing, DuckDuckGo, Brave), atras,
adelante, recargar, recarga sin cache, inicio, detener e indicador HTTPS/HTTP.

**Marcadores**: guardar con la estrella o Ctrl+D, carpetas, barra de marcadores,
editor completo, eliminar.

**Historial**: SQLite, busqueda, borrar registros sueltos, borrar todo.

**Descargas**: gestionadas por Chromium; progreso, tamano, pausa, reanudar,
cancelar, abrir archivo y carpeta, carpeta configurable.

**Privacidad y seguridad**: bloqueador de anuncios y rastreadores con lista local,
cabecera DNT, politicas de cookies (todas, terceros, ninguna), gestor de cookies,
modo incognito con perfil sin disco, administrador de permisos por sitio
(microfono, camara, ubicacion, notificaciones, portapapeles, pantalla),
validacion HTTPS del motor y opcion explicita de aceptar certificados no validos.

**Productividad**: zoom por pestana (Ctrl+= / Ctrl+- / Ctrl+0), pantalla completa,
imprimir, relleno de contrasenas guardadas en la pagina activa, administrador de
contrasenas cifrado con DPAPI.

**Pagina de inicio**: logotipo, buscador central, reloj y fecha, accesos directos
configurables (Google, YouTube, Gmail, WhatsApp Web, Facebook, Microsoft 365),
marcadores y sitios recientes.

**Configuracion**: buscador, pagina de inicio, tema claro/oscuro, carpeta de
descargas, privacidad, bloqueador, cookies, tamano de fuente, zoom, idioma de las
paginas, restauracion de sesion.

## 7. Atajos de teclado

| Atajo | Accion |
| --- | --- |
| Ctrl+T / Ctrl+W | Nueva pestana / cerrar pestana |
| Ctrl+Shift+T | Reabrir pestana cerrada |
| Ctrl+Shift+N | Pestana incognito |
| Ctrl+L / Alt+D | Barra de direcciones |
| Ctrl+D | Marcar pagina |
| Ctrl+H / Ctrl+J | Historial / descargas |
| Ctrl+Shift+O | Marcadores |
| Ctrl+Shift+P | Contrasenas |
| Ctrl+, | Configuracion |
| Ctrl+Tab / Ctrl+Shift+Tab | Siguiente / anterior pestana |
| Ctrl+1..8 / Ctrl+9 | Pestana N / ultima pestana |
| Ctrl+= / Ctrl+- / Ctrl+0 | Zoom |
| F5 / Ctrl+R / Esc | Recargar / detener |
| Alt+Izquierda / Alt+Derecha | Atras / adelante |
| F11 | Pantalla completa |
| Ctrl+P | Imprimir |

## 8. Estado de la compilacion

`python -m PyInstaller --noconfirm --clean tigo_business.spec` termino sin errores
y genero `dist\TigoBusiness\TigoBusiness.exe` con el motor Chromium y la pagina de
inicio incluidos.

En este equipo Windows bloqueo la ejecucion del `.EXE` por no estar firmado
(Smart App Control / WinError 4551). Para distribuirlo a clientes hay que firmar
el ejecutable con un certificado de firma de codigo; mientras no este firmado,
Windows puede pedir confirmacion o bloquearlo. La version ejecutada desde el
codigo fuente (`python main.py`) no tiene esa restriccion.

## 9. Notas y limites conocidos

- WhatsApp Web, Gmail y Facebook requieren iniciar sesion; el navegador guarda la
  sesion en el perfil, de modo que no hay que entrar cada vez.
- El modo incognito no escribe historial ni cookies en disco, pero la red y el
  proveedor de Internet siguen viendo el trafico, igual que en otros navegadores.
- Las contrasenas se cifran con DPAPI (solo la cuenta de Windows actual puede
  descifrarlas). El relleno automatico se aplica por accion del usuario desde el
  administrador de contrasenas.
- El bloqueador usa una lista local incluida; no descarga listas externas.
- La opcion de idioma cambia el idioma que se anuncia a los sitios web
  (`Accept-Language`); la interfaz esta en espanol.
