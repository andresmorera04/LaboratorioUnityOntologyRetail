"""Doble en memoria de la API REST de Databricks que usan las pruebas."""

import re


class ErrorSimulado(Exception):
    def __init__(self, codigo, mensaje=""):
        super().__init__(mensaje or codigo)
        self.error_code = codigo


class ApiSimulada:
    """Guarda los recursos creados y registra cada llamada como (método, ruta, cuerpo)."""

    def __init__(self, fallas=None):
        self.llamadas = []
        self.recursos = {}
        self.fallas = fallas or {}
        self._siguiente = 0

    def pedir(self, metodo, ruta, cuerpo=None, consulta=None):
        self.llamadas.append((metodo, ruta, cuerpo))
        for patron, error in self.fallas.items():
            if re.search(patron, f"{metodo} {ruta} {cuerpo}"):
                raise error
        if metodo == "POST" and not ruta.endswith("/published"):
            return self._crear(ruta, cuerpo, consulta or {})
        if metodo == "PATCH":
            self.recursos[ruta].update(cuerpo)
            return self.recursos[ruta]
        if metodo == "DELETE":
            self.recursos.pop(ruta, None)
        return {}

    def _crear(self, ruta, cuerpo, consulta):
        self._siguiente += 1
        identificador = f"{self._siguiente:032x}"
        recurso = {**cuerpo, "dashboard_id": identificador, "space_id": identificador, "job_id": identificador}
        prefijo = {"/api/2.0/domains": "domains", "/api/2.0/knowledge/pages": "pages"}.get(ruta)
        if prefijo:
            recurso["domain_id"] = identificador
            recurso["name"] = f"{prefijo}/{identificador}"
        base = "/api/2.0" if prefijo == "domains" else "/api/2.0/knowledge" if prefijo else ruta
        self.recursos[f"{base}/{recurso.get('name') if prefijo else identificador}"] = recurso
        return recurso

    def listar(self, ruta, campo, consulta=None):
        self.llamadas.append(("GET", ruta, None))
        for patron, error in self.fallas.items():
            if re.search(patron, f"GET {ruta}"):
                raise error
        return [r for clave, r in self.recursos.items() if clave.rsplit("/", 1)[0] == ruta]

    def carpeta_personal(self):
        return "/Workspace/Users/persona"

    def cuantas(self, metodo, patron):
        return sum(1 for m, r, _ in self.llamadas if m == metodo and re.search(patron, r))
