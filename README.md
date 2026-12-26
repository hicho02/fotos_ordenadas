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

## Publicar cambios

En el equipo del propietario, con Git, GitHub CLI autenticada y Python 3.13, abre `Publicar.cmd`. La opción **1** envía los cambios de los archivos conocidos del proyecto. La opción **2** también publica los cambios pendientes al iniciar y los siguientes tras 60 segundos sin editar, mientras la ventana siga abierta. Detén la sesión con Ctrl+C. No existe sincronización en segundo plano al cerrar la ventana.

Cada push a `main` inicia GitHub Actions: pruebas, compilación para Windows x64, prueba del ejecutable y publicación de una release `v1.0.N` con el ejecutable, el manual y `SHA256SUMS.txt`. Si las pruebas fallan, el código queda en GitHub pero no se publica el binario. Los números pueden saltar si falla una ejecución. GitHub genera los paquetes del código fuente automáticamente.

El sincronizador no añade archivos nuevos, fotos, registros, ejecutables ni cambios del flujo de Actions. No guardes credenciales en el código. Para incorporar módulos nuevos, revisa `.gitignore`, `FILES` en `sincronizar.py` y usa Git manualmente. El ejecutable local no se reemplaza al publicar: descarga el actualizado desde Releases.
