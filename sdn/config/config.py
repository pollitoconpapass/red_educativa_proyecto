"""Topología y direccionamiento de EduNet.

`usuario` es el id_usuario de la tabla USUARIO; None = host sin cuenta en la BD
(no aparece en PERMISO_ACCESO, así que no puede leer documentos).

Cada sede simula 20 hosts. Los que no tienen cuenta se generan como
`h_<sede>_NN` y sirven de carga/tráfico de fondo. `perfil` es el enlace de
acceso de la sede: ancho de banda en Mbps, retardo por sentido en ms y
pérdida en % (los parámetros experimentales del informe).
"""

# El documento con id_documento=N se sirve en el puerto 8000+N del host de su autor.
PUERTO_DOC_BASE = 8000
HOSTS_POR_SEDE = 20


def _hosts(numero, sede, fijos):
    """Los hosts con cuenta de la sede + anónimos hasta HOSTS_POR_SEDE.

    Nombre corto a propósito: Mininet crea `<nombre>-eth0` y Linux solo admite
    ifnames de 15 caracteres.
    """
    hosts = list(fijos)
    for n in range(len(hosts) + 1, HOSTS_POR_SEDE + 1):
        hosts.append({
            "nombre": f"h_{sede}_{n:02d}",
            "ip": f"10.0.{numero}.{10 + n}",
            "mac": f"00:00:00:00:{numero:02d}:{n:02x}",
            "usuario": None,
        })
    return hosts


SEDES = [
    # Nombres con "_" y sin "-": el CLI de Mininet corta la línea en el guion.
    {"switch": "s1", "sede": "lima",
     "perfil": {"bw": 100, "retardo": 20, "perdida": 0.1},
     "hosts": _hosts(1, "lima", [  # Lima
        {"nombre": "doc_carlos", "ip": "10.0.1.11", "mac": "00:00:00:00:01:01", "usuario": 1},
        {"nombre": "est_luis", "ip": "10.0.1.12", "mac": "00:00:00:00:01:02", "usuario": 3},
     ])},
    {"switch": "s2", "sede": "lib",
     "perfil": {"bw": 80, "retardo": 40, "perdida": 0.3},
     "hosts": _hosts(2, "lib", [  # La Libertad
        {"nombre": "doc_ana", "ip": "10.0.2.11", "mac": "00:00:00:00:02:01", "usuario": 2},
        {"nombre": "est_maria", "ip": "10.0.2.12", "mac": "00:00:00:00:02:02", "usuario": 4},
     ])},
    {"switch": "s3", "sede": "jun",
     "perfil": {"bw": 60, "retardo": 50, "perdida": 0.5},
     "hosts": _hosts(3, "jun", [  # Junin
        {"nombre": "est_pedro", "ip": "10.0.3.11", "mac": "00:00:00:00:03:01", "usuario": 5},
        {"nombre": "invitado_1", "ip": "10.0.3.12", "mac": "00:00:00:00:03:02", "usuario": None},
     ])},
    {"switch": "s4", "sede": "are",
     "perfil": {"bw": 80, "retardo": 45, "perdida": 0.3},
     "hosts": _hosts(4, "are", [  # Arequipa
        {"nombre": "est_lucia", "ip": "10.0.4.11", "mac": "00:00:00:00:04:01", "usuario": 6},
        {"nombre": "invitado_2", "ip": "10.0.4.12", "mac": "00:00:00:00:04:02", "usuario": None},
     ])},
    {"switch": "s5", "sede": "lor",
     "perfil": {"bw": 20, "retardo": 100, "perdida": 1.0},
     "hosts": _hosts(5, "lor", [  # Loreto
        {"nombre": "invitado_3", "ip": "10.0.5.11", "mac": "00:00:00:00:05:01", "usuario": None},
        {"nombre": "invitado_4", "ip": "10.0.5.12", "mac": "00:00:00:00:05:02", "usuario": None},
     ])},
]

HOSTS = [host for sede in SEDES for host in sede["hosts"]]
