# Prueba la carga de trabajo del experimento

![PyTorch](https://img.shields.io/badge/PyTorch-CNN-EE4C2C?style=flat-square&logo=pytorch) ![ONNX](https://img.shields.io/badge/ONNX-Runtime%20Web-005CED?style=flat-square&logo=onnx) ![Fase](https://img.shields.io/badge/Fase-2%20%C2%B7%20Protocolos%20e%20IA-1f6feb?style=flat-square) ![Semana](https://img.shields.io/badge/Semana-5-1f6feb?style=flat-square)

En el TFG, cada *Worker* (tanto en Systemd como en K3s) ejecuta la inferencia de esta red neuronal convolucional mientras se miden el consumo de recursos, el *throughput* y el tiempo de recuperación. Aquí puedes probar el mismo modelo: dibuja un dígito del 0 al 9 y se clasifica directamente en tu navegador.

El modelo se ejecuta en tu propio navegador: no se envía nada a ningún servidor.

<iframe src="Setmana5-PyTorch/demo-web/index.html" title="Demo interactiva de la CNN" style="width: 100%; height: 900px; border: 0;" loading="lazy"></iframe>

<a href="Setmana5-PyTorch/demo-web/index.html" target="_blank">Abrir la demo a pantalla completa ↗</a>