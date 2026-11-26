#!/usr/bin/env python3
"""Recalcule les chiffres de la page du Jour 1, pour preuve avant publication.

Chiffres recalculés ici :
  1. le produit matriciel du mini-exemple (y = x · W) ;
  2. la taille mémoire théorique de 3,2 milliards de poids en FP16 et en 4 bits.

Le fichier réel (~2 Go) n'est pas calculé ici : c'est un chiffre annoncé, à mesurer.

Usage : python outils/recalculer_jour1.py
"""

from __future__ import annotations

import sys


def main() -> None:
    # Force UTF-8 pour ne pas planter sur la console Windows (cp1252).
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    # 1. Mini-exemple : W (3×2), x = [1,1,1] → y = [9, 12]
    W = [[1, 2], [3, 4], [5, 6]]
    x = [1, 1, 1]
    y = [0, 0]
    for i in range(3):
        for j in range(2):
            y[j] += x[i] * W[i][j]
    print("1) Mini-exemple : x =", x, "→ y = x @ W =", y)
    assert y == [9, 12], y

    # 2. Taille mémoire théorique (Go = 10⁹ octets)
    n_params = 3_200_000_000
    bytes_fp16 = 2
    size_fp16_gb = n_params * bytes_fp16 / 1e9
    print(
        f"2) {n_params:,} poids × {bytes_fp16} octets = "
        f"{n_params * bytes_fp16:,} octets ≈ {size_fp16_gb:.1f} Go "
        "(FP16, borne théorique ; Go = 10⁹ octets)"
    )

    bytes_q4 = 0.5
    size_q4_gb = n_params * bytes_q4 / 1e9
    print(
        f"3) {n_params:,} poids × {bytes_q4} octet ≈ {size_q4_gb:.1f} Go "
        "(4 bits, borne théorique, sans le format GGUF)"
    )
    print("    → fichier llama3.2:3b (~2 Go) : chiffre annoncé, à mesurer avec `ollama list`")


if __name__ == "__main__":
    main()
