# Orchestration Trade-offs in Edge Computing: systemd vs Kubernetes

![Podman](https://img.shields.io/badge/Podman-Rootless-892CA0?style=flat-square&logo=podman)
![Systemd](https://img.shields.io/badge/Systemd-Quadlets-darkgreen?style=flat-square&logo=linux)
![K3s](https://img.shields.io/badge/K3s-Kubernetes-FFC61C?style=flat-square&logo=k3s)
![Ansible](https://img.shields.io/badge/Ansible-IaC-EE0000?style=flat-square&logo=ansible)
![PyTorch](https://img.shields.io/badge/PyTorch-CNN-EE4C2C?style=flat-square&logo=pytorch)

Repositorio experimental del Trabajo de Fin de Grado de **XiaoLong Ji** (Grado en Ingeniería Informática, Escola Politècnica Superior, Universitat de Lleida), dirigido por **Oriol Agost Batalla** y **Jordi Mateo Fornés**.

Contiene todo el entorno de pruebas: la infraestructura como código, el código de inferencia, los scripts de *benchmarking*, los datos en bruto y el análisis de resultados.

* **Documentación web:** [xji650.github.io/tfg-systemd-kubernetes](https://xji650.github.io/tfg-systemd-kubernetes/)
* **Memoria del TFG:** repositorio [TFG-documentation](https://github.com/xji650/TFG-documentation)

## Objetivo

Los dispositivos Edge disponen de recursos muy limitados, y los orquestadores de contenedores reservan una parte de ellos de forma permanente. Este trabajo cuantifica el sobrecoste de **Kubernetes (K3s)** frente a una arquitectura nativa basada en **Systemd + Podman (Quadlets) + Ansible**, ejecutando la inferencia de una red neuronal convolucional (CNN) entrenada con MNIST en PyTorch.

Se evalúan tres aspectos:

* **Consumo de recursos** en reposo (RAM y CPU) y tiempo de despliegue.
* **Rendimiento de red** (*throughput*, latencia) con cuatro combinaciones de protocolo y serialización: HTTP-JSON, gRPC-Protobuf, ZeroMQ-Protobuf y ZeroMQ-MessagePack.
* **Resiliencia**: tiempo de recuperación (MTTR) tras eliminar abruptamente el contenedor (`podman kill`) o el Pod (`kubectl delete pod --force`).

## Resultados principales

Comparativa final con ZeroMQ-MessagePack (medias de 10 sesiones):

| Métrica | Systemd | K3s | Diferencia |
| --- | --- | --- | --- |
| RAM en reposo | 722,5 MB | 834,4 MB | +15 % con K3s |
| *Throughput* | 9.054 img/s | 6.269 img/s | −31 % con K3s |
| MTTR | 452 ms | 1.487 ms | ×3,3 con K3s |
| Despliegue | 218,7 s | 145,2 s | K3s más rápido |

*El MTTR de K3s excluye una sesión anómala, que se analiza por separado.* Análisis completo: [`comparative/05-conclusion-final.md`](comparative/05-conclusion-final.md).

**Conclusión:** Systemd es la opción más eficiente de las evaluadas para nodos Edge aislados con recursos limitados. K3s puede justificar su sobrecoste en flotas distribuidas que priorizan la gestión declarativa y centralizada.

## Estructura del repositorio

```text
├── orchestrate_benchmarks.sh   # Orquestador global: campaña completa Systemd → K3s
├── requirements.txt            # Dependencias de Python
├── systemd/                    # Arquitectura nativa (Podman + Quadlets + Ansible)
│   ├── 1-infrastructure/       #   Playbooks, plantillas Quadlet y script de benchmark
│   ├── 2-src-protocols/        #   Master y Worker para cada protocolo
│   └── 3-benchmarks-results/   #   Logs en bruto, CSV, tablas y gráficas
├── kubernetes/                 # Arquitectura distribuida (K3s)
│   ├── 1-infrastructure/       #   Playbooks, manifiesto (DaemonSet + NodePort) y script de benchmark
│   ├── 2-src-protocols/        #   Mismo código que systemd/ (solo cambia el puerto)
│   └── 3-benchmarks-results/
├── comparative/                # Comparativa final Systemd vs K3s
├── Setmana0-…/ … Setmana6-…/   # Guías conceptuales y de configuración
├── index.html, _sidebar.md     # Web de documentación (Docsify)
└── LICENSE
```

## Entorno experimental

* **Master:** WSL2 (Ubuntu 22.04) sobre un portátil Intel Core i9-14900HX. Entrena el modelo y lanza las pruebas.
* **Workers:** 2 máquinas virtuales VMware con Ubuntu 24.04, 2 vCPUs, 4 GB de RAM y 35 GB de disco.
* **Software:** Podman 4.9.3, Systemd 255, K3s v1.35.4+k3s1 (Flannel VXLAN), Ansible 2.17.

## Reproducir el experimento

1. Prepara los nodos siguiendo las guías `Setmana0` (máquinas virtuales y SSH) y `Setmana6` (clúster K3s).
2. Instala las dependencias en el Master:
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Ajusta las IP de los Workers en los `inventory.ini` y crea `group_vars/workers.yml` con la contraseña de `sudo` (excluido del repositorio):
   ```bash
   echo 'ansible_become_pass: "TU_CONTRASEÑA"' > systemd/1-infrastructure/group_vars/workers.yml
   cp systemd/1-infrastructure/group_vars/workers.yml kubernetes/1-infrastructure/group_vars/
   ```
4. Lanza la campaña completa:
   ```bash
   ./orchestrate_benchmarks.sh
   ```
   En cada iteración, el orquestador reinicia los nodos y espera su estabilización. Después, para cada protocolo, despliega desde cero, mide el consumo en reposo, inyecta fallos para medir el MTTR, ejecuta el cliente 2 veces (2.000 imágenes de MNIST por ejecución, 1.000 por Worker) y añade una fila al CSV. Al final regenera las gráficas de `comparative/`. Cada ejecución del orquestador hace 2 iteraciones por plataforma (`ITERACIONES_MAESTRAS`); los resultados de la memoria corresponden a 10 sesiones.

También se puede ejecutar cada plataforma por separado: ver [`systemd/`](systemd/readme.md) y [`kubernetes/`](kubernetes/readme.md).

## Versiones e historial

* **Etiqueta `v1.0-tfg`:** versión exacta del código con la que se obtuvieron los resultados de la memoria.
* **Rama `task-progress`** (etiqueta `v0.1-progress`): diario de progreso con las entregas intermedias. Sus cifras corresponden a versiones anteriores del experimento.

## Ver la documentación en local

```bash
npm i -g docsify-cli
docsify serve .
```

Se abre en <http://localhost:3000>.

## Licencia

* **Código y scripts** (Ansible, manifiestos, unidades de Systemd, scripts): [MIT](LICENSE)
* **Documentación** (archivos Markdown): [CC BY-SA 4.0](LICENSE)
