# Capa de aplicación — SDN EduNet (Ryu + Mininet)

Controlador Ryu que programa en los switches OpenFlow la ACL de acceso a documentos
calculada desde `DOCUMENTO` y `PERMISO_ACCESO` de la BD `red_educativa`.

## Cómo funciona

- Cada documento `id_documento = N` se sirve en `http://<ip_del_autor>:8000+N/`.
  El puerto identifica al documento, por eso OpenFlow puede autorizarlo por separado.
- Al conectar un switch, el controlador lee la BD y, por cada host y cada documento
  **sin fila en `PERMISO_ACCESO` y que no sea de su autor**, instala un `drop` de
  prioridad 100. El autor siempre puede leer su documento, igual que en la API.
  El reenvío normal (switch L2 aprendido) queda en prioridad 10.
- Los hosts `invitado-*` no tienen `id_usuario`, así que no tienen permisos.

```mermaid
flowchart TD
    subgraph ARRANQUE["1. Al arrancar: el controlador prepara la red"]
        A1["Se conecta un switch"] --> A2["Ryu lee la base de datos"]
        A2 --> A3["Revisa cada host:<br/>¿es el autor del documento?"]
        A3 --> A4{"¿Tiene permiso<br/>en PERMISO_ACCESO?"}
        A4 -- "Sí, o es el autor" --> A5["No pone regla:<br/>el tráfico pasa (prioridad 10)"]
        A4 -- "No" --> A6["Pone una regla de bloqueo:<br/>drop (prioridad 100)"]
        A5 --> A7["Switch listo con su política"]
        A6 --> A7
    end

    subgraph VIVO["2. En vivo: un host pide un documento"]
        B1["Un host pide<br/>http://IP-del-autor:8000+N"] --> B2["El switch mira<br/>las reglas de ese puerto"]
        B2 --> B3{"¿Hay una regla<br/>de bloqueo para él?"}
        B3 -- "No" --> B4["El paquete se reenvía<br/>y el host recibe el documento"]
        B3 -- "Sí" --> B5["El paquete se descarta:<br/>el host no recibe nada"]
    end

    A7 -.-> B1
```

En resumen: al arrancar, Ryu traduce los permisos de la BD en reglas dentro de
los switches. Después, cada switch decide solo, sin consultar a nadie, si el
paquete de un host pasa o se descarta.

La BD aporta **qué documentos hay y quién tiene permiso**; `config.py` aporta
**quién es cada host** (MAC/IP/`id_usuario`); `politica.py` junta ambos y decide.

Cada sede simula **20 hosts**: los que tienen cuenta en la BD (autor/estudiante) y,
hasta completar 20, hosts anónimos `h_<sede>_NN` sin permisos a documentos.

| Switch | Sede        | Hosts nombrados              | Anónimos                  |
| ------ | ----------- | ---------------------------- | ------------------------- |
| s1     | Lima        | doc_carlos (1), est_luis (3) | h_lima_03 … h_lima_20     |
| s2     | La Libertad | doc_ana (2), est_maria (4)   | h_lib_03 … h_lib_20       |
| s3     | Junín       | est_pedro (5), invitado_1    | h_jun_03 … h_jun_20       |
| s4     | Arequipa    | est_lucia (6), invitado_2    | h_are_03 … h_are_20       |
| s5     | Loreto      | invitado_3, invitado_4       | h_lor_03 … h_lor_20       |

El detalle de IP/MAC/`id_usuario` está en `sdn/config/config.py`.

## Parámetros experimentales por sede

El enlace host↔switch de cada sede se emula con `TCLink` (`tc` + `netem`):

| Sede        | Hosts | Ancho de banda | Retardo configurado | Pérdida |
| ----------- | ----- | -------------- | ------------------- | ------- |
| Lima        | 20    | 100 Mbps       | 20 ms               | 0,1 %   |
| La Libertad | 20    | 80 Mbps        | 40 ms               | 0,3 %   |
| Junín       | 20    | 60 Mbps        | 50 ms               | 0,5 %   |
| Arequipa    | 20    | 80 Mbps        | 45 ms               | 0,3 %   |
| Loreto      | 20    | 20 Mbps        | 100 ms              | 1,0 %   |

Los perfiles están en `config.py` (`perfil` de cada sede) y se aplican en
`topologia.py` con `addLink(..., cls=TCLink, bw=..., delay=..., loss=...)`.
Los enlaces entre switches no llevan límite: el perfil caracteriza el acceso
de la sede, y un tráfico entre sedes acumula los perfiles de los extremos.

Cómo comprobar cada perfil: pasos 4–6 de [Pruebas, en orden](#pruebas-en-orden).
El ancho de banda solo se nota con transferencias grandes (`iperf3`); un
documento HTTP pequeño no llega a saturar el enlace.

## Estructura

```
sdn/
├── sdn_controlador.py      # app Ryu (se ejecuta con ryu-manager)
├── topologia.py            # topología Mininet
├── servidor_documentos.py  # servidor HTTP de documentos de un autor
├── requirements.txt
├── config/                 # lógica reutilizable
│   ├── config.py           # sedes, hosts, IP/MAC/id_usuario
│   ├── db.py               # conexión y consultas a MySQL
│   └── politica.py         # ACL calculada desde PERMISO_ACCESO
└── tests/
    ├── test_config.py      # 20 hosts/sede, perfiles y unicidad de IP/MAC
    └── test_politica.py
```

Los tres scripts se ejecutan desde `sdn/`, así se importa el paquete
`edunet` sin tocar `sys.path`.

## Instalación (VM Ubuntu con Mininet)

> [!NOTE]
> Dentro de la VM, el directorio se llama `/capa_aplicacion`

```bash
sudo apt install -y mininet python3-pip iperf3
pip3 install -r requirements.txt
```

`.env` debe apuntar a la BD de la capa de datos. El código lo busca desde
`capa_aplicacion/config/` hacia arriba, así que funciona tanto en la raíz del
proyecto como dentro de `capa_aplicacion/`:

```
URL=jdbc:mysql://4.149.122.251:3306/red_educativa
USERNAME=appuser
PASSWORD=...
```

También se aceptan las claves por separado (`SERVER_HOST`, `PORT`, `DATABASE`)
y variables de entorno con esos mismos nombres. Si falta alguna, el error indica
qué claves faltan y qué `.env` se usó.

La BD tiene que estar levantada antes de arrancar el controlador: si no responde,
el controlador no arranca (no se deja la red sin política).

### Si la capa de datos está en otra VM

El código no cambia: solo el `URL` del `.env` apunta a la IP de la VM de datos.
En la VM de datos hay que permitir el acceso remoto:

```bash
# /etc/mysql/mysql.conf.d/mysqld.cnf
bind-address = 0.0.0.0
sudo systemctl restart mysql
```

Y abrir el puerto 3306 **solo para la IP de la VM de aplicación** (regla de entrada
del NSG de Azure y, si está activo, `ufw`). El usuario `appuser@'%'` ya está en
`capa_datos/creacion_permisos.sql`.

La topología usa un solo dominio L2 (`10.0.0.0/8`); el tercer octeto identifica
la sede. Con `/24` por sede haría falta un router entre sedes, que no existe.
El NAT (`red.addNAT()`) da salida hacia la BD; el tráfico sigue saliendo con la IP
de la VM de aplicación, la misma que ya usa Ryu, así que no hay que cambiar nada
más en la VM de datos.

Verificación desde un host: `doc_carlos ip route` debe mostrar
`default via 10.0.0.11 dev doc_carlos-eth0 ... onlink`.

## Pruebas, en orden

Los comandos con `mininet>` se escriben en la CLI de Mininet; el resto en una
terminal de la VM. `tc`, `ping`, `curl` e `iperf3` se ejecutan **dentro de un
host**, por eso van prefijados con su nombre (el CLI de Mininet no conoce esos
comandos sueltos).

### 1. Unitarias (sin red)

```bash
cd capa_aplicacion        # sdn/ si es el repo
python3 -m unittest discover -s tests -v
```

Esperado: `Ran 5 tests ... OK`.

### 2. Controlador

```bash
# Terminal 1
ryu-manager sdn_controlador.py
```

Esperado en el log (los números dependen de la BD):

```
BD leida: 8 documentos, 10 permisos, 784 reglas de bloqueo por switch
Switch 0x1 conectado: 784 reglas ACL instaladas
...
```

### 3. Topología

```bash
# Terminal 2
sudo python3 topologia.py
```

El arranque tarda por los 100 hosts + ARP estático. Las líneas
`*** Error: Warning: sch_htb: quantum of class 50001 is big` son avisos de `tc`,
no errores: los qdisc se aplican igual. Cuando aparece el prompt:

```
mininet> nodes
mininet> doc_carlos ip route
```

`nodes` debe listar 100 hosts y 5 switches. `ip route` debe mostrar
`default via 10.0.0.11 dev doc_carlos-eth0 ... onlink`.

### 4. Perfil de cada enlace

```
mininet> doc_carlos tc qdisc show dev doc_carlos-eth0
mininet> doc_carlos tc -s qdisc show dev doc_carlos-eth0
mininet> s1 tc qdisc show
```

Esperado en el primero (Lima):

```
qdisc htb 1: root refcnt 2 r2q 10 default 1
qdisc netem 20: parent 1:1 limit 1000 delay 20.0ms loss 0.1%
```

El segundo agrega contadores (drops, backlog). `s1 tc qdisc show` sin `dev`
muestra el lado del switch de todos sus enlaces; el puerto (`s1-ethN`) depende
del orden de creación, así que no lo asumas.

### 5. Retardo y pérdida

```
mininet> doc_carlos ping -c3 10.0.1.12
mininet> est_luis ping -c3 10.0.5.11
```

Misma sede: RTT ~40 ms (20 ms por sentido). Lima→Loreto: ~240 ms
(2 × (20+100)) y alguna pérdida por el 1 %.

### 6. Ancho de banda

Necesita `iperf3` en la VM (ya incluido en la instalación de arriba).

```
mininet> invitado_3 iperf3 -s &
mininet> doc_carlos iperf3 -c 10.0.5.11 -t 5
mininet> est_luis iperf3 -s &
mininet> doc_carlos iperf3 -c 10.0.1.12 -t 5
```

Lima→Loreto debe dar ~20 Mbps (el acceso de Loreto es el cuello de botella) y
Lima→Lima ~100 Mbps. Si da bastante menos, revisa la CPU de la VM antes que el perfil.

### 7. Servidores de documentos

Dentro de la CLI. El argumento es el `id_usuario`: el script sirve **todos** sus
documentos, cada uno en el puerto 8300 + `id_documento`. Los hosts de Mininet
usan el `python3` del sistema, **no** el de la `.venv`, así que hay que llamar al
intérprete de la venv (ajusta la ruta si difiere):

```
mininet> doc_carlos /home/azuresdn/capa_aplicacion/.venv/bin/python servidor_documentos.py 1 &
mininet> doc_ana /home/azuresdn/capa_aplicacion/.venv/bin/python servidor_documentos.py 2 &
mininet> est_luis /home/azuresdn/capa_aplicacion/.venv/bin/python servidor_documentos.py 3 &
mininet> est_maria /home/azuresdn/capa_aplicacion/.venv/bin/python servidor_documentos.py 4 &
```

### 8. ACL de documentos

```
mininet> est_luis curl -s --max-time 3 http://10.0.1.11:8301/   # 200 (permiso 502)
mininet> est_luis curl -s --max-time 3 http://10.0.2.11:8302/   # sin salida: bloqueado
mininet> est_maria curl -s --max-time 3 http://10.0.1.11:8301/  # 200 (permiso 503)
mininet> est_pedro curl -s --max-time 3 http://10.0.2.11:8302/  # 200 (permiso 505)
mininet> est_lucia curl -s --max-time 3 http://10.0.1.11:8301/  # sin salida: bloqueado
mininet> doc_carlos curl -s --max-time 3 http://10.0.1.12:8303/ # 200 (permiso 507)
mininet> invitado_1 curl -s --max-time 3 http://10.0.1.11:8301/ # sin salida: bloqueado
```

### 9. Evidencia de las reglas instaladas

En una terminal de la VM (los switches viven en el namespace raíz):

```bash
sudo ovs-ofctl -O OpenFlow13 dump-flows s1 | grep -c "priority=100"   # 784
sudo ovs-ofctl -O OpenFlow13 dump-flows s1 | grep 8302               # reglas de ese puerto
```

Busca por el número de puerto y no por el nombre del campo: según la versión de
Open vSwitch el dump lo imprime como `tcp_dst=8302` o `tp_dst=8302`. Cada regla
debe verse así (sin `actions`, porque es un `drop`):

```
priority=100,ip,dl_src=00:00:00:00:01:02,nw_dst=10.0.2.11,<tcp_dst|tp_dst>=8302 actions=drop
```

Las de bloqueo son `priority=100`; el reenvío L2 aprendido queda en `priority=10`.

## Qué prueba cada comando

Los comandos están en la sección anterior; aquí el porqué de cada uno, en el
mismo orden.

### 1. Pruebas unitarias

Corren pruebas automáticas que no necesitan red: 20 hosts por sede, sin IP/MAC
repetidas, y la regla de permisos decide bien.

**Por qué:** si algo está mal en la configuración lo ves en un segundo, en vez de
esperar el arranque de 100 hosts y descubrirlo en la demo.

### 2. Controlador

Arranca el "cerebro" SDN: lee la BD, calcula qué host puede leer qué documento e
instala las reglas en cada switch cuando se conecta.

**Por qué:** sin él los switches no tienen política (ni reenvían). El log
`BD leida: 8 documentos... 784 reglas` confirma que la BD respondió y la política
se calculó; si el número es 0, algo falla.

### 3. Topología

Crea la red: 100 hosts, 5 switches, los enlaces con su perfil y el NAT hacia la
BD. Pide `sudo` porque Linux exige root para crear interfaces y namespaces.

Dentro del CLI, `nodes` confirma que se crearon los 100 hosts y los 5 switches, y
`doc_carlos ip route` que el host tiene salida hacia el gateway (sin eso no llega
a MySQL).

**Por qué:** es el escenario completo; si falta un host o la ruta, las pruebas
siguientes no significan nada. El aviso `sch_htb: quantum...` no es un error,
solo ruido de `tc`.

### 4. Perfil de cada enlace

`tc` es la herramienta de Linux que limita y "ensucia" el tráfico. El comando
muestra qué reglas tiene la interfaz del host: el límite en Mbps y la cola
`netem` con retardo y pérdida. `-s` agrega contadores (paquetes descartados) y
`s1 tc qdisc show` mira el otro extremo del cable, el lado del switch.

**Por qué:** es la prueba de que la tabla experimental (100 Mbps, 20 ms, 0,1 %…)
está aplicada de verdad y no solo escrita en el papel.

### 5. Retardo y pérdida

`ping -c3` manda 3 paquetes y mide cuánto tardan en volver y cuántos se pierden.

**Por qué:** valida el retardo y la pérdida. Misma sede ≈ 40 ms (20 ms por
sentido); Lima→Loreto ≈ 240 ms porque suma los dos accesos. Además confirma que
el reenvío L2 (lo que no es ACL) funciona.

### 6. Ancho de banda

`iperf3 -s` deja un servidor de tráfico escuchando (el `&` lo manda a segundo
plano) y `iperf3 -c ... -t 5` genera tráfico durante 5 segundos y mide los Mbps.

**Por qué:** el límite de ancho de banda solo se nota con carga; pedir un
documento pequeño nunca lo roza. Así se demuestra que Loreto da ~20 Mbps y Lima
~100 Mbps.

### 7. Servidores de documentos

Levanta un servidor HTTP para ese autor, con un puerto por documento
(`8300 + id_documento`). El número es el `id_usuario` del autor.

**Por qué:** hace falta algo que descargar para probar la ACL. Se usa el Python de
la `.venv` porque el del sistema (el que ven los hosts de Mininet) no tiene
`pymysql` para leer la BD.

### 8. ACL de documentos

`curl -s --max-time 3` pide la URL sin mostrar progreso y corta a los 3 segundos.

**Por qué:** es la prueba desde el punto de vista del usuario. Con permiso sale el
texto del documento; sin permiso no sale nada, porque los paquetes se descartan y
`curl` espera hasta que corta. Si un bloqueado respondiera, la ACL estaría rota.

### 9. Reglas en el switch

`ovs-ofctl` le pregunta al switch qué reglas tiene; `-O OpenFlow13` usa el mismo
protocolo que habla Ryu y `grep` filtra (con `-c` solo cuenta).

**Por qué:** es la prueba desde el lado de la red: las reglas `drop` de prioridad
100 existen en el switch, no solo en el código. Busca por `8302` (el puerto) y no
por `tcp_dst`, porque el nombre del campo cambia según la versión de Open vSwitch.

## Límites conocidos

- La política se instala al conectar cada switch: si cambian los permisos en la BD
  hay que reiniciar el controlador. `shortcut: reaplicar reglas en caliente, cuando la BD cambie durante la demo`
- El usuario se identifica por la MAC fija del host: quien falsifique esa MAC evita la ACL.
- Solo se filtra TCP a los puertos de documentos; el resto del tráfico es reenvío L2 normal.
- El perfil de cada sede va en su enlace de acceso, no en los enlaces entre
  switches: en la cascada un tráfico entre sedes suma el retardo y la pérdida de
  ambas. `shortcut: enlaces WAN por sede, si el informe pide latencia extremo a extremo`
- `netem` aplica el retardo en cada sentido, así que el RTT de `ping` es ~2x el
  valor configurado; las pruebas de `curl --max-time 3` siguen pasando, pero con
  más varianza por las retransmisiones TCP (sobre todo en Loreto, 1 %).
- 100 hosts con ARP estático entre todos: el arranque de Mininet tarda más que
  con 10 hosts.
