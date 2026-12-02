# Análisis de resultados por protocolo (K3s)

![Python](https://img.shields.io/badge/Python-pandas%20%C2%B7%20matplotlib-3776AB?style=flat-square&logo=python) ![Sección](https://img.shields.io/badge/Secci%C3%B3n-Arquitectura%20K3s-1f6feb?style=flat-square)

> **Datos:** Todas las cifras son la media de las **10 sesiones** registradas en `resultados_globales.csv` (en cada sesión, el cliente `master.py` se ejecuta 2 veces y envía 2.000 imágenes de MNIST, 1.000 por Worker). Coinciden con los datos usados en la memoria del TFG.

Este documento resume la evaluación de los cuatro protocolos de comunicación sobre **Kubernetes (K3s)**, desplegados como DaemonSet en los dos nodos Worker.

## 1. Metodología de medición

Se combinan dos niveles de medición:

* **Reposo (nivel de nodo):** antes de inyectar carga, `generate_benchmarks.sh` traduce el nombre del nodo de K3s a su IP y lee por SSH la RAM usada del nodo completo (`free -m`) y la CPU (`vmstat`). Así se incluye el coste de los componentes de K3s (agente, containerd, Flannel), que no aparecería si se midiera solo el contenedor.
* **Estrés (nivel de proceso):** durante la inferencia, cada Worker mide su propio proceso con `psutil.Process(os.getpid())` y devuelve RAM máxima, CPU y $T_{proc}$ al Master.

Por eso la RAM en reposo (~820–840 MB, nodo completo) es mayor que la RAM máxima bajo estrés (~280–370 MB, solo el proceso Worker).

### 1.1. Notas para interpretar las métricas

* **CPU (>100 %):** `psutil` suma la utilización de todos los núcleos que usa el proceso. Con 2 vCPU por Worker, valores cercanos al 200 % indican que el proceso aprovecha ambos núcleos.
* **MTTR:** tiempo desde que se elimina el Pod a la fuerza (`kubectl delete pod --force`) hasta que el nuevo Pod está `Ready`. Sin valores atípicos, la media está entre **~1,49 y ~1,61 s** según el protocolo.
* **Valores atípicos de MTTR:** hay dos sesiones con valores extremos, ambas por el nodo `node-b`: una de **gRPC** (253.319,94 ms de media de sesión; node-b 504.536,31 ms) y una de **MessagePack** (261.450,57 ms; node-b 521.321,47 ms). Se excluyen las sesiones con MTTR > 10.000 ms. La causa no se ha determinado; un problema de red de Flannel es solo una hipótesis.

## 2. Tabla consolidada

| Protocolo | T. Total (s) | Throughput (img/s) | Éxito | RTT (ms) | $T_{proc}$ (ms) | RAM máx. (MB) | CPU (%) | Payload (MB) | MTTR sin atípicos (ms) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| HTTP/JSON | 1,02 | 2.015,11 | 100 % | 538,51 | 525,76 | 344,65 | 137,55 | 15,59 | 1.607,0 |
| gRPC/Protobuf | 0,34 | 6.356,45 | 100 % | 323,57 | 289,91 | 370,06 | 178,39 | 2,99 | 1.507,3 (9 ses.) |
| ZeroMQ/Protobuf | 0,32 | 6.660,90 | 100 % | 278,48 | 216,09 | 284,07 | 190,24 | 2,99 | 1.604,9 |
| ZeroMQ/MessagePack | 0,34 | 6.269,21 | 100 % | 284,99 | 205,62 | 280,90 | 193,83 | 2,99 | 1.487,3 (9 ses.) |

El payload es el tamaño de cada envío de 1.000 imágenes a un Worker.

## 3. Baseline: HTTP/JSON

* Cada envío ocupa **15,59 MB** al convertir los tensores a texto.
* El RTT supera el medio segundo (**538,51 ms**) y el $T_{proc}$ llega a **525,76 ms** por el *parsing* del JSON.
* Es la configuración más lenta (**~2.015 img/s**).

## 4. gRPC + Protobuf

* El payload baja a **2,99 MB** y el $T_{proc}$ a **289,91 ms**; el throughput sube a **~6.356 img/s**, unas 3 veces el de HTTP/JSON.
* Es la opción con más RAM bajo estrés (**370,06 MB**), incluso por encima de HTTP/JSON.

## 5. ZeroMQ + Protobuf

* Sustituye HTTP/2 por sockets ZeroMQ sobre TCP.
* Obtiene el throughput más alto en K3s (**~6.661 img/s**) y el RTT más bajo (**278,48 ms**).

## 6. ZeroMQ + MessagePack

* Sustituye los contratos `.proto` por MessagePack, sin esquema.
* Tiene el $T_{proc}$ más bajo (**205,62 ms**) y la menor RAM bajo estrés (**280,90 MB**).
* Su throughput (**~6.269 img/s**) es un 6 % inferior al de ZeroMQ + Protobuf y similar al de gRPC.

## 7. Análisis visual

### 7.1. Throughput por protocolo

![Gráfica de Throughput](./visualizations/graph_1_throughput.png)

> **Observación:** el salto principal se produce al pasar de JSON a formatos binarios (unas 3 veces más throughput). El máximo lo alcanza ZeroMQ + Protobuf.

### 7.2. Consumo de memoria: reposo vs. estrés

![Gráfica de Consumo RAM](./visualizations/graph_2_ram_footprint.png)

> **Observación:** la RAM en reposo refleja el coste fijo del nodo con K3s (~820–840 MB), independiente del protocolo. Bajo estrés, las dos variantes de ZeroMQ son las más ligeras (~281–284 MB) y gRPC la más pesada (~370 MB).

### 7.3. Matriz de trade-off (latencia vs. rendimiento)

![Gráfica de Trade-off](./visualizations/graph_3_scatter_tradeoff.png)

> **Observación:** las configuraciones con ZeroMQ ocupan la zona de mayor throughput y menor latencia; HTTP/JSON queda aislado en la de peor rendimiento.

## 8. Conclusión

1. **La serialización binaria marca la diferencia:** el payload baja de ~15,6 a ~3 MB y el throughput se multiplica por ~3.
2. **Coste fijo de K3s:** el nodo con K3s consume en reposo ~820–840 MB de RAM frente a ~720–730 MB con Systemd. En nodos de 4 GB este margen importa; con 2 GB los Workers de K3s se quedaron sin memoria (OOM) y hubo que ampliarlos.
3. **Rendimiento frente a mantenibilidad:** ZeroMQ + Protobuf da el máximo throughput, pero ZeroMQ + MessagePack ofrece el menor $T_{proc}$ y la menor RAM bajo estrés sin necesidad de compilar `.proto`. Es el protocolo elegido para la comparativa final Systemd vs K3s (ver `comparative/05-conclusion-final.md`).
