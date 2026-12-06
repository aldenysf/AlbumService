# Audio Visualizer (macOS)

Visualizador de audio en tiempo real para **Mac**. Captura lo que reproduce **Ableton Live** (u otra app) mediante un dispositivo de audio virtual (**BlackHole**), calcula un FFT y dibuja un espectro reactivo con Pygame.

> En macOS no existe un “loopback” nativo como WASAPI en Windows. La forma simple y fiable es instalar **BlackHole** y enrutar Ableton por un *Multi-Output Device*.

## Qué hace

1. **Captura** audio del sistema desde un dispositivo virtual (BlackHole).
2. **Analiza** el audio con FFT → bandas de frecuencia + energía grave/medio/agudo.
3. **Dibuja** un visualizador de barras de espectro (fácil de extender con más estilos).

## Requisitos

- macOS
- **Python 3.11, 3.12 o 3.13** (evita 3.14: rompe `pygame.font` en Mac)
- [BlackHole 2ch](https://existential.audio/blackhole/) (gratis) — o Loopback / similar
- Ableton Live

Si tienes Python 3.14 por defecto:

```bash
brew install python@3.12
rm -rf .venv
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Instalación de BlackHole

1. Descarga e instala **BlackHole 2ch** desde https://existential.audio/blackhole/
2. Abre **Configuración de Audio y MIDI** (`Audio MIDI Setup`).
3. Abajo a la izquierda: **+ → Crear dispositivo de salida múltiple**.
4. Marca:
   - tus **Altavoces / Auriculares** (para seguir oyendo), y
   - **BlackHole 2ch** (para que el visualizador capture).
5. (Opcional) clic derecho en ese dispositivo → **Usar este dispositivo para la salida de sonido**.

## Instalación de la app

En **Terminal**, dentro de la carpeta `audio-visualizer`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

O con el script:

```bash
chmod +x run.sh
./run.sh --list-system
```

## Cómo apuntarlo a Ableton

1. En Ableton: **Live → Settings → Audio** (o Preferences → Audio).
2. **Audio Output Device** → elige el **dispositivo de salida múltiple** que creaste (Altavoces + BlackHole).  
   Así oyes la música y al mismo tiempo llega a BlackHole.
3. Reproduce algo en Ableton.
4. En el visualizador, elige **BlackHole**:

```bash
python main.py --list-system
python main.py --device BlackHole
```

Sin `--device`, intenta usar BlackHole automáticamente si está instalado.

## Uso

```bash
python main.py
python main.py --device BlackHole --bands 96
python main.py --fullscreen
./run.sh --device "BlackHole 2ch"
```

Controles:

- `Esc` / `Q` — salir
- `F` — pantalla completa
- Redimensionar la ventana — el visual se adapta

## Estructura (para agregar más visuals)

```text
main.py                 # CLI
run.sh                  # launcher macOS/Linux
src/app.py              # bucle captura → FFT → draw
src/audio/capture.py    # Core Audio / BlackHole (sounddevice)
src/audio/analyzer.py   # FFT + bandas
src/visuals/base.py     # interfaz Visual
src/visuals/spectrum.py # barras de espectro (v1)
```

Para un estilo nuevo: crea `src/visuals/mi_visual.py` heredando de `Visual`, implementa `draw(...)` y regístralo en `src/visuals/__init__.py` dentro de `VISUALS`.

## Dependencias

- `sounddevice` — captura PortAudio / Core Audio
- `numpy` — FFT
- `pygame` — render

## Solución rápida de problemas

| Problema | Qué probar |
|----------|------------|
| No aparece BlackHole | Reinstala BlackHole y reinicia Terminal / el Mac |
| Oyes Ableton pero barras en cero | Ableton debe salir por el **Multi-Output** (no solo por Altavoces). El visualizador debe usar `--device BlackHole` |
| Escuchas doble o eco | En el Multi-Output, deja una sola casilla de “Drift Correction” según Apple; no dupliques rutas |
| `zsh: command not found: .run.ps1` | Estás en zsh de Mac: usa `./run.sh` o `python main.py`, no el `.ps1` de Windows |
| `font module not available` / circular import en `pygame.font` | Estás en Python 3.14. Usa 3.12: `brew install python@3.12`, borra `.venv` y vuelve a crear el entorno |
| Permiso de micrófono | macOS puede pedir acceso al micrófono/entrada la primera vez — acéptalo para Terminal o Python |

## Licencia

Uso libre para proyectos personales y educativos.
