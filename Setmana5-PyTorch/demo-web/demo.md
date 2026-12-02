# Prueba la carga de trabajo del experimento

En el TFG, cada *Worker* (tanto en Systemd como en K3s) ejecuta la inferencia de esta red neuronal convolucional mientras se miden el consumo de recursos, el *throughput* y el tiempo de recuperación. Aquí puedes probar el mismo modelo: dibuja un dígito del 0 al 9 y se clasifica directamente en tu navegador.

Dibuja un dígito del 0 al 9 en el recuadro negro. La red neuronal convolucional que usan los *Workers* del experimento lo clasifica directamente en tu navegador, sin enviar nada a ningún servidor.

<iframe src="Setmana5-PyTorch/demo-web/index.html" title="Demo interactiva de la CNN" style="width: 100%; height: 900px; border: 0;" loading="lazy"></iframe>

<a href="Setmana5-PyTorch/demo-web/index.html" target="_blank">Abrir la demo a pantalla completa ↗</a>