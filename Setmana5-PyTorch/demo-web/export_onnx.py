#!/usr/bin/env python3
"""Exporta el modelo CNN entrenado (best_model.pth) a ONNX para la demo web.

Uso:
    cd Setmana5-PyTorch/demo-web
    python3 export_onnx.py
    python3 export_onnx.py --pth ruta/a/best_model.pth

Genera model.onnx junto a este script; la página index.html lo ejecuta en el navegador.
"""
import argparse
import inspect
from pathlib import Path

import torch
import torch.nn as nn


# Misma arquitectura que master.py (sin Dropout)
class CNN(nn.Module):
    def __init__(self):
        super(CNN, self).__init__()
        self.conv1 = nn.Conv2d(1, 32, kernel_size=3, stride=1, padding=1)
        self.relu = nn.ReLU()
        self.pool = nn.MaxPool2d(kernel_size=2, stride=2)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, stride=1, padding=1)
        self.fc1 = nn.Linear(64 * 7 * 7, 128)
        self.fc2 = nn.Linear(128, 10)

    def forward(self, x):
        x = self.pool(self.relu(self.conv1(x)))
        x = self.pool(self.relu(self.conv2(x)))
        x = x.reshape(-1, 64 * 7 * 7)
        x = self.relu(self.fc1(x))
        x = self.fc2(x)
        return x


def main():
    script_dir = Path(__file__).resolve().parent          # carpeta demo-web
    parser = argparse.ArgumentParser()
    parser.add_argument("--pth", default=str(script_dir.parent / "train" / "best_model.pth"),
                        help="Ruta al archivo de pesos entrenado")
    parser.add_argument("--out", default=str(script_dir / "model.onnx"),
                        help="Ruta del archivo ONNX de salida")
    args = parser.parse_args()

    pth = Path(args.pth)
    if not pth.exists():
        raise SystemExit(f"No se encuentra {pth}. Ejecuta antes master.py (entrena y guarda best_model.pth) "
                         f"o indica otra ruta con --pth.")

    model = CNN()
    model.load_state_dict(torch.load(pth, map_location="cpu"))
    model.eval()

    dummy = torch.zeros(1, 1, 28, 28)
    kwargs = dict(input_names=["input"], output_names=["logits"],
                  dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}},
                  opset_version=17)
    # En versiones recientes de PyTorch, forzamos el exportador clásico (más compatible)
    if "dynamo" in inspect.signature(torch.onnx.export).parameters:
        kwargs["dynamo"] = False
    torch.onnx.export(model, dummy, args.out, **kwargs)

    size_kb = Path(args.out).stat().st_size / 1024
    print(f"Modelo exportado a {args.out} ({size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
