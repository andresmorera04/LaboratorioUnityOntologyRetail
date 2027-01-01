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
        if ruta.startswith("/api/2.2/jobs/"):
            return self._job(ruta.rsplit("/", 1)[1], cuerpo)
        if metodo == "POST" and not ruta.endswith("/published"):
            return self._crear(ruta, cuerpo, consulta or {})
        if metodo == "PATCH":
            self.recursos[ruta].update(cuerpo)
            return self.recursos[ruta]
        if metodo == "DELETE":
            self.recursos.pop(ruta, None)
        if metodo == "GET":
            return self.recursos[ruta]
        return {}

    def _job(self, accion, cuerpo):
        base = "/api/2.2/jobs/list"
        if accion == "create":
            self._siguiente += 1
            self.recursos[f"{base}/{self._siguiente}"] = {"job_id": self._siguiente, "settings": cuerpo}
            return {"job_id": self._siguiente}
        if accion == "reset":
            self.recursos[f"{base}/{cuerpo['job_id']}"]["settings"] = cuerpo["new_settings"]
        if accion == "delete":
            self.recursos.pop(f"{base}/{cuerpo['job_id']}")
        return {"run_id": 1} if accion == "run-now" else {}

    def _asignar(self, ruta, cuerpo):
        objeto = cuerpo.get("entity_name", cuerpo.get("entity_id"))
        clave = f"{ruta}/{cuerpo['entity_type']}/{objeto}/tags/{cuerpo['tag_key'].replace('/', '%2F')}"
        if clave in self.recursos:
            raise ErrorSimulado("ALREADY_EXISTS")
        self.recursos[clave] = dict(cuerpo)
        return self.recursos[clave]

    def _crear(self, ruta, cuerpo, consulta):
        if ruta.endswith("/entity-tag-assignments"):
            return self._asignar(ruta, cuerpo)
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
        encontrados = [r for clave, r in self.recursos.items() if clave.rsplit("/", 1)[0] == ruta]
        if campo == "pages":  # como el servicio real, la lista no trae el contenido de cada page
            return [{c: r[c] for c in ("name", "domain", "display_name", "state")} for r in encontrados]
        return encontrados

    def carpeta_personal(self):
        return "/Workspace/Users/persona"

    def cuantas(self, metodo, patron):
        return sum(1 for m, r, _ in self.llamadas if m == metodo and re.search(patron, r))
