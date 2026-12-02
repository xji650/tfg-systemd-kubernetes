# Arquitectura distribuida: Kubernetes (K3s)

![K3s](https://img.shields.io/badge/K3s-Lightweight%20Kubernetes-FFC61C?style=flat-square&logo=k3s)
![containerd](https://img.shields.io/badge/containerd-Runtime-575757?style=flat-square)
![Ansible](https://img.shields.io/badge/Ansible-IaC-EE0000?style=flat-square&logo=ansible)

Este directorio contiene la implementación de la **arquitectura distribuida** del TFG sobre **K3s**, la distribución ligera de Kubernetes. Se ejecuta exactamente el mismo código de inferencia que en la arquitectura nativa (`systemd/`); la única diferencia en el código es el puerto de destino (`30000`, el `NodePort` del clúster, en lugar de `8000`).

La comparativa final con Systemd está en [`comparative/`](../comparative/05-conclusion-final.md).

## Estructura del directorio

| Ruta | Contenido |
| --- | --- |
| `1-infrastructure/` | Playbooks de Ansible, manifiesto de Kubernetes y script de benchmarking ([detalle](1-infrastructure/readme.md)) |
| `2-src-protocols/` | Código del Master y del Worker para cada protocolo |
| `3-benchmarks-results/` | CSV de resultados, tablas y gráficas ([detalle](3-benchmarks-results/readme.md)) |
| `entrega-4.md` | Informe de seguimiento intermedio (histórico) |

## Infraestructura

* **Automatización:** Ansible (construcción de la imagen y distribución *Air-Gapped*).
* **Orquestador:** K3s (servidor en el nodo de control, agente en cada Worker).
* **Motor de contenedores:** `containerd`, integrado en K3s.
* **Red del clúster:** Flannel (CNI por defecto de K3s) con encapsulamiento VXLAN.
* **Nodos:** Workers virtualizados con Ubuntu 24.04, 2 vCPUs y 4 GB de RAM (con 2 GB, K3s fallaba por falta de memoria).

## Despliegue

El manifiesto `1-infrastructure/k8s-manifests/worker-app.yaml` define:

* Un **`DaemonSet`** `worker-mnist`, que ejecuta exactamente un Pod de inferencia en cada Worker (se excluyen los nodos de control mediante `nodeAffinity`). La imagen se carga localmente (`imagePullPolicy: Never`).
* Un **`Service` de tipo `NodePort`** que expone el puerto `8000` de los Pods en el puerto `30000` de cada nodo.

Si un Pod se elimina, el controlador del `DaemonSet` crea un Pod sustituto en el mismo nodo.

## Puertos

| Componente | Puerto | Protocolo | Uso |
| --- | --- | --- | --- |
| SSH | `22` | TCP | Distribución de la imagen y medición de recursos |
| K3s API | `6443` | TCP | Plano de control |
| Kubelet | `10250` | TCP | Métricas y logs de los nodos |
| NodePort | `30000` | TCP | Entrada del tráfico de inferencia desde el Master |

## Uso

Todos los comandos se ejecutan desde `1-infrastructure/`.

### 1. Requisitos previos

* Clúster K3s operativo (`kubectl get nodes` muestra los Workers en estado `Ready`).
* Claves SSH del Master copiadas a los Workers.
* Contraseña de `sudo` en `group_vars/workers.yml` (excluido del repositorio mediante `.gitignore`):

```bash
echo 'ansible_become_pass: "TU_CONTRASEÑA"' > group_vars/workers.yml
```

### 2. Despliegue manual de un protocolo

```bash
ansible-playbook -i inventory.ini clean.yml
ansible-playbook -i inventory.ini playbook.yml -e "experimento_path=../2-src-protocols/04-zeromq-messagepack"
kubectl get pods -l app=worker-mnist -o wide
```

El playbook construye la imagen en el Master, la empaqueta en un `.tar`, la importa en `containerd` de cada Worker (`k3s ctr images import`) y aplica el manifiesto con `kubectl apply`.

Después, desde el directorio del protocolo, se lanza el cliente de inferencia:

```bash
cd ../2-src-protocols/04-zeromq-messagepack
python3 master.py
```

### 3. Benchmark automatizado

```bash
chmod +x generate_benchmarks.sh
./generate_benchmarks.sh
```

Para cada protocolo, el script despliega desde cero, mide el consumo en reposo de cada Worker vía SSH, elimina el Pod de cada nodo (`kubectl delete pod --force --grace-period=0`) y mide el tiempo hasta que el Pod sustituto alcanza la condición `Ready` (MTTR). Después ejecuta el cliente 2 veces y añade una fila al CSV `3-benchmarks-results/resultados_globales.csv`.

La campaña completa (Systemd y K3s, con reinicio de los nodos entre sesiones) la orquesta `orchestrate_benchmarks.sh`, en la raíz del repositorio.

## Monitorización

```bash
kubectl get pods -l app=worker-mnist -w
kubectl logs -l app=worker-mnist -f
kubectl top nodes        # requiere metrics-server
```

## Referencias

* [K3s - Lightweight Kubernetes](https://docs.k3s.io/)
* [K3s - Basic Network Options](https://docs.k3s.io/networking/basic-network-options)
* [Kubernetes - DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/)
