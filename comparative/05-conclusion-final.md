# Comparativa final: Systemd vs Kubernetes (K3s)

![Systemd](https://img.shields.io/badge/Systemd-Quadlets-darkgreen?style=flat-square&logo=linux) ![K3s](https://img.shields.io/badge/K3s-Kubernetes-FFC61C?style=flat-square&logo=k3s) ![ZeroMQ](https://img.shields.io/badge/ZeroMQ-MessagePack-DF0000?style=flat-square&logo=zeromq) ![Sección](https://img.shields.io/badge/Secci%C3%B3n-Comparativa%20final-1f6feb?style=flat-square)

Este documento resume la comparativa final del proyecto entre la arquitectura nativa basada en **Systemd + Podman (Quadlets)** y el orquestador **Kubernetes en su distribución ligera K3s**. Ambas plataformas se evaluaron con el mismo código de inferencia (CNN entrenada con MNIST en PyTorch) y con el protocolo seleccionado en la fase anterior: **ZeroMQ con serialización MessagePack**.

> Las cifras de este documento corresponden a los datos finales (`resultados_systemd.csv` y `resultados_k3s.csv`) y coinciden con las presentadas en la memoria del TFG.

## Configuración experimental

* **Hardware:** nodos *Worker* virtualizados (VMware) con Ubuntu 24.04, 2 vCPUs, 4 GB de RAM y 35 GB de disco, idénticos para ambas plataformas.
* **Sesiones:** 10 sesiones de benchmark independientes por plataforma. En cada sesión se despliega la infraestructura desde cero, se mide el consumo en reposo, se inyecta un fallo en cada nodo y se lanza el cliente de inferencia 2 veces; en cada ejecución, el Master envía las 2.000 primeras imágenes del conjunto de test de MNIST (1.000 a cada Worker). Cada fila del CSV es la media de una sesión, y el MTTR de la sesión es la media de los dos nodos.
* **Entre sesiones:** reinicio de las máquinas virtuales y pausa de 120 s.

## Resumen de resultados

| Métrica | Systemd (nativo) | Kubernetes (K3s) |
| --- | --- | --- |
| Tiempo de despliegue (`T_deploy`) | 218,67 s | 145,16 s |
| Tiempo de recuperación (MTTR) | 452,09 ms | 1.487,28 ms |
| CPU en reposo | < 0,1 % | 0,80 % |
| RAM en reposo | 722,50 MB | 834,40 MB |
| Throughput de inyección | 9.053,76 img/s | 6.269,21 img/s |

*Medias sobre 10 sesiones. El MTTR de K3s se calcula sobre las 9 sesiones normales (ver apartado 2.1).*

## 1. Sobrecoste estructural (RAM en reposo)

![Consumo de RAM en reposo](./visualizations_final/1_overhead_ram.png)

Systemd presenta un consumo medio en reposo de **722 MB**, y K3s lo eleva a **834 MB**: unos **112 MB adicionales (+15 %)**.

En el entorno nativo, los contenedores se ejecutan con Podman bajo la supervisión de Systemd. K3s, en cambio, necesita mantener activos componentes adicionales para gestionar los contenedores y la red del clúster, como el agente K3s, `containerd` y Flannel. En dispositivos perimetrales con poca memoria, este consumo reduce el margen disponible para las cargas de Inteligencia Artificial.

## 2. Ingeniería del caos y resiliencia (MTTR)

Se eliminó abruptamente la unidad de ejecución en cada plataforma (`podman kill` en Systemd y `kubectl delete pod --force --grace-period=0` en K3s) y se midió el tiempo hasta la recuperación.

![Resiliencia MTTR](./visualizations_final/2_mttr_resiliencia.png)

| Estadístico | Systemd (n = 10) | K3s (n = 9) |
| --- | --- | --- |
| Media | 452,09 ms | 1.487,28 ms |
| Mediana | 454,76 ms | 1.369,67 ms |
| Mínimo | 403,15 ms | 973,70 ms |
| Máximo | 509,38 ms | 2.170,28 ms |
| Desviación estándar | ±45,38 ms | ±405,20 ms |

K3s tarda de media unas **3,3 veces más** en recuperarse. En Systemd, el reinicio se resuelve localmente en el mismo nodo: la unidad generada por Quadlet supervisa el contenedor y lo reinicia sin coordinación distribuida. En K3s, el controlador `DaemonSet` detecta la desaparición del Pod y crea uno nuevo, que el Kubelet, el motor de contenedores y la red CNI deben preparar antes de que alcance la condición `Ready`.

**Consideraciones sobre la medida:**

* Los criterios de recuperación no son idénticos. En Systemd se considera recuperado cuando `worker.service` vuelve a estar `active`, y en K3s cuando el Pod sustituto alcanza la condición `Ready`. Ninguno de los dos garantiza por sí solo que el *Worker* ya esté procesando inferencias.
* El sondeo incorpora una pausa de 0,05 s en Systemd y de 0,1 s en K3s, y el cronómetro se ejecuta en nodos distintos (el *Worker* en Systemd y el nodo que consulta la API en K3s).

### 2.1. Tratamiento de valores atípicos

En una de las sesiones de K3s con ZeroMQ-MessagePack, el Pod de `node-b` tardó **521.321 ms** (unos 8,7 minutos) en alcanzar la condición `Ready`, mientras que el de `node-a` se recuperó en 1.580 ms. Como el MTTR de cada sesión es la media de los dos nodos, el valor registrado para esa sesión es de **261.450 ms**. No se ha podido determinar la causa con certeza; una posible hipótesis, no verificada, es un bloqueo temporal en la gestión de la IP virtual por parte de Flannel.

Este valor **no se ha eliminado ni sustituido**. Se excluye del cálculo de los estadísticos anteriores para caracterizar el comportamiento habitual del orquestador, y se analiza por separado (valores por sesión):

| Métrica | Systemd (n = 10) | K3s (n = 10) |
| --- | --- | --- |
| Media | 452,09 ms | ≈ 27.483,61 ms |
| Mínimo | 403,15 ms | 973,70 ms |
| Máximo | 509,38 ms | 261.450 ms |

En el conjunto de datos de K3s aparece también un segundo valor atípico de características similares (253.320 ms de media de la sesión, también por `node-b`) con el protocolo gRPC-Protobuf, que no afecta a esta comparativa porque se basa únicamente en ZeroMQ-MessagePack. El script `generar_comparativa.py` excluye del cálculo del MTTR cualquier valor superior a 10.000 ms.

## 3. Penalización de la red virtual (throughput)

![Penalización de red](./visualizations_final/3_throughput_comparativa.png)

Con el mismo código fuente, Systemd alcanza **~9.054 img/s** y K3s **~6.269 img/s**, un **31 % menos**.

Esta diferencia es compatible con el sobrecoste de la pila de red de K3s, que en la configuración evaluada incluye Flannel con encapsulamiento VXLAN y el enrutamiento mediante `NodePort`. En Systemd, los contenedores usan una red local de tipo puente (*bridge*) de Podman. Las pruebas realizadas no permiten aislar la contribución individual de cada uno de estos componentes.

## 4. Conclusiones

En la configuración evaluada, llevar Kubernetes al Edge tiene un coste medible: un 15 % más de memoria en reposo, una recuperación unas 3,3 veces más lenta según el criterio de cada plataforma y un throughput un 31 % inferior. En cambio, K3s se desplegó más rápido (145 s frente a 219 s).

* **Systemd** es la opción más eficiente de las evaluadas para nodos Edge aislados con recursos limitados, donde el rendimiento y la latencia son críticos. A cambio, carece de escalado horizontal, balanceo de carga integrado y gestión declarativa nativa, y necesita herramientas externas como Ansible para coordinar varios nodos.
* **Kubernetes (K3s)** puede justificar su sobrecoste en flotas de dispositivos distribuidos, donde prima la gestión declarativa y centralizada, el despliegue dinámico y la recreación automática de Pods ante fallos.

## Limitaciones

* Las pruebas se realizaron en máquinas virtuales x86_64, no en hardware ARM real (por ejemplo, Raspberry Pi).
* La red es una LAN ideal; no se han evaluado pérdidas de paquetes ni *jitter*.
* El modelo de IA (CNN sobre MNIST) es ligero; modelos mayores tendrían un consumo de memoria muy superior.
* No se monitorizó la temperatura ni el *throttling* de la CPU, por lo que no se puede confirmar el efecto de las pausas de enfriamiento.

Para el análisis completo, consulta la memoria del TFG.