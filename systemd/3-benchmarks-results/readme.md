# Resultados del benchmark (Systemd)

![Python](https://img.shields.io/badge/Python-pandas%20%C2%B7%20matplotlib-3776AB?style=flat-square&logo=python) ![Sección](https://img.shields.io/badge/Secci%C3%B3n-Arquitectura%20Systemd-1f6feb?style=flat-square)

Esta carpeta contiene la infraestructura de datos y el análisis técnico consolidado de la comparativa de protocolos (HTTP, gRPC, ZeroMQ) realizada sobre el clúster Edge.

## Estructura del Directorio
* `raw_logs/`: Directorio raíz de los archivos `.log` crudos generados por el clúster durante los experimentos.
* `visualizations/`: Gráficas comparativas resultantes del análisis de rendimiento generadas por `generate_graphs.py`.
* `calculate_benchmarks_avg.py`: Script de procesamiento que calcula las medias históricas y genera el archivo de tablas `resultados-tablas.md`.
* `generate_graphs.py`: Script que genera las gráficas de rendimiento y son guardados en `visualizations/`.
* `resultados_globales.csv`: Dataset consolidado tras procesar los logs.
* `resultados-tablas.md`: Reporte generado por `calculate_benchmarks_avg.py` con las tablas de métricas en formato Markdown.
* `benchmarks-analisis.md`: Análisis por protocolo con los datos finales (media de 10 sesiones): metodología de medición, tabla consolidada y conclusiones.
* `readme.md`: Información general este directorio.



## Ejecución del Análisis
Para regenerar los resultados a partir de los logs crudos, ejecuta:
```bash
python3 calculate_benchmarks_avg.py
python3 generate_graphs.py
```
---

