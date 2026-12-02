# Arquitectura nativa: Systemd + Podman (Quadlets)

![Podman](https://img.shields.io/badge/Podman-Rootless-892CA0?style=flat-square&logo=podman) ![Systemd](https://img.shields.io/badge/Systemd-Quadlets-darkgreen?style=flat-square&logo=linux) ![Ansible](https://img.shields.io/badge/Ansible-IaC-EE0000?style=flat-square&logo=ansible) ![Sección](https://img.shields.io/badge/Secci%C3%B3n-Arquitectura%20Systemd-1f6feb?style=flat-square)

Este directorio contiene la implementación de la **arquitectura nativa** del TFG: los contenedores se ejecutan con **Podman** en modo *rootless*, su ciclo de vida lo supervisa **Systemd** mediante **Quadlets**, y **Ansible** automatiza el despliegue en los nodos *Worker*.

Sobre esta arquitectura se evaluaron los cuatro protocolos de comunicación (HTTP-JSON, gRPC-Protobuf, ZeroMQ-Protobuf y ZeroMQ-MessagePack) ejecutando la inferencia de una CNN entrenada con MNIST en PyTorch. La comparativa final con Kubernetes (K3s) está en [`comparative/`](../comparative/05-conclusion-final.md).

## Estructura del directorio

| Ruta | Contenido |
| --- | --- |
| `1-infrastructure/` | Playbooks de Ansible, plantillas Quadlet y script de benchmarking ([detalle](1-infrastructure/readme.md)) |
| `2-src-protocols/` | Código del Master y del Worker para cada protocolo |
| `3-benchmarks-results/` | CSV de resultados, tablas y gráficas ([detalle](3-benchmarks-results/readme.md)) |
| `entrega-3.md` | Informe de seguimiento intermedio (histórico) |

## Infraestructura

* **Automatización:** Ansible (despliegue sin agentes vía SSH).
* **Contenedores:** Podman en modo *rootless*, sin dimonio central.
* **Supervisión:** Systemd en sesión de usuario, con *linger* activado (`loginctl enable-linger`) para que los servicios sigan activos tras cerrar la sesión SSH.
* **Dataset:** MNIST (TensorFlow Datasets). El Master entrena el modelo y distribuye el modelo y las imágenes a los Workers.
* **Nodos:** Workers virtualizados con Ubuntu 24.04, 2 vCPUs y 4 GB de RAM (configuración final usada en las mediciones).

## Arquitectura de resiliencia

* **Quadlet declarativo:** el contenedor y la red se definen en `worker.container` y `red.network` (plantillas Jinja2 en `1-infrastructure/templates/`), que Systemd convierte en unidades `worker.service` y `red-network.service`.
* **Política de reinicio:** `Restart=always` con `RestartSec=0`, es decir, reinicio inmediato del contenedor si falla.
* **Red:** red local de tipo puente (*bridge*) `red-interna`; el Worker publica el puerto `8000` en el host.

## Puertos

| Componente | Puerto | Protocolo | Uso |
| --- | --- | --- | --- |
| SSH | `22` | TCP | Despliegue con Ansible y medición de recursos |
| Worker | `8000` | TCP | Recepción del modelo y de las imágenes (HTTP, gRPC o ZeroMQ según el protocolo) |

## Uso

Todos los comandos se ejecutan desde `1-infrastructure/`.

### 1. Claves SSH

```bash
ssh-keygen -t rsa -b 4096
ssh-copy-id -i ~/.ssh/id_rsa.pub <usuario>@<ip-nodo>
```

### 2. Contraseña de `sudo` (solo la primera vez)

```bash
echo 'ansible_become_pass: "TU_CONTRASEÑA"' > group_vars/workers.yml
```

Este archivo está excluido del repositorio mediante `.gitignore`.

### 3. Despliegue manual de un protocolo

```bash
ansible-playbook -i inventory.ini clean.yml
ansible-playbook -i inventory.ini playbook.yml -e "experimento_path=../2-src-protocols/04-zeromq-messagepack"
```

Después, desde el directorio del protocolo, se lanza el cliente de inferencia:

```bash
cd ../2-src-protocols/04-zeromq-messagepack
python3 master.py
```

### 4. Benchmark automatizado

```bash
chmod +x generate_benchmarks.sh
./generate_benchmarks.sh
```

Para cada protocolo, el script despliega desde cero, mide el consumo en reposo, aplica `podman kill` en cada Worker para medir el tiempo de recuperación (MTTR), ejecuta el cliente 2 veces y añade una fila al CSV `3-benchmarks-results/resultados_globales.csv`.

La campaña completa (Systemd y K3s, con reinicio de los nodos entre sesiones) la orquesta `orchestrate_benchmarks.sh`, en la raíz del repositorio.

## Monitorización

```bash
systemctl --user status worker.service
journalctl --user -u worker.service -f
podman stats --no-stream
```

## Referencias

* [TensorFlow Datasets - MNIST](https://www.tensorflow.org/datasets/catalog/mnist)
* [Podman Quadlet (podman-systemd.unit)](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html)
* [Ansible - módulo systemd](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/systemd_module.html)
