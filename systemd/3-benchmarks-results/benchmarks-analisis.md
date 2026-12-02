# Análisis de resultados por protocolo (Systemd)

![Python](https://img.shields.io/badge/Python-pandas%20%C2%B7%20matplotlib-3776AB?style=flat-square&logo=python) ![Sección](https://img.shields.io/badge/Secci%C3%B3n-Arquitectura%20Systemd-1f6feb?style=flat-square)

> **Datos:** Todas las cifras son la media de las **10 sesiones** registradas en `resultados_globales.csv` (en cada sesión, el cliente `master.py` se ejecuta 2 veces y envía 2.000 imágenes de MNIST, 1.000 por Worker). Coinciden con la tabla de resultados por protocolo de la memoria del TFG.

Este documento resume la evaluación de los cuatro protocolos de comunicación sobre la plataforma nativa (Systemd + Podman rootless + Quadlets).

## 1. Metodología de medición

Se combinan dos niveles de medición:

* **Reposo (nivel de nodo):** antes de inyectar carga, el script `generate_benchmarks.sh` lee por SSH la RAM usada del nodo completo (`free -m`) y la CPU (`vmstat`). Esto refleja el coste de la plataforma (sistema operativo + Podman + servicio).
* **Estrés (nivel de proceso):** durante la inferencia, cada Worker mide su propio proceso con `psutil.Process(os.getpid())` y devuelve RAM máxima, CPU y $T_{proc}$ al Master.

Por eso la RAM en reposo (~720 MB, nodo completo) es mayor que la RAM máxima bajo estrés (~280–330 MB, solo el proceso Worker): no son la misma medida.

### 1.1. Notas para interpretar las métricas

* **CPU (>100 %):** `psutil` suma la utilización de todos los núcleos que usa el proceso. Con 2 vCPU por Worker, valores cercanos al 200 % indican que el proceso aprovecha ambos núcleos.
* **MTTR:** tiempo desde que se fuerza la caída del servicio hasta que Systemd lo vuelve a tener activo (`RestartSec=0`). La media es de unos 450–465 ms según el protocolo, sin valores atípicos.

## 2. Tabla consolidada

| Protocolo | T. Total (s) | Throughput (img/s) | Éxito | RTT (ms) | $T_{proc}$ (ms) | RAM máx. (MB) | CPU (%) | Payload (MB) | MTTR (ms) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HTTP/JSON | 0,82 | 2.451,78 | 100 % | 429,27 | 415,03 | 328,96 | 141,17 | 15,59 | 464,9 |
| gRPC/Protobuf | 0,23 | 8.594,21 | 100 % | 223,89 | 200,66 | 309,52 | 196,66 | 2,99 | 456,0 |
| ZeroMQ/Protobuf | 0,22 | 9.092,66 | 100 % | 216,63 | 202,14 | 277,22 | 195,47 | 2,99 | 452,1 |
| ZeroMQ/MessagePack | 0,22 | 9.053,76 | 100 % | 215,61 | 199,55 | 284,26 | 196,59 | 2,99 | 452,1 |

El payload es el tamaño de cada envío de 1.000 imágenes a un Worker.

## 3. Baseline: HTTP/JSON

* **Penalización de red:** al convertir los tensores a listas de texto, cada envío ocupa **15,59 MB**, unas 5 veces más que con los formatos binarios (2,99 MB).
* **Coste de procesamiento:** el $T_{proc}$ del Worker sube a **415 ms**, aproximadamente el doble que en el resto de configuraciones, por el *parsing* del JSON.
* **Resultado:** es la configuración más lenta (**~2.452 img/s**).

## 4. gRPC + Protobuf

* El paso a serialización binaria reduce el payload a **2,99 MB** y el $T_{proc}$ a **~201 ms**.
* El throughput sube a **~8.594 img/s**, unas 3,5 veces el de HTTP/JSON.
* Es la opción binaria con más RAM bajo estrés (**309,52 MB**).

## 5. ZeroMQ + Protobuf

* Se mantiene Protobuf pero se sustituye HTTP/2 por sockets ZeroMQ sobre TCP, sin broker intermedio.
* Obtiene el throughput más alto (**~9.093 img/s**), el RTT baja a **216,63 ms** y la RAM bajo estrés a **277,22 MB**, la más baja de las cuatro.

## 6. ZeroMQ + MessagePack

* Sustituye los contratos `.proto` por MessagePack, un formato binario sin esquema que trabaja directamente con estructuras de Python.
* Rendimiento prácticamente igual que ZeroMQ + Protobuf (**9.054 frente a 9.093 img/s**, un 0,4 % menos), con el RTT y el $T_{proc}$ más bajos (**215,61 ms** y **199,55 ms**).
* RAM bajo estrés de **284,26 MB**, en la misma franja que ZeroMQ + Protobuf.

## 7. Análisis visual

### 7.1. Throughput por protocolo

![Gráfica de Throughput](./visualizations/graph_1_throughput.png)

> **Observación:** el salto principal se produce al pasar de texto (JSON) a formatos binarios. Entre las tres opciones binarias, las dos variantes de ZeroMQ superan a gRPC.

### 7.2. Consumo de memoria: reposo vs. estrés

![Gráfica de Consumo RAM](./visualizations/graph_2_ram_footprint.png)

> **Observación:** la RAM en reposo (nodo completo) es estable entre protocolos (~720–730 MB). Bajo estrés, el proceso Worker consume entre 277 y 329 MB; las variantes de ZeroMQ son las más ligeras.

### 7.3. Matriz de trade-off (latencia vs. rendimiento)

![Gráfica de Trade-off](./visualizations/graph_3_scatter_tradeoff.png)

> **Observación:** el cuadrante de alto throughput y baja latencia lo ocupan las configuraciones con ZeroMQ.

## 8. Conclusión

1. **La serialización binaria marca la diferencia:** pasar de JSON a un formato binario reduce el payload de 15,59 a 2,99 MB y multiplica el throughput por ~3,5–3,7.
2. **ZeroMQ mejora a gRPC:** al eliminar la capa HTTP/2, ambas variantes de ZeroMQ consiguen más throughput, menos RTT y menos RAM que gRPC.
3. **Elección para la comparativa final:** ZeroMQ + MessagePack queda prácticamente empatado con ZeroMQ + Protobuf en rendimiento, pero no necesita compilar archivos `.proto`. Por esa simplicidad operativa se elige como protocolo para la comparativa Systemd vs K3s.
