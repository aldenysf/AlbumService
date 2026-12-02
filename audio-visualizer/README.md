# Audio Visualizer (WASAPI loopback)

Visualizador de audio en tiempo real para **Windows**. Captura lo que sale por tus altavoces/auriculares (incluido **Ableton Live**) mediante **WASAPI loopback**, calcula un FFT y dibuja un espectro reactivo con Pygame.

## Qué hace

1. **Captura** la salida del sistema (no el micrófono) eligiendo un dispositivo de salida WASAPI en modo loopback.
2. **Analiza** el audio con FFT → bandas de frecuencia + energía grave/medio/agudo.
3. **Dibuja** un visualizador de barras de espectro (fácil de extender con más estilos).

## Requisitos

- Windows 10/11 (WASAPI loopback)
- Python 3.10+
- Ableton (u otra app) reproduciendo por el mismo dispositivo de salida que vas a capturar

## Instalación

Abre **PowerShell** o **Terminal** en la carpeta del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> Si PowerShell bloquea la activación del venv:  
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## Cómo elegir el dispositivo loopback

Lista solo las salidas candidatas a loopback:

```powershell
python main.py --list-loopback
```

Verás algo como:

```text
 IDX  IN  OUT  LOOP  HOSTAPI / NOMBRE
------------------------------------------------
  12   0    2   yes  Windows WASAPI / Speakers (Realtek...)
  14   0    2   yes  Windows WASAPI / Headphones (USB Audio)
```

Elige el **mismo dispositivo de salida** por el que está sonando Ableton (columna `OUT` > 0 y `LOOP = yes`).

Arranca con el índice o parte del nombre:

```powershell
python main.py --device 12
python main.py --device Speakers
```

Sin `--device`, se usa la salida WASAPI por defecto del sistema.

## Cómo apuntarlo a la salida de Ableton

1. En Windows: **Configuración → Sistema → Sonido** y anota el dispositivo de salida activo (o el que usa Ableton).
2. En Ableton: **Preferences → Audio → Audio Output Device** → elige ese mismo dispositivo (ASIO o el driver que uses).
3. En este visualizador: `python main.py --list-loopback` y selecciona **esa misma salida** con `--device`.

Notas útiles:

- Con drivers **ASIO exclusivos**, Windows a veces no puede hacer loopback de esa salida. En ese caso:
  - Opción A: en Ableton usa el driver **MME/DirectSound/WASAPI** hacia Speakers/Headphones, o
  - Opción B: usa una herramienta tipo **VB-Audio Cable** / **VoiceMeeter**: Ableton sale al cable virtual y el visualizador captura ese dispositivo en loopback (o como entrada).
- Baja un poco el buffer de audio en Ableton si notas mucha latencia visual; el visualizador usa bloques ~1024 muestras @ 44.1 kHz.

## Uso

```powershell
python main.py
python main.py --device Speakers --bands 96
python main.py --fullscreen
```

Controles:

- `Esc` / `Q` — salir
- `F` — pantallcompleta
- Redimensionar la ventana — el visual se adapta

## Estructura (para agregar más visuals)

```text
main.py                 # CLI
src/app.py              # bucle captura → FFT → draw
src/audio/capture.py    # WASAPI loopback (sounddevice)
src/audio/analyzer.py   # FFT + bandas
src/visuals/base.py     # interfaz Visual
src/visuals/spectrum.py # barras de espectro (v1)
```

Para un estilo nuevo: crea `src/visuals/mi_visual.py` heredando de `Visual`, impleménta `draw(...)` y regístralo en `src/visuals/__init__.py` dentro de `VISUALS`.

## Dependencias

- `sounddevice` — captura PortAudio + `WasapiSettings(loopback=True)`
- `numpy` — FFT
- `pygame` — render

## Solución rápida de problemas

| Problema | Qué probar |
|----------|------------|
| No se oye / barras en cero | Confirma que Ableton sale por el mismo device; prueba `--list-loopback` y otro índice |
| Error al abrir el stream | Cierra otras apps que bloqueen el dispositivo; evita ASIO exclusivo |
| `WasapiSettings` no existe | Actualiza: `pip install -U sounddevice` |
| Fuera de Windows | El modo loopback WASAPI no aplica; se puede probar con un micrófono/entrada normal |

## Licencia

Uso libre para proyectos personales y educativos.
