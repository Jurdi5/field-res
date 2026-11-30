#!/usr/bin/env bash
# Crea el dashboard de CloudWatch y las alarmas de errores.
# Requiere haber corrido antes ./infra/crear.sh y ./infra/desplegar.sh
set -euo pipefail
source "$(dirname "$0")/config.sh"

DASHBOARD="${PREFIJO}-dashboard"
FUNCIONES="crear-reserva cancelar-reserva crear-cancha consultas suscribir"

API_ID="$(aws apigatewayv2 get-apis --query "Items[?Name=='${API_NOMBRE}'].ApiId | [0]" --output text)"
if [[ "$API_ID" == "None" || -z "$API_ID" ]]; then
  echo "no existe la API ${API_NOMBRE}, primero corre ./infra/desplegar.sh" >&2
  exit 1
fi

echo "-> alarmas"
ALARMAS=""
for f in $FUNCIONES; do
  nombre="${PREFIJO}-${f}-errores"
  aws cloudwatch put-metric-alarm \
    --alarm-name "$nombre" \
    --alarm-description "La Lambda ${PREFIJO}-${f} tuvo errores en los ultimos 5 minutos" \
    --namespace AWS/Lambda \
    --metric-name Errors \
    --dimensions "Name=FunctionName,Value=${PREFIJO}-${f}" \
    --statistic Sum \
    --period 300 \
    --evaluation-periods 1 \
    --threshold 1 \
    --comparison-operator GreaterThanOrEqualToThreshold \
    --treat-missing-data notBreaching
  ALARMAS="${ALARMAS} arn:aws:cloudwatch:${AWS_REGION}:${ACCOUNT_ID}:alarm:${nombre}"
  echo "   $nombre"
done

nombre="${PREFIJO}-api-5xx"
aws cloudwatch put-metric-alarm \
  --alarm-name "$nombre" \
  --alarm-description "La API ${API_NOMBRE} respondio errores 5xx en los ultimos 5 minutos" \
  --namespace AWS/ApiGateway \
  --metric-name 5xx \
  --dimensions "Name=ApiId,Value=${API_ID}" \
  --statistic Sum \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching
ALARMAS="${ALARMAS} arn:aws:cloudwatch:${AWS_REGION}:${ACCOUNT_ID}:alarm:${nombre}"
echo "   $nombre"

echo "-> dashboard $DASHBOARD"
CUERPO="$(PREFIJO="$PREFIJO" REGION="$AWS_REGION" API_ID="$API_ID" TOPIC="$TOPIC_NOMBRE" \
  FUNCIONES="$FUNCIONES" ALARMAS="$ALARMAS" \
  TABLAS="$TABLA_RESERVAS $TABLA_SLOTS $TABLA_CANCHAS" \
  python3 "$(dirname "$0")/dashboard.py")"
aws cloudwatch put-dashboard --dashboard-name "$DASHBOARD" --dashboard-body "$CUERPO" >/dev/null

echo
echo "Dashboard: https://${AWS_REGION}.console.aws.amazon.com/cloudwatch/home?region=${AWS_REGION}#dashboards/dashboard/${DASHBOARD}"
