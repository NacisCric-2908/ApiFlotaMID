"""Convierte docs/openapi.json (OpenAPI 3.1, el que genera FastAPI) a OpenAPI 3.0.3.

El API Management del clúster (Azure) importa mejor 3.0.3. Uso:
    python scripts/openapi_30.py docs/openapi.json docs/openapi-3.0.3.json

Cambios: `anyOf [X, {type: null}]` -> X con `nullable: true`; `type: [X, "null"]` -> `type: X` + `nullable`;
`const` -> `enum` de un valor; `examples` (lista, dentro de un esquema) -> `example`;
`exclusiveMinimum/Maximum` numéricos -> `minimum/maximum` + booleano. Solo usa la biblioteca estándar.
"""

import json
import sys


def _es_null(s):
    return isinstance(s, dict) and s.get("type") == "null" and len(s) == 1


def convertir(nodo):
    if isinstance(nodo, list):
        return [convertir(x) for x in nodo]
    if not isinstance(nodo, dict):
        return nodo
    n = {k: convertir(v) for k, v in nodo.items()}

    for clave in ("anyOf", "oneOf"):
        opciones = n.get(clave)
        if isinstance(opciones, list) and any(_es_null(o) for o in opciones):
            resto = [o for o in opciones if not _es_null(o)]
            del n[clave]
            if len(resto) == 1:
                base = resto[0]
                if "$ref" in base:  # en 3.0 un $ref no admite hermanos: se envuelve
                    base = {"allOf": [base]}
                n = {**base, **n}
            else:
                n[clave] = resto
            n["nullable"] = True

    tipo = n.get("type")
    if isinstance(tipo, list):
        sin_null = [t for t in tipo if t != "null"]
        if len(sin_null) < len(tipo):
            n["nullable"] = True
        n["type"] = sin_null[0] if len(sin_null) == 1 else sin_null

    if "const" in n:
        n["enum"] = [n.pop("const")]

    if isinstance(n.get("examples"), list):  # en un esquema 3.1 es lista; en 3.0 se usa `example`
        ejemplos = n.pop("examples")
        if ejemplos:
            n.setdefault("example", ejemplos[0])

    for exclusivo, limite in (("exclusiveMinimum", "minimum"), ("exclusiveMaximum", "maximum")):
        valor = n.get(exclusivo)
        if isinstance(valor, (int, float)) and not isinstance(valor, bool):
            n[limite] = valor
            n[exclusivo] = True
    return n


def main(origen, destino):
    with open(origen, encoding="utf-8") as f:
        doc = json.load(f)
    doc = convertir(doc)
    doc["openapi"] = "3.0.3"
    doc.pop("jsonSchemaDialect", None)
    doc.pop("webhooks", None)
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
