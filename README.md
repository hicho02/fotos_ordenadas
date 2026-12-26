# Fotos en orden

Organiza fotos y videos por fecha en tu equipo, sin enviarlos a la nube.

[**Descargar para Windows x64**](https://github.com/hicho02/fotos_ordenadas/releases/latest/download/FotosEnOrden.exe) · [Versiones](https://github.com/hicho02/fotos_ordenadas/releases) · [Manual](LEEME.txt) · [Compilaciones](https://github.com/hicho02/fotos_ordenadas/actions)

## Primeros pasos

1. Guarda una copia de seguridad. En Windows abre `FotosEnOrden.exe`; no requiere Python.
2. Elige origen y destino. **Usar origen** permite reclasificar una biblioteca en la misma carpeta.
3. Elige **Solo metadatos** o permite que el programa use la fecha del nombre cuando falten metadatos.
4. Analiza y compara la distribución por mes, trimestre, cuatrimestre, semestre o año. Los archivos sin fecha se agrupan en `Otros`.
5. Revisa los movimientos y confirma. La aplicación mueve originales, no sobrescribe archivos y genera un registro CSV local.

```text
Fotos organizadas/
├── 2025/
│   ├── 01 Enero-Abril/
│   ├── 02 Mayo-Agosto/
│   └── 03 Septiembre-Diciembre/
└── Otros/
```

Compatible con JPEG, HEIC, PNG, WebP, TIFF, MOV, MP4 y otros formatos. Análisis paralelo, movimiento directo en el mismo volumen y copia verificada con SHA-256 entre volúmenes.

## Ejecutar desde el código fuente

Python 3.13 con Tkinter. Desde un entorno virtual activado en Windows, macOS o Linux:

```sh
python -m pip install -r requirements.txt
python prueba.py
python fotos.py
```
