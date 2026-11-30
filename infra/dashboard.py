"""Arma el JSON del dashboard de CloudWatch. Lo usa infra/monitoreo.sh."""
import json
import os

PREFIJO = os.environ["PREFIJO"]
REGION = os.environ["REGION"]
API_ID = os.environ["API_ID"]
TOPIC = os.environ["TOPIC"]
FUNCIONES = os.environ["FUNCIONES"].split()
TABLAS = os.environ["TABLAS"].split()
ALARMAS = os.environ["ALARMAS"].split()

widgets = []
y = 0


def texto(md, alto=2):
    global y
    widgets.append({"type": "text", "x": 0, "y": y, "width": 24, "height": alto, "properties": {"markdown": md}})
    y += alto


def fila(*graficas, alto=6):
    global y
    ancho = 24 // len(graficas)
    for i, props in enumerate(graficas):
        widgets.append({
            "type": "metric", "x": i * ancho, "y": y, "width": ancho, "height": alto,
            "properties": {"region": REGION, "view": "timeSeries", "period": 300, **props},
        })
    y += alto


def por_lambda(metrica, stat):
    return [["AWS/Lambda", metrica, "FunctionName", f"{PREFIJO}-{f}", {"label": f, "stat": stat}] for f in FUNCIONES]


texto("# Field Res\nLambdas, API, notificaciones y tablas del proyecto. Periodo de 5 minutos.")

fila(
    {"title": "Invocaciones por Lambda", "stat": "Sum", "metrics": por_lambda("Invocations", "Sum")},
    {"title": "Errores por Lambda", "stat": "Sum", "metrics": por_lambda("Errors", "Sum")},
)
fila(
    {"title": "Duracion promedio por Lambda (ms)", "stat": "Average", "metrics": por_lambda("Duration", "Average")},
    {"title": "Peticiones a la API", "stat": "Sum", "metrics": [
        ["AWS/ApiGateway", "Count", "ApiId", API_ID, {"label": "peticiones"}],
        ["AWS/ApiGateway", "4xx", "ApiId", API_ID, {"label": "4xx (datos invalidos, horario ocupado)"}],
        ["AWS/ApiGateway", "5xx", "ApiId", API_ID, {"label": "5xx (errores del servidor)"}],
    ]},
)
fila(
    {"title": "Latencia de la API (ms)", "stat": "Average", "metrics": [
        ["AWS/ApiGateway", "Latency", "ApiId", API_ID, {"label": "promedio", "stat": "Average"}],
        ["AWS/ApiGateway", "Latency", "ApiId", API_ID, {"label": "p95", "stat": "p95"}],
    ]},
    {"title": "Correos de SNS", "stat": "Sum", "metrics": [
        ["AWS/SNS", "NumberOfMessagesPublished", "TopicName", TOPIC, {"label": "eventos publicados"}],
        ["AWS/SNS", "NumberOfNotificationsDelivered", "TopicName", TOPIC, {"label": "correos entregados"}],
        ["AWS/SNS", "NumberOfNotificationsFailed", "TopicName", TOPIC, {"label": "correos fallidos"}],
    ]},
)
fila(
    {"title": "DynamoDB: lecturas consumidas", "stat": "Sum", "metrics": [
        ["AWS/DynamoDB", "ConsumedReadCapacityUnits", "TableName", t, {"label": t}] for t in TABLAS
    ]},
    {"title": "DynamoDB: escrituras consumidas", "stat": "Sum", "metrics": [
        ["AWS/DynamoDB", "ConsumedWriteCapacityUnits", "TableName", t, {"label": t}] for t in TABLAS
    ]},
)
widgets.append({
    "type": "alarm", "x": 0, "y": y, "width": 24, "height": 3,
    "properties": {"title": "Alarmas", "alarms": ALARMAS},
})

print(json.dumps({"widgets": widgets}))
