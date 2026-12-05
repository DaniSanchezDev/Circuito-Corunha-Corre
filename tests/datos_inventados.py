"""Genera carreras INVENTADAS con el mismo formato que 01_obtencion, con errores metidos a propósito.

Sirve para probar src/limpeza.py sin usar datos reales (ni en la IA ni en los tests).
Uso: python tests/datos_inventados.py <carpeta_destino>
"""

import random
import sys
from pathlib import Path

import pandas as pd

random.seed(1)
CATS = ["SUB20", "SUB23", "SNR", "MS1", "MS2", "MS3", "MS4"]


def hms(s):
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def carreira(orden, n):
    tempos = sorted(random.randint(1100, 3000) for _ in range(n))
    filas, por_sexo, por_cat = [], {}, {}
    for i, t in enumerate(tempos, start=1):
        sexo = random.choice("MF")
        cat = random.choice(CATS)
        por_sexo[sexo] = por_sexo.get(sexo, 0) + 1
        por_cat[cat + sexo] = por_cat.get(cat + sexo, 0) + 1
        filas.append({
            "orden": orden, "evento_id": 3209 + orden, "carrera": f"CARREIRA INVENTADA {orden}",
            "pagina": (i - 1) // 25 + 1, "Puesto": str(i), "Dorsal": str(1000 + i),
            "Nombre": f"Persoa{i}", "Apellidos": f"Inventada{i}",
            "P. Sexo": f"{sexo}-{por_sexo[sexo]}", "P. Categoria": f"{cat}{sexo}-{por_cat[cat + sexo]}",
            "Tempo": hms(t),
        })
    df = pd.DataFrame(filas)
    # Errores a propósito
    df.loc[3, "Tempo"] = ""                          # falta
    df.loc[5, "Tempo"] = "00:00:00"                  # imposible
    df.loc[7, "P. Categoria"] = "ESPECIALM-1"        # especial
    df.loc[8, "P. Categoria"] = "SCF-1"              # sen categoría
    cat9, num9 = df.loc[9, "P. Categoria"].split("-")
    df.loc[9, "P. Categoria"] = cat9[:-1] + {"M": "F", "F": "M"}[cat9[-1]] + "-" + num9  # sexo cambiado
    df.loc[10, "P. Sexo"] = " " + df.loc[10, "P. Sexo"]  # espacio sobrante
    df.loc[11, "Tempo"] = "25:13"                    # formato distinto
    df = pd.concat([df, df.iloc[[12]]], ignore_index=True)  # fila duplicada
    return df


if __name__ == "__main__":
    destino = Path(sys.argv[1])
    destino.mkdir(parents=True, exist_ok=True)
    for orden, n in [(1, 120), (2, 80), (3, 60)]:
        carreira(orden, n).to_csv(destino / f"carrera_{orden}_evento_{3209 + orden}.csv", index=False)
    print("Carreras inventadas en", destino)
