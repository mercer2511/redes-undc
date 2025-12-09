from netmiko import ConnectHandler
import time

# ==========================================
# 1. DEFINIR DATOS DE CONEXION (LOS 3 ROUTERS)
# ==========================================
r_san_vicente = {
    'device_type': 'cisco_ios',
    'host': '192.168.10.1',  # Gateway local
    'username': 'admin',
    'password': 'admin',
}

r_imperial = {
    'device_type': 'cisco_ios',
    'host': '200.1.3.2',  # IP WAN
    'username': 'admin',
    'password': 'admin',
}

r_san_luis = {
    'device_type': 'cisco_ios',
    'host': '200.1.2.2',  # IP WAN
    'username': 'admin',
    'password': 'admin',
}

# ==========================================
# 2. DEFINIR COMANDOS (TODO EN UNO)
# ==========================================

# --- A. CONFIGURACION PARA IMPERIAL (SPOKE 1) ---
comandos_imperial = [
    # 1. Criptografia (IPsec)
    'crypto isakmp policy 10', 'encr aes', 'authentication pre-share', 'group 2', 'exit',
    'crypto isakmp key SECRETISIMA address 200.1.1.2',  # Apunta al Hub
    'crypto ipsec transform-set MI_SET esp-aes esp-sha-hmac', 'mode transport', 'exit',
    'crypto ipsec profile MI_PERFIL', 'set transform-set MI_SET', 'exit',

    # 2. Tunel (GRE + IPsec)
    'interface Tunnel0',
    'ip address 10.10.10.2 255.255.255.252',
    'tunnel source FastEthernet0/0',
    'tunnel destination 200.1.1.2',  # Destino: San Vicente
    'tunnel protection ipsec profile MI_PERFIL',
    'no shutdown', 'exit',

    # 3. Enrutamiento (OSPF)
    'router ospf 1',
    'network 192.168.30.0 0.0.0.255 area 0',  # Red LAN Servidores
    'network 10.10.10.0 0.0.0.3 area 0',  # Red del Tunel
    'exit'
]

# --- B. CONFIGURACION PARA SAN LUIS (SPOKE 2) ---
comandos_san_luis = [
    # 1. Criptografia
    'crypto isakmp policy 10', 'encr aes', 'authentication pre-share', 'group 2', 'exit',
    'crypto isakmp key SECRETISIMA address 200.1.1.2',  # Apunta al Hub
    'crypto ipsec transform-set MI_SET esp-aes esp-sha-hmac', 'mode transport', 'exit',
    'crypto ipsec profile MI_PERFIL', 'set transform-set MI_SET', 'exit',

    # 2. Tunel (GRE + IPsec)
    'interface Tunnel0',
    'ip address 10.10.10.6 255.255.255.252',  # Nota la IP distinta (.6)
    'tunnel source FastEthernet0/0',
    'tunnel destination 200.1.1.2',  # Destino: San Vicente
    'tunnel protection ipsec profile MI_PERFIL',
    'no shutdown', 'exit',

    # 3. Enrutamiento (OSPF)
    'router ospf 1',
    'network 192.168.20.0 0.0.0.255 area 0',  # Red LAN Usuarios
    'network 10.10.10.4 0.0.0.3 area 0',  # Red del Tunel (.4)
    'exit'
]

# --- C. CONFIGURACION PARA SAN VICENTE (HUB CENTRAL) ---
# ESTE ES EL COMPLEJO: TIENE 2 TUNELES
comandos_vicente = [
    # 1. Criptografia Global
    'crypto isakmp policy 10', 'encr aes', 'authentication pre-share', 'group 2', 'exit',
    'crypto isakmp key SECRETISIMA address 200.1.3.2',  # Llave para Imperial
    'crypto isakmp key SECRETISIMA address 200.1.2.2',  # Llave para San Luis
    'crypto ipsec transform-set MI_SET esp-aes esp-sha-hmac', 'mode transport', 'exit',
    'crypto ipsec profile MI_PERFIL', 'set transform-set MI_SET', 'exit',

    # 2. Tunel 0 -> Hacia Imperial
    'interface Tunnel0',
    'ip address 10.10.10.1 255.255.255.252',
    'tunnel source FastEthernet0/0',
    'tunnel destination 200.1.3.2',
    'tunnel protection ipsec profile MI_PERFIL',
    'no shutdown', 'exit',

    # 3. Tunel 1 -> Hacia San Luis (ESTO FALTABA EN TU SCRIPT ANTERIOR)
    'interface Tunnel1',
    'ip address 10.10.10.5 255.255.255.252',
    'tunnel source FastEthernet0/0',
    'tunnel destination 200.1.2.2',
    'tunnel protection ipsec profile MI_PERFIL',
    'no shutdown', 'exit',

    # 4. Enrutamiento (OSPF) - Anunciamos AMBOS tuneles
    'router ospf 1',
    'network 192.168.10.0 0.0.0.255 area 0',  # LAN OTI
    'network 10.10.10.0 0.0.0.3 area 0',  # Tunel Imperial
    'network 10.10.10.4 0.0.0.3 area 0',  # Tunel San Luis
    'exit'
]


# ==========================================
# 3. FUNCION DE ENVIO
# ==========================================
def configurar_router(datos_router, comandos, nombre):
    print(f"Conectando a {nombre} ({datos_router['host']})...")
    try:
        conexion = ConnectHandler(**datos_router)
        output = conexion.send_config_set(comandos)
        # print(output) # Descomenta para ver log detallado
        conexion.save_config()
        print(f"--> EXITO: Configuracion guardada en {nombre}!")
        conexion.disconnect()
    except Exception as e:
        print(f"ERROR conectando a {nombre}: {e}")


def desplegar_vpn_completa():
    print("\n--- INICIANDO DESPLIEGUE MASIVO ---")
    configurar_router(r_imperial, comandos_imperial, "Imperial (Sistemas)")
    configurar_router(r_san_luis, comandos_san_luis, "San Luis (Central)")

    print("Esperando convergencia (5 seg)...")
    time.sleep(5)

    configurar_router(r_san_vicente, comandos_vicente, "San Vicente (OTI)")
    print("\n--- DESPLIEGUE FINALIZADO ---")


def verificar_estado():
    print("\n--- VERIFICANDO ESTADO DE LA RED (SHOW IP ROUTE) ---")
    # Comando simple para ver si OSPF levanto
    cmd_verificacion = ['show ip route ospf']

    # Podemos reutilizar la funcion o crear una rapida para lectura
    for router, nombre in [(r_san_vicente, "San Vicente"), (r_imperial, "Imperial")]:
        try:
            conn = ConnectHandler(**router)
            output = conn.send_command('show ip route ospf')
            print(f"\n[{nombre}]:\n{output}")
            conn.disconnect()
        except:
            print(f"No se pudo conectar a {nombre}")


# --- MENU PRINCIPAL ---
if __name__ == "__main__":
    while True:
        print("\n" + "=" * 40)
        print(" SISTEMA DE AUTOMATIZACION DE RED - UNDC")
        print("=" * 40)
        print("1. Desplegar VPN Hub-and-Spoke (Configurar Todo)")
        print("2. Verificar Enrutamiento (Show IP Route)")
        print("3. Salir")

        opcion = input("\nSeleccione una opcion: ")

        if opcion == "1":
            desplegar_vpn_completa()
        elif opcion == "2":
            verificar_estado()
        elif opcion == "3":
            print("Saliendo...")
            break
        else:
            print("Opcion no valida.")
