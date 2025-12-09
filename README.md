# Automatización de WAN Segura Inter-Sedes con Python para la Universidad Nacional de Cañete (UNDC)

## 1. Descripción del Proyecto

Este proyecto, desarrollado para el curso de **Diseño de Redes de Comunicación**, implementa una solución de Red de Área Amplia Definida por Software (SD-WAN) para interconectar de forma segura tres sedes de la Universidad Nacional de Cañete.

El principal objetivo es resolver el aislamiento de las redes locales (LAN) y la falta de seguridad en el tráfico de datos que viaja a través de Internet, estableciendo una comunicación privada, encriptada y centralizada.

## 2. Topología Lógica de la Red

La arquitectura implementada es un modelo **Hub-and-Spoke**, donde la sede de San Vicente actúa como el concentrador central (Hub) y las sedes de Imperial y San Luis como los puntos remotos (Spokes).

| Sede | Rol | IP WAN (Pública) | Red LAN (Interna) | IP del Túnel (Virtual) | Descripción |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **San Vicente** | Hub | `200.1.1.2` | `192.168.10.0/24` | `10.10.10.1` (a Imperial)<br>`10.10.10.5` (a San Luis) | Sede de la OTI, concentra las conexiones. |
| **San Luis** | Spoke | `200.1.2.2` | `192.168.20.0/24` | `10.10.10.6` | Sede Central con 4 facultades. |
| **Imperial** | Spoke | `200.1.3.2` | `192.168.30.0/24` | `10.10.10.2` | Facultad de Ing. de Sistemas, laboratorios y servidores. |

**Tecnologías Clave:**
- **Emulación:** GNS3 con imagen Cisco c7200.
- **Automatización:** Python 3 con la librería `netmiko`.
- **Nodo de Control:** Contenedor Docker con Ubuntu.
- **Protocolos de Red:**
    - **Túneles:** GRE (Generic Routing Encapsulation) para encapsular el tráfico.
    - **Seguridad:** IPsec (ESP) en modo transporte para encriptar los datos dentro de los túneles.
    - **Enrutamiento:** OSPF (Área 0) para el intercambio dinámico de rutas entre las sedes a través de la red virtual.

## 3. Pre-requisitos

Antes de ejecutar el script, asegúrese de cumplir con lo siguiente:
- **Entorno de Simulación:** GNS3 instalado y funcionando.
- **Imagen de Router:** Imagen de Cisco IOS `c7200` cargada en GNS3.
- **Conectividad Básica:** Todos los routers deben tener conectividad a Internet y entre sus interfaces WAN.
- **Acceso SSH:** El servicio SSHv2 debe estar habilitado y configurado en los tres routers con un usuario y contraseña (`admin`/`admin` según el script).
- **Python 3:** Intérprete de Python instalado en el nodo de control.

## 4. Instalación y Configuración

El único requisito de software externo para el script de Python es la librería `netmiko`. Para instalarla, ejecute el siguiente comando en su terminal:

```bash
pip install netmiko
```

## 5. Uso del Script

El script `deploy_wan_segura.py` presenta un menú interactivo para facilitar el despliegue y la verificación de la red.

```bash
python3 deploy_wan_segura.py
```

Aparecerá el siguiente menú:
```
========================================
 SISTEMA DE AUTOMATIZACION DE RED - UNDC
========================================
1. Desplegar VPN Hub-and-Spoke (Configurar Todo)
2. Verificar Enrutamiento (Show IP Route)
3. Salir

Seleccione una opcion:
```

- **Opción 1: `Desplegar VPN Hub-and-Spoke`**
  - Ejecuta la función `desplegar_vpn_completa()`.
  - Se conecta secuencialmente a cada router y aplica la configuración completa de túneles, IPsec y OSPF.

- **Opción 2: `Verificar Enrutamiento`**
  - Ejecuta la función `verificar_estado()`.
  - Se conecta a los routers y ejecuta el comando `show ip route ospf` para confirmar que las rutas de las redes LAN remotas han sido aprendidas dinámicamente.

## 6. Flujo de Ejecución Estratégico

Para evitar la pérdida de conectividad durante el despliegue, el script sigue un orden lógico:

1.  **Configura los Spokes (Imperial y San Luis):** Primero se configuran los routers remotos. En este punto, ellos intentarán establecer un túnel hacia el Hub, que aún no está configurado.
2.  **Pausa de Convergencia:** El script espera 5 segundos para dar tiempo a que los routers procesen la configuración.
3.  **Configura el Hub (San Vicente):** Finalmente, se configura el router central. Al hacerlo, los túneles GRE+IPsec se levantan exitosamente desde ambos lados y el enrutamiento OSPF converge.

Este orden garantiza que el nodo de control, que accede a los Spokes a través de sus IP públicas, no pierda la conexión a mitad del proceso.

## 7. Comparativa de Seguridad: Antes vs. Después

- **Antes:** Cualquier comunicación entre las sedes (ej: un `ping` o una transferencia de archivos) viajaría como **texto plano** a través de Internet. Un atacante podría capturar y leer fácilmente los datos con herramientas como Wireshark.
- **Después:** Gracias a IPsec, todo el tráfico que pasa por los túneles GRE está encapsulado dentro del protocolo **ESP (Encapsulating Security Payload)**. Esto significa que los datos están **cifrados** y son ininteligibles para cualquiera que intercepte los paquetes.

## 8. Disclaimer

Este proyecto es una simulación con fines estrictamente académicos para demostrar conceptos de automatización y seguridad en redes. Las claves, contraseñas y direccionamiento IP son de ejemplo y no deben ser utilizados en un entorno de producción real sin una auditoría de seguridad adecuada.