# Semana 0: Arquitectura del entorno de pruebas

![VMware](https://img.shields.io/badge/VMware-Workstation-607078?style=flat-square&logo=vmware) ![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04-E95420?style=flat-square&logo=ubuntu) ![Podman](https://img.shields.io/badge/Podman-Rootless-892CA0?style=flat-square&logo=podman) ![Fase](https://img.shields.io/badge/Fase-0%20%C2%B7%20Setup-1f6feb?style=flat-square) ![Semana](https://img.shields.io/badge/Semana-0-1f6feb?style=flat-square)

## Objetivo

Desplegar un clúster simulado de dos nodos *Worker* sobre un sistema anfitrión
Windows, que servirá de entorno de pruebas para comparar la orquestación de
contenedores con **Systemd** y con **Kubernetes (K3s)** en el Edge.

---

# 1. Aprovisionamiento de Nodos (Virtualización)

Para garantizar un entorno de red realista y soporte completo de
herramientas de control de tráfico (`tc`) y contenedores, se opta por
**virtualización pura**.

**Hipervisor:** VMware Workstation Player\
**Sistema Operativo:** Ubuntu Server 24.04 LTS (Sin GUI para
optimización de recursos)

### Recursos por Nodo

-   **vCPUs:** 2
-   **RAM:** 2 GB
-   **Almacenamiento:** 20 GB NVMe/SATA

> **Nota:** Esta fue la configuración inicial. Para las mediciones finales
> (Systemd y K3s) los nodos se ampliaron a **4 GB de RAM y 35 GB de disco**,
> porque K3s fallaba por falta de memoria (OOM) con 2 GB.

-   **Networking:** Configuración en modo **Bridged (Adaptador Puente)**
    vinculado a la interfaz Wi‑Fi activa del anfitrión, permitiendo
    direccionamiento L2/L3 independiente.

---

# 2. Configuración de Identidad y Red

Se establecen identidades únicas para evitar colisiones en el clúster.

## 2.1 Direccionamiento Estático

> **Nota:** Esta fue la configuración inicial. Con IP estática, los nodos perdían la conexión al cambiar de red de trabajo, así que en la configuración final obtienen la IP por **DHCP** mediante Netplan (`dhcp4: true`), tal como recoge la memoria.

Configuración realizada en:

    /etc/netplan/00-installer-config.yaml

**Nodo A (worker 1)**

    IP: 192.168.98.143/24
    Gateway: 192.168.1.1

**Nodo B (worker 2)**

    IP: 192.168.98.144/24
    Gateway: 192.168.1.1

---

## 2.2 Resolución Local de Nombres (en Nodo A y Nodo B)

Modificar el archivo:

    /etc/hosts

Contenido:

    127.0.0.1 localhost
    192.168.98.143 nodo-a
    192.168.98.144 nodo-b

Esto permite comunicación por **hostname** dentro del clúster.

---

## 2.3 Unicidad del Clon (Machine-ID)

Si se realiza un **Full Clone**, es obligatorio regenerar el
identificador único del sistema en el **Nodo B**.

    sudo truncate -s 0 /etc/machine-id
    sudo rm /var/lib/dbus/machine-id
    sudo ln -s /etc/machine-id /var/lib/dbus/machine-id
    sudo reboot

---

# 3. Herramientas de Ingeniería

## 3.1 Gestión de Contenedores y Versiones

Instalación de las herramientas base para ejecutar contenedores en los nodos.

    sudo apt update
    sudo apt install -y git podman

### Verificación

    podman run hello-world

Esto confirma:

-   Aislamiento de **namespaces**
-   Conectividad de red
-   Funcionamiento del runtime de contenedores

---

## 3.2 Automatización SSH (Passwordless)

Configuración de acceso SSH mediante **intercambio de claves RSA** para permitir orquestación remota entre nodos.

### Generación de claves en Nodo A (y Nodo B)

    ssh-keygen -t rsa -b 4096 -N "" -f ~/.ssh/id_rsa

### En nodo A

#### 1. Copiar la clave pública al Nodo B

    ssh-copy-id littledragon@192.168.98.144

#### 2. Validación en Nodo A

    ssh nodo-b

### En nodo B

#### 1. Copiar la clave pública al Nodo A

    ssh-copy-id littledragon@192.168.98.143

#### 2 Validación en Nodo B

    ssh nodo-a

Debe acceder **sin solicitar credenciales**.

---
