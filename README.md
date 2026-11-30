# Field Res

Plataforma de reservas en linea para canchas de padel. Centraliza la disponibilidad de las canchas, evita dobles reservas y notifica por correo cuando una reserva se confirma o se cancela.

Proyecto Integrador de Desarrollo en la Nube, ITESO, otono 2026.

| Integrante | Responsabilidad |
|------------|-----------------|
| Yair Emmanuel Arias Madera | Flujo 1: crear reserva + frontend |
| Jorge Eduardo Urdiales | Flujo 2: cancelar reserva + CI/CD |
| Carlos Francisco Cervantes Escatell | Flujo 3: administracion de canchas + monitoreo |

## Arquitectura

```
 navegador ──> S3 (sitio estatico)
     │
     └──> API Gateway (HTTP API)
             ├── POST   /reservas                          -> Lambda fieldres-crear-reserva
             ├── GET    /reservas?userId=                  -> Lambda fieldres-consultas
             ├── GET    /canchas                           -> Lambda fieldres-consultas
             ├── POST   /canchas                           -> Lambda fieldres-crear-cancha
             ├── GET    /canchas/{canchaId}/disponibilidad -> Lambda fieldres-consultas
             ├── DELETE /reservas/{reservaId}              -> Lambda fieldres-cancelar-reserva
             └── POST   /suscripciones                     -> Lambda fieldres-suscribir
                                │
          DynamoDB (reservas, slots, canchas)   SNS reservas-eventos ──> correo
          S3 fieldres-fotos (fotos de canchas)
```

| Servicio | Uso |
|----------|-----|
| Lambda | Logica de cada flujo, se paga por invocacion |
| API Gateway (HTTP API) | Expone las Lambdas como endpoints REST con CORS |
| DynamoDB | Reservas, horarios ocupados (slots) y canchas |
| SNS | Notificaciones por correo de reservas confirmadas y canceladas |
| S3 | Sitio estatico del frontend y fotos de las canchas |
| CloudWatch | Logs de las Lambdas, dashboard y alarmas de errores |

## Estructura

```
backend/     Lambdas en Python 3.12
frontend/    Sitio estatico (HTML, CSS y JS sin dependencias)
infra/       Scripts en bash para crear la infraestructura, desplegar y monitorear
local/       Servidor para correr todo en local con AWS simulado
tests/       Pruebas con pytest + moto
docs/        Documentacion de cada flujo
```

## Desplegar en AWS Academy

Los scripts estan pensados para correr en la terminal del Learner Lab, que ya tiene las credenciales configuradas. Usan el rol `LabRole` porque en Academy no se pueden crear roles de IAM, y la region `us-east-1`.

1. Iniciar el lab (Start Lab), esperar a que el indicador este en verde y abrir la terminal.

2. Verificar la cuenta y que exista el rol del lab:

   ```bash
   aws sts get-caller-identity
   aws iam get-role --role-name LabRole --query Role.Arn --output text
   ```

3. Clonar el repo (cambiar la rama si se quiere probar otra):

   ```bash
   git clone https://github.com/Jurdi5/field-res.git
   cd field-res
   ```

4. Crear la infraestructura base (tablas, topico SNS, buckets y canchas de ejemplo). Si ya existia de antes, hay que correrlo otra vez para que las fotos de las canchas sean visibles:

   ```bash
   bash infra/crear.sh
   ```

5. Desplegar las Lambdas, la API y el frontend:

   ```bash
   bash infra/desplegar.sh
   ```

   Al final imprime la URL de la API y la del frontend. Del frontend salen dos: la de HTTPS y la del sitio web de S3 (solo HTTP). Algunas redes, como la de la universidad, cortan HTTP; en ese caso usar la de HTTPS.

6. Probar que la API responde (cambiar `<API>` por la URL del paso anterior):

   ```bash
   curl -s <API>/canchas
   ```

7. Abrir la URL del frontend, entrar con un correo y dar clic en **Activar avisos**. AWS manda un correo de confirmacion y hay que dar clic en **Confirm subscription**, si no, no llegan las notificaciones.

### Monitoreo

Crea el dashboard `fieldres-dashboard` en CloudWatch y una alarma de errores por cada Lambda y otra para los errores 5xx de la API:

```bash
bash infra/monitoreo.sh
```

Al final imprime la liga del dashboard. Tiene invocaciones, errores y duracion de cada Lambda, peticiones y latencia de la API, correos de SNS, consumo de DynamoDB y el estado de las alarmas. Las alarmas no mandan correo, solo cambian de estado en la consola. Se puede correr varias veces.

### Actualizar

Lo que crea `crear.sh` se queda entre sesiones del lab. Para subir cambios de codigo:

```bash
cd field-res
git pull
bash infra/desplegar.sh
```

Los dos scripts se pueden correr varias veces sin romper nada.

### Borrar todo

```bash
bash infra/borrar.sh
```

### Problemas comunes

- **Las credenciales expiraron:** la sesion del lab dura unas 4 horas. Hay que volver a dar Start Lab y abrir una terminal nueva.
- **`AccessDenied` al crear un rol:** en Academy no se pueden crear roles; los scripts ya usan `LabRole`.
- **No llegan los correos:** revisar spam y que la suscripcion este confirmada.

### Variables

Se definen en `infra/config.sh`. Las que se pueden sobreescribir al correr los scripts:

| Variable | Default |
|----------|---------|
| `AWS_REGION` | `us-east-1` |
| `PREFIJO` | `fieldres` |
| `ROLE_ARN` | `arn:aws:iam::<cuenta>:role/LabRole` |

## Correr en local

No necesita cuenta de AWS, DynamoDB, SNS y S3 se simulan con moto. Los datos viven en memoria y se pierden al detener el servidor.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python local/servidor.py
```

Abrir http://localhost:8000

Pruebas:

```bash
pytest -q
```

## Flujos

- [Flujo 1: crear reserva](docs/flujo1-crear-reserva.md)
- [Flujo 2: cancelar reserva](docs/flujo2-cancelar-reserva.md)
- [Flujo 3: alta de canchas con fotos](docs/flujo3-alta-canchas.md)

## Estado

| Componente | Estado |
|------------|--------|
| Infraestructura base (scripts bash) | listo |
| Flujo 1: crear reserva, disponibilidad, mis reservas | listo |
| Frontend en S3 | listo |
| Suscripcion por correo (SNS) | listo |
| Flujo 2: cancelar reserva | listo |
| Flujo 3: alta de canchas con fotos | listo |
| CI/CD con GitHub Actions | pendiente |
| Monitoreo: dashboard y alarmas en CloudWatch | listo |
