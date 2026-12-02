# Protocolo 3: ZeroMQ + Protobuf (K3s)

![ZeroMQ](https://img.shields.io/badge/ZeroMQ-Protobuf-DF0000?style=flat-square&logo=zeromq) ![PyTorch](https://img.shields.io/badge/PyTorch-CNN-EE4C2C?style=flat-square&logo=pytorch) ![Sección](https://img.shields.io/badge/Secci%C3%B3n-Arquitectura%20K3s-1f6feb?style=flat-square)

Este directorio documenta la tercera versión de la comparativa de protocolos de red para arquitecturas distribuidas en entornos Edge Computing. Tras validar la eficiencia de la serialización binaria en la fase anterior, esta iteración abandona por completo el estándar HTTP (incluyendo HTTP/2 de gRPC) para operar directamente sobre la capa de transporte TCP mediante **ZeroMQ (ZMQ)**, logrando el máximo rendimiento y la menor latencia de red posible.

Esta arquitectura integra el ciclo de vida completo de un modelo de **Machine Learning (PyTorch)**, demostrando qué ocurre cuando se combinan protocolos de comunicación ultraligeros con cargas de trabajo de IA computacionalmente intensivas (*Compute Bound*).

## Diseño de la Arquitectura (Master-Worker)

El sistema implementa el patrón de mensajería síncrona Request-Reply (REQ-REP) de ZeroMQ, manteniendo el tipado estricto de los datos pero asumiendo el control total del enrutamiento a nivel de aplicación.

### 1. El Nodo Orquestador (Master)

El script central actúa como cliente de red puro, inyectando los datos directamente a través de sockets TCP mediante cuatro fases:

* **Fase 1: Entrenamiento y Artefactos (Offline):** El Master entrena la red neuronal CNN y exporta las métricas visuales (`loss-curve.png`, `matriz-confusion.png`) a la carpeta `assets/`, guardando los pesos en `best_model.pth`.
![Train loss curve](assets/loss-curve.png)
![Matriz de confusión](assets/matriz-confusion.png)

* **Fase 2: Distribución del Modelo (Upload ZMQ):** Instancia un `zmq.Context()` y utiliza sockets `zmq.REQ`. A diferencia de gRPC, aquí se utiliza un envío multiparte (`send_multipart`) empaquetando el identificador `b"UPLOAD"` junto con los bytes crudos del modelo para transferir el cerebro de la IA a los nodos a través del puerto externo `30000` del clúster K3s.

* **Fase 3: Serialización binaria:** Reutilizando el contrato Protobuf (`BatchRequest`), el Master transforma las matrices `float32` de NumPy en una cadena de bytes (`SerializeToString()`) antes de iniciar la transmisión.

* **Fase 4: Inferencia y Resiliencia TCP:** Se establecen túneles concurrentes con cada IP del clúster. Puesto que ZeroMQ no implementa *timeouts* por defecto, se inyecta la directiva `socket.setsockopt(zmq.RCVTIMEO, 300000)` para evitar cuelgues infinitos. Finalmente, se genera el mosaico visual cruzando las predicciones devueltas.
![Ejemplo de predicción](assets/ejemplos-predicciones-zmq.png)

### 2. El Contrato de Datos (Protobuf)

El intercambio de datos sigue regido por `mnist.proto`. Sin embargo, dado que operamos en ZeroMQ, no se utilizan directivas `service`. Solo definimos las estructuras de datos (mensajes), aislando la estructura del transporte.

* **Payload de Petición:** Transmisión pura mediante `bytes image_data`.
* **Payload de Respuesta:** Incluye telemetría y el vector con las predicciones de la IA (`repeated int32 predictions`).

### 3. Los Nodos Perimetrales (Workers en K3s)

Los dispositivos del clúster ejecutan Pods gestionados por Kubernetes (K3s), que mantienen un bucle de escucha asíncrono gestionado nativamente por `pyzmq`.

* **Socket Bind (REP) y Enrutamiento:** El servidor mapea un socket `zmq.REP` internamente al puerto `8000`. Kubernetes enruta el tráfico hacia estos Pods exponiendo el servicio al exterior a través de un `NodePort` en el puerto `30000`. Al recibir mensajes, lee el primer *frame* (`b"UPLOAD"` o `b"INFER"`) para enrutar la lógica internamente, eliminando el *overhead* de los servidores web tradicionales.

* **Carga Dinámica en RAM:** Si el comando es `UPLOAD`, el Worker reconstruye el objeto `ModelRequest`, guarda el binario `.pth` y lo inyecta en la estructura neuronal de PyTorch (`model.eval()`).

* **Deserialización y cálculo:** Al recibir el comando `INFER`, el Worker reconstruye el tensor desde los bytes recibidos y ejecuta la inferencia con `torch.no_grad()`. El buffer recibido se interpreta con `np.frombuffer(..., dtype=np.float32)`, que crea una vista sin copiar los datos; a continuación se hace una copia explícita (`.copy()`) para obtener un array modificable, y `torch.tensor()` vuelve a copiar los datos al crear el tensor. Por tanto, la implementación evita el *parsing* de texto, pero **no es *zero-copy***; aplicar técnicas *zero-copy* reales se plantea como trabajo futuro.

* **Telemetría Nativa:** Tras realizar la limpieza del buffer del procesador (`cpu_percent(interval=None)`), el Worker evalúa su consumo exacto de RAM y CPU y empaqueta la respuesta en la estructura `BatchResponse`.

## Protocolo: Desacoplamiento de Transporte y Serialización

Esta arquitectura demuestra un principio fundamental de ingeniería en sistemas distribuidos MLOps: **la separación de responsabilidades**.

* **Capa de Transporte (TCP Crudo / ZeroMQ):** Se encarga exclusivamente de mover los bytes con la latencia más baja posible, sin cabeceras HTTP y sin negociación de rutas.

* **Capa de Serialización (Protobuf):** Garantiza que ambos extremos hablen el mismo "idioma" binario, conservando el tipado fuerte sin requerir el pesado motor de red original de Google.

## Despliegue con Ansible y Kubernetes

Para la construcción de la imagen, la inyección de código se optimiza. Al no requerir el motor de red de gRPC, la imagen se compila, se distribuye y se inyecta dinámicamente en el clúster de K3s mediante manifiestos YAML.

```bash
# Desplegar inyectando la ruta de ZeroMQ + Protobuf
ansible-playbook -i inventory.ini playbook.yml -e "experimento_path=../2-src-protocols/03-zeromq-protobuf"
```

---

## Guía de Ejecución: Clúster Edge MNIST (ZMQ + Protobuf)

### 1. Preparación del Entorno (Master)

El nodo central requiere las librerías científicas, pyzmq y la generación del traductor binario a partir del `.proto`.

```bash
# 1. Instalar dependencias necesarias
pip install pyzmq protobuf numpy psutil torch torchvision matplotlib seaborn scikit-learn

# 2. Compilar el contrato de datos (Nota: Solo generamos _pb2.py, omitimos grpc_out)
python3 -m grpc_tools.protoc -I. --python_out=. mnist.proto
```

### 2. Despliegue de Infraestructura (Ansible)

Asegúrate de inyectar la variable de ruta para que Ansible tome los archivos de la carpeta correspondiente a esta implementación.

```bash
# 1. Limpieza de recursos previos del clúster K3s
ansible-playbook -i inventory.ini clean.yml

# 2. Compilar, distribuir e inyectar el código de ZeroMQ en Kubernetes
ansible-playbook -i inventory.ini playbook.yml -e "experimento_path=../2-src-protocols/03-zeromq-protobuf"
```

### 3. Verificación en el Clúster K3s

Para comprobar que los Pods de inferencia ZeroMQ están corriendo correctamente en Kubernetes y el socket está a la escucha, usa los comandos nativos desde tu nodo Master:

```bash
# Ver el estado de los Pods (deberían estar en estado 'Running' y 'Ready')
kubectl get pods -o wide

# Ver los logs en tiempo real de todos los workers a la vez
kubectl logs -l app=worker-mnist -f
```

### 4. Ejecución del Experimento (Master)

Con los Workers listos, ejecuta el archivo principal en la máquina de control para iniciar el entrenamiento, distribuir el modelo e inyectar los arrays a través del túnel TCP multiparte gestionado por el servicio NodePort.

```bash
python master.py
```