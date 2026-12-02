# Flujo de despliegue (Systemd)

![Diagrama](https://img.shields.io/badge/Diagrama-Mermaid-FF3670?style=flat-square&logo=mermaid) ![Ansible](https://img.shields.io/badge/Ansible-IaC-EE0000?style=flat-square&logo=ansible) ![Sección](https://img.shields.io/badge/Secci%C3%B3n-Arquitectura%20Systemd-1f6feb?style=flat-square)

Diagrama del despliegue automatizado con Ansible: desde la construcción de la imagen en el Master hasta el servicio en ejecución en cada *Worker* (Systemd).

``` mermaid
graph LR
    %% Clases de estilo para darle un toque profesional
    classDef master fill:#e3f2fd,stroke:#1565c0,stroke-width:2px;
    classDef worker fill:#f1f8e9,stroke:#2e7d32,stroke-width:2px;
    classDef files fill:#fff,stroke:#333,stroke-width:1px,stroke-dasharray: 4 4;

    subgraph Control_Node ["Màquina de Control (Master)"]
        Orchestrator[Orquestador Ansible]:::master
        ImageArtifact[tmp/worker-mnist.tar]:::files
    end

    subgraph Edge_Node ["Node Perimetral (Worker)"]
        SystemdEnv[Entorn Systemd<br>Linger + Directoris]:::worker
        Network[red.network]:::files
        Registry[(Registre Local Podman)]:::worker
        ContainerService((worker.service)):::worker
    end

    %% Fases consolidadas para evitar cruces
    Orchestrator -->|Fase 1: Persistència| SystemdEnv
    SystemdEnv -.->|Configura| Network

    Orchestrator -->|Fase 2: Construcció i Desa| ImageArtifact

    ImageArtifact -->|Fase 3: SCP i Càrrega| Registry

    Orchestrator -->|Fase 4: Desplegament i Recàrrega| ContainerService
    Network -.->|Requereix| ContainerService
    Registry -.->|Proveeix la imatge| ContainerService
```