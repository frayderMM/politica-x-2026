# Configuracion de cuentas para twscrape

`twscrape` requiere cuentas activas de X/Twitter para realizar las consultas. Estas cuentas deberian ser cuentas dedicadas para scraping (no las cuentas personales del equipo).

## 1. Anadir cuentas (CLI)

```bash
# Anadir una cuenta
twscrape add_accounts cuentas.txt username:password:email:email_password

# Donde cuentas.txt tiene el formato (una linea por cuenta):
# usuario1:contrasena1:correo1@dominio.com:contrasena_correo1
# usuario2:contrasena2:correo2@dominio.com:contrasena_correo2
```

## 2. Login

```bash
twscrape login_accounts
```

## 3. Verificar

```bash
twscrape accounts
```

## 4. Buenas practicas

- Usar minimo 3 cuentas para rotacion.
- Espaciar las consultas (rate limit en configuracion).
- No usar cuentas personales.
- Almacenar `accounts.db` fuera del repositorio (ya esta en `.gitignore`).
