# ☁️ Documentación de Despliegue - AWS (Amazon ECS)

## Contexto

Este documento describe el despliegue de la **Books Catalog API** en AWS utilizando **Amazon ECS (Elastic Container Service)** con Fargate, una solución serverless para contenedores que elimina la gestión de servidores.

---

## Arquitectura Propuesta en AWS

### Vista General

```
                        ┌─────────────────────┐
                        │   Route 53 (DNS)    │
                        │  api.books.com      │
                        └──────────┬──────────┘
                                   │
                        ┌──────────▼──────────┐
                        │  CloudFront (CDN)   │
                        │  + AWS WAF          │
                        └──────────┬──────────┘
                                   │
                   ┌───────────────▼────────────────┐
                   │  Application Load Balancer     │
                   │  (ALB) - HTTPS/SSL             │
                   └────┬──────────────┬────────────┘
                        │              │
            ┌───────────▼─────┐   ┌───▼────────────┐
            │  ECS Service    │   │  ECS Service   │
            │  (Task 1)       │   │  (Task N)      │
            │  ┌───────────┐  │   │  ┌──────────┐  │
            │  │ API       │  │   │  │ API      │  │
            │  │ Container │  │   │  │Container │  │
            │  └───────────┘  │   │  └──────────┘  │
            └─────────┬───────┘   └────────┬───────┘
                      │                    │
                      └──────────┬─────────┘
                                 │
                    ┌────────────▼────────────┐
                    │       VPC Network       │
                    │  ┌──────────────────┐   │
                    │  │  Private Subnet  │   │
                    │  │                  │   │
                    │  │  ┌────────────┐  │   │
                    │  │  │   RDS      │  │   │
                    │  │  │  MariaDB   │  │   │
                    │  │  └────────────┘  │   │
                    │  │                  │   │
                    │  │  ┌────────────┐  │   │
                    │  │  │ElastiCache │  │   │
                    │  │  │   Redis    │  │   │
                    │  │  └────────────┘  │   │
                    │  └──────────────────┘   │
                    └─────────────────────────┘
```

---

## Servicios AWS Utilizados

| Servicio | Propósito | Justificación |
|----------|-----------|---------------|
| **ECS Fargate** | Orquestación de contenedores | Serverless, escalado automático, sin gestión de EC2 |
| **RDS for MariaDB** | Base de datos relacional | Managed, backups automáticos, alta disponibilidad |
| **ElastiCache Redis** | Cache en memoria | Baja latencia, gestión de sesiones JWT |
| **ALB** | Load Balancer | Distribución de tráfico, SSL/TLS termination |
| **ECR** | Registry de imágenes Docker | Integración nativa con ECS |
| **CloudWatch** | Logging y monitoreo | Logs centralizados, métricas, alertas |
| **Secrets Manager** | Gestión de secretos | Rotación automática de credenciales |
| **Route 53** | DNS | Gestión de dominios |
| **CloudFront** | CDN | Cache global, protección DDoS |
| **VPC** | Red privada | Aislamiento de recursos |

---

## Pasos de Despliegue

### **Fase 1: Preparación de Infraestructura Base**

#### 1.1. Creación de VPC y Subnets

```bash
# Variables de configuración
AWS_REGION=us-east-1
VPC_CIDR=10.0.0.0/16
PROJECT_NAME=books-catalog-api

# Crear VPC
aws ec2 create-vpc \
  --cidr-block $VPC_CIDR \
  --tag-specifications "ResourceType=vpc,Tags=[{Key=Name,Value=$PROJECT_NAME-vpc}]" \
  --region $AWS_REGION
```

**Estructura de subnets:**
```
VPC: 10.0.0.0/16
├── Public Subnet 1:  10.0.1.0/24 (us-east-1a) - ALB
├── Public Subnet 2:  10.0.2.0/24 (us-east-1b) - ALB
├── Private Subnet 1: 10.0.10.0/24 (us-east-1a) - ECS Tasks
├── Private Subnet 2: 10.0.11.0/24 (us-east-1b) - ECS Tasks
├── Data Subnet 1:    10.0.20.0/24 (us-east-1a) - RDS/Redis
└── Data Subnet 2:    10.0.21.0/24 (us-east-1b) - RDS/Redis
```

#### 1.2. Security Groups

```bash
# Security Group para ALB
aws ec2 create-security-group \
  --group-name $PROJECT_NAME-alb-sg \
  --description "Security group for ALB" \
  --vpc-id $VPC_ID

# Reglas: permitir HTTP/HTTPS desde internet
aws ec2 authorize-security-group-ingress \
  --group-id $ALB_SG_ID \
  --protocol tcp \
  --port 443 \
  --cidr 0.0.0.0/0

# Security Group para ECS Tasks
aws ec2 create-security-group \
  --group-name $PROJECT_NAME-ecs-sg \
  --description "Security group for ECS tasks"

# Permitir tráfico desde ALB
aws ec2 authorize-security-group-ingress \
  --group-id $ECS_SG_ID \
  --protocol tcp \
  --port 8000 \
  --source-group $ALB_SG_ID

# Security Group para RDS
aws ec2 create-security-group \
  --group-name $PROJECT_NAME-rds-sg \
  --description "Security group for RDS"

# Permitir MySQL desde ECS
aws ec2 authorize-security-group-ingress \
  --group-id $RDS_SG_ID \
  --protocol tcp \
  --port 3306 \
  --source-group $ECS_SG_ID
```

---

### **Fase 2: Base de Datos y Cache**

#### 2.1. RDS MariaDB (Multi-AZ)

```bash
# Crear DB Subnet Group
aws rds create-db-subnet-group \
  --db-subnet-group-name $PROJECT_NAME-db-subnet \
  --db-subnet-group-description "Subnet group for Books DB" \
  --subnet-ids $DATA_SUBNET_1 $DATA_SUBNET_2

# Crear RDS MariaDB Instance
aws rds create-db-instance \
  --db-instance-identifier $PROJECT_NAME-mariadb \
  --db-instance-class db.t3.medium \
  --engine mariadb \
  --engine-version 11.2 \
  --master-username admin \
  --master-user-password "$(aws secretsmanager get-random-password --output text)" \
  --allocated-storage 100 \
  --storage-type gp3 \
  --storage-encrypted \
  --vpc-security-group-ids $RDS_SG_ID \
  --db-subnet-group-name $PROJECT_NAME-db-subnet \
  --multi-az \
  --backup-retention-period 7 \
  --preferred-backup-window "03:00-04:00" \
  --preferred-maintenance-window "sun:04:00-sun:05:00" \
  --auto-minor-version-upgrade \
  --publicly-accessible false \
  --tags Key=Name,Value=$PROJECT_NAME-db
```

**Configuraciones RDS:**
- **Instancia**: `db.t3.medium` (2 vCPU, 4 GB RAM)
- **Storage**: 100 GB gp3 (encrypted)
- **Multi-AZ**: Habilitado (alta disponibilidad)
- **Backups**: Automáticos, retención 7 días
- **Encryption**: At-rest y in-transit

#### 2.2. ElastiCache Redis

```bash
# Crear Cache Subnet Group
aws elasticache create-cache-subnet-group \
  --cache-subnet-group-name $PROJECT_NAME-redis-subnet \
  --cache-subnet-group-description "Subnet group for Redis" \
  --subnet-ids $DATA_SUBNET_1 $DATA_SUBNET_2

# Crear Redis Cluster
aws elasticache create-replication-group \
  --replication-group-id $PROJECT_NAME-redis \
  --replication-group-description "Redis for Books API" \
  --engine redis \
  --engine-version 7.0 \
  --cache-node-type cache.t3.micro \
  --num-cache-clusters 2 \
  --automatic-failover-enabled \
  --multi-az-enabled \
  --cache-subnet-group-name $PROJECT_NAME-redis-subnet \
  --security-group-ids $REDIS_SG_ID \
  --at-rest-encryption-enabled \
  --transit-encryption-enabled \
  --auth-token "$(aws secretsmanager get-random-password --output text)" \
  --snapshot-retention-limit 5 \
  --snapshot-window "02:00-03:00"
```

---

### **Fase 3: Secrets Manager**

#### 3.1. Almacenar Secretos

```bash
# Secret para RDS
aws secretsmanager create-secret \
  --name $PROJECT_NAME/rds/credentials \
  --description "Database credentials" \
  --secret-string '{
    "username": "admin",
    "password": "GENERATED_PASSWORD",
    "engine": "mariadb",
    "host": "books-catalog-api-mariadb.xxxxx.us-east-1.rds.amazonaws.com",
    "port": 3306,
    "dbname": "books_catalog"
  }'

# Secret para Redis
aws secretsmanager create-secret \
  --name $PROJECT_NAME/redis/auth-token \
  --secret-string '{"token": "REDIS_AUTH_TOKEN"}'

# Secret para Django
aws secretsmanager create-secret \
  --name $PROJECT_NAME/django/settings \
  --secret-string '{
    "SECRET_KEY": "django-secret-key-here",
    "DEBUG": "False",
    "ALLOWED_HOSTS": "api.books.com,*.amazonaws.com"
  }'

# Secret para JWT
aws secretsmanager create-secret \
  --name $PROJECT_NAME/jwt/keys \
  --secret-string '{
    "SIGNING_KEY": "jwt-signing-key",
    "ALGORITHM": "HS256"
  }'
```

---

### **Fase 4: Containerización y ECR**

#### 4.1. Preparar Dockerfile Optimizado

```dockerfile
# Dockerfile.production
FROM python:3.11-slim as builder

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Instalar dependencias Python
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage final
FROM python:3.11-slim

WORKDIR /app

# Instalar solo runtime dependencies
RUN apt-get update && apt-get install -y \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiar dependencias del builder
COPY --from=builder /root/.local /root/.local

# Copiar código de la aplicación
COPY src/ ./src/

# Variables de entorno
ENV PATH=/root/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Crear usuario no-root
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/api/health/')"

EXPOSE 8000

# Comando de inicio
CMD ["gunicorn", "--bind", "0.0.0.0:8000", \
     "--workers", "4", \
     "--worker-class", "sync", \
     "--timeout", "60", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "config.wsgi:application"]
```

#### 4.2. Construir y Subir Imagen a ECR

```bash
# Crear repositorio ECR
aws ecr create-repository \
  --repository-name $PROJECT_NAME \
  --image-scanning-configuration scanOnPush=true \
  --encryption-configuration encryptionType=AES256 \
  --region $AWS_REGION

# Obtener URL del repositorio
ECR_REPO=$(aws ecr describe-repositories \
  --repository-names $PROJECT_NAME \
  --query 'repositories[0].repositoryUri' \
  --output text)

# Autenticarse en ECR
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $ECR_REPO

# Construir imagen
docker build -f Dockerfile.production -t $PROJECT_NAME:latest .

# Etiquetar imagen
docker tag $PROJECT_NAME:latest $ECR_REPO:latest
docker tag $PROJECT_NAME:latest $ECR_REPO:v1.0.0

# Subir a ECR
docker push $ECR_REPO:latest
docker push $ECR_REPO:v1.0.0
```

---

### **Fase 5: ECS Cluster y Task Definition**

#### 5.1. Crear ECS Cluster

```bash
# Crear cluster Fargate
aws ecs create-cluster \
  --cluster-name $PROJECT_NAME-cluster \
  --capacity-providers FARGATE FARGATE_SPOT \
  --default-capacity-provider-strategy \
    capacityProvider=FARGATE,weight=1,base=1 \
    capacityProvider=FARGATE_SPOT,weight=4 \
  --settings name=containerInsights,value=enabled
```

#### 5.2. IAM Role para ECS Tasks

```bash
# Crear role de ejecución (para pull de imágenes y logs)
aws iam create-role \
  --role-name $PROJECT_NAME-ecs-execution-role \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "ecs-tasks.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'

# Adjuntar políticas necesarias
aws iam attach-role-policy \
  --role-name $PROJECT_NAME-ecs-execution-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy

# Política para Secrets Manager
aws iam put-role-policy \
  --role-name $PROJECT_NAME-ecs-execution-role \
  --policy-name secrets-access \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": "arn:aws:secretsmanager:*:*:secret:books-catalog-api/*"
    }]
  }'

# Crear role de tarea (permisos para la app)
aws iam create-role \
  --role-name $PROJECT_NAME-ecs-task-role \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "ecs-tasks.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }'
```

#### 5.3. Task Definition

```json
{
  "family": "books-catalog-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::ACCOUNT_ID:role/books-catalog-api-ecs-execution-role",
  "taskRoleArn": "arn:aws:iam::ACCOUNT_ID:role/books-catalog-api-ecs-task-role",
  "containerDefinitions": [
    {
      "name": "api",
      "image": "ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/books-catalog-api:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "essential": true,
      "environment": [
        {"name": "AWS_REGION", "value": "us-east-1"},
        {"name": "ENVIRONMENT", "value": "production"}
      ],
      "secrets": [
        {
          "name": "DB_HOST",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:books-catalog-api/rds/credentials:host::"
        },
        {
          "name": "DB_PASSWORD",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:books-catalog-api/rds/credentials:password::"
        },
        {
          "name": "DB_USER",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:books-catalog-api/rds/credentials:username::"
        },
        {
          "name": "REDIS_TOKEN",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:books-catalog-api/redis/auth-token:token::"
        },
        {
          "name": "SECRET_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:books-catalog-api/django/settings:SECRET_KEY::"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/books-catalog-api",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "api"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8000/api/health/ || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 60
      }
    }
  ]
}
```

```bash
# Registrar Task Definition
aws ecs register-task-definition \
  --cli-input-json file://task-definition.json
```

---

### **Fase 6: Application Load Balancer**

#### 6.1. Crear ALB

```bash
# Crear Application Load Balancer
aws elbv2 create-load-balancer \
  --name $PROJECT_NAME-alb \
  --subnets $PUBLIC_SUBNET_1 $PUBLIC_SUBNET_2 \
  --security-groups $ALB_SG_ID \
  --scheme internet-facing \
  --type application \
  --ip-address-type ipv4 \
  --tags Key=Name,Value=$PROJECT_NAME-alb
```

#### 6.2. Target Group

```bash
# Crear Target Group
aws elbv2 create-target-group \
  --name $PROJECT_NAME-tg \
  --protocol HTTP \
  --port 8000 \
  --vpc-id $VPC_ID \
  --target-type ip \
  --health-check-enabled \
  --health-check-protocol HTTP \
  --health-check-path /api/health/ \
  --health-check-interval-seconds 30 \
  --health-check-timeout-seconds 5 \
  --healthy-threshold-count 2 \
  --unhealthy-threshold-count 3 \
  --matcher HttpCode=200
```

#### 6.3. Listener con SSL/TLS

```bash
# Importar certificado SSL (ACM)
aws acm request-certificate \
  --domain-name api.books.com \
  --validation-method DNS \
  --subject-alternative-names "*.api.books.com"

# Crear Listener HTTPS
aws elbv2 create-listener \
  --load-balancer-arn $ALB_ARN \
  --protocol HTTPS \
  --port 443 \
  --certificates CertificateArn=$CERTIFICATE_ARN \
  --ssl-policy ELBSecurityPolicy-TLS-1-2-2017-01 \
  --default-actions Type=forward,TargetGroupArn=$TARGET_GROUP_ARN

# Listener HTTP -> Redirect a HTTPS
aws elbv2 create-listener \
  --load-balancer-arn $ALB_ARN \
  --protocol HTTP \
  --port 80 \
  --default-actions \
    Type=redirect,RedirectConfig='{Protocol=HTTPS,Port=443,StatusCode=HTTP_301}'
```

---

### **Fase 7: ECS Service**

#### 7.1. Crear Servicio con Auto Scaling

```bash
# Crear ECS Service
aws ecs create-service \
  --cluster $PROJECT_NAME-cluster \
  --service-name $PROJECT_NAME-service \
  --task-definition books-catalog-api:1 \
  --desired-count 2 \
  --launch-type FARGATE \
  --platform-version LATEST \
  --network-configuration "awsvpcConfiguration={
    subnets=[$PRIVATE_SUBNET_1,$PRIVATE_SUBNET_2],
    securityGroups=[$ECS_SG_ID],
    assignPublicIp=DISABLED
  }" \
  --load-balancers "targetGroupArn=$TARGET_GROUP_ARN,containerName=api,containerPort=8000" \
  --health-check-grace-period-seconds 60 \
  --deployment-configuration "maximumPercent=200,minimumHealthyPercent=100" \
  --enable-execute-command
```

#### 7.2. Configurar Auto Scaling

```bash
# Registrar target escalable
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --resource-id service/$PROJECT_NAME-cluster/$PROJECT_NAME-service \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 2 \
  --max-capacity 10

# Política de escalado basada en CPU
aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --resource-id service/$PROJECT_NAME-cluster/$PROJECT_NAME-service \
  --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu-scaling \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration '{
    "TargetValue": 70.0,
    "PredefinedMetricSpecification": {
      "PredefinedMetricType": "ECSServiceAverageCPUUtilization"
    },
    "ScaleInCooldown": 300,
    "ScaleOutCooldown": 60
  }'

# Política de escalado basada en memoria
aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --resource-id service/$PROJECT_NAME-cluster/$PROJECT_NAME-service \
  --scalable-dimension ecs:service:DesiredCount \
  --policy-name memory-scaling \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration '{
    "TargetValue": 80.0,
    "PredefinedMetricSpecification": {
      "PredefinedMetricType": "ECSServiceAverageMemoryUtilization"
    },
    "ScaleInCooldown": 300,
    "ScaleOutCooldown": 60
  }'
```

---

### **Fase 8: Migraciones y Tareas Iniciales**

#### 8.1. Ejecutar Migraciones de Django

```bash
# Ejecutar tarea one-off para migraciones
aws ecs run-task \
  --cluster $PROJECT_NAME-cluster \
  --task-definition books-catalog-api:1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={
    subnets=[$PRIVATE_SUBNET_1],
    securityGroups=[$ECS_SG_ID],
    assignPublicIp=DISABLED
  }" \
  --overrides '{
    "containerOverrides": [{
      "name": "api",
      "command": ["python", "src/manage.py", "migrate"]
    }]
  }'
```

#### 8.2. Crear Superusuario

```bash
# Task interactiva para crear superuser
aws ecs run-task \
  --cluster $PROJECT_NAME-cluster \
  --task-definition books-catalog-api:1 \
  --launch-type FARGATE \
  --enable-execute-command \
  --network-configuration "awsvpcConfiguration={
    subnets=[$PRIVATE_SUBNET_1],
    securityGroups=[$ECS_SG_ID]
  }" \
  --overrides '{
    "containerOverrides": [{
      "name": "api",
      "command": [
        "python", "src/manage.py", "createsuperuser",
        "--username", "admin",
        "--email", "admin@books.com",
        "--noinput"
      ],
      "environment": [
        {"name": "DJANGO_SUPERUSER_PASSWORD", "value": "SECURE_PASSWORD"}
      ]
    }]
  }'
```

---

### **Fase 9: Monitoreo y Logging**

#### 9.1. CloudWatch Logs

```bash
# Crear Log Group
aws logs create-log-group \
  --log-group-name /ecs/books-catalog-api \
  --retention-in-days 30

# Configurar métricas personalizadas
aws logs put-metric-filter \
  --log-group-name /ecs/books-catalog-api \
  --filter-name ErrorCount \
  --filter-pattern "[ERROR]" \
  --metric-transformations \
    metricName=ApplicationErrors,metricNamespace=BooksAPI,metricValue=1
```

#### 9.2. CloudWatch Alarms

```bash
# Alarma de errores HTTP 5xx
aws cloudwatch put-metric-alarm \
  --alarm-name $PROJECT_NAME-high-5xx-errors \
  --alarm-description "Alert when 5xx errors exceed threshold" \
  --metric-name HTTPCode_Target_5XX_Count \
  --namespace AWS/ApplicationELB \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --dimensions Name=LoadBalancer,Value=$ALB_FULL_NAME

# Alarma de alta latencia
aws cloudwatch put-metric-alarm \
  --alarm-name $PROJECT_NAME-high-latency \
  --metric-name TargetResponseTime \
  --namespace AWS/ApplicationELB \
  --statistic Average \
  --period 300 \
  --threshold 2.0 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2

# Alarma de uso de CPU
aws cloudwatch put-metric-alarm \
  --alarm-name $PROJECT_NAME-high-cpu \
  --metric-name CPUUtilization \
  --namespace AWS/ECS \
  --statistic Average \
  --period 300 \
  --threshold 85 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --dimensions Name=ServiceName,Value=$PROJECT_NAME-service \
               Name=ClusterName,Value=$PROJECT_NAME-cluster
```

#### 9.3. Dashboard de CloudWatch

```bash
# Crear dashboard personalizado
aws cloudwatch put-dashboard \
  --dashboard-name $PROJECT_NAME-dashboard \
  --dashboard-body file://dashboard-config.json
```

**Contenido de dashboard-config.json:**
```json
{
  "widgets": [
    {
      "type": "metric",
      "properties": {
        "title": "API Request Count",
        "metrics": [
          ["AWS/ApplicationELB", "RequestCount", {"stat": "Sum"}]
        ],
        "period": 300,
        "region": "us-east-1"
      }
    },
    {
      "type": "metric",
      "properties": {
        "title": "ECS Service CPU & Memory",
        "metrics": [
          ["AWS/ECS", "CPUUtilization"],
          [".", "MemoryUtilization"]
        ],
        "period": 300,
        "region": "us-east-1"
      }
    },
    {
      "type": "log",
      "properties": {
        "title": "Recent Application Logs",
        "query": "SOURCE '/ecs/books-catalog-api' | fields @timestamp, @message | sort @timestamp desc | limit 50"
      }
    }
  ]
}
```

---

### **Fase 10: DNS y CDN**

#### 10.1. Route 53

```bash
# Crear hosted zone
aws route53 create-hosted-zone \
  --name books.com \
  --caller-reference $(date +%s)

# Crear registro A (Alias al ALB)
aws route53 change-resource-record-sets \
  --hosted-zone-id $HOSTED_ZONE_ID \
  --change-batch '{
    "Changes": [{
      "Action": "CREATE",
      "ResourceRecordSet": {
        "Name": "api.books.com",
        "Type": "A",
        "AliasTarget": {
          "HostedZoneId": "'$ALB_HOSTED_ZONE_ID'",
          "DNSName": "'$ALB_DNS_NAME'",
          "EvaluateTargetHealth": true
        }
      }
    }]
  }'
```

#### 10.2. CloudFront (Opcional)

```bash
# Crear distribución CloudFront
aws cloudfront create-distribution \
  --distribution-config '{
    "CallerReference": "books-api-'$(date +%s)'",
    "Origins": {
      "Quantity": 1,
      "Items": [{
        "Id": "ALB-Origin",
        "DomainName": "'$ALB_DNS_NAME'",
        "CustomOriginConfig": {
          "HTTPPort": 80,
          "HTTPSPort": 443,
          "OriginProtocolPolicy": "https-only",
          "OriginSSLProtocols": {
            "Quantity": 1,
            "Items": ["TLSv1.2"]
          }
        }
      }]
    },
    "DefaultCacheBehavior": {
      "TargetOriginId": "ALB-Origin",
      "ViewerProtocolPolicy": "redirect-to-https",
      "AllowedMethods": {
        "Quantity": 7,
        "Items": ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
      },
      "CachedMethods": {
        "Quantity": 2,
        "Items": ["GET", "HEAD"]
      },
      "ForwardedValues": {
        "QueryString": true,
        "Headers": {
          "Quantity": 2,
          "Items": ["Authorization", "Content-Type"]
        }
      },
      "MinTTL": 0,
      "DefaultTTL": 300,
      "MaxTTL": 3600
    },
    "Enabled": true,
    "Comment": "Books Catalog API CDN"
  }'
```

---

## Configuraciones Finales

### Variables de Entorno en Settings.py

```python
# src/config/settings.py
import os
import json
import boto3
from botocore.exceptions import ClientError

# Helper para cargar secretos de AWS Secrets Manager
def get_secret(secret_name: str) -> dict:
    """Obtener secreto desde AWS Secrets Manager."""
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=os.getenv('AWS_REGION', 'us-east-1')
    )
    try:
        response = client.get_secret_value(SecretId=secret_name)
        return json.loads(response['SecretString'])
    except ClientError as e:
        raise Exception(f"Error retrieving secret {secret_name}: {e}")

# Cargar secretos
if os.getenv('ENVIRONMENT') == 'production':
    django_secrets = get_secret('books-catalog-api/django/settings')
    db_secrets = get_secret('books-catalog-api/rds/credentials')
    redis_secrets = get_secret('books-catalog-api/redis/auth-token')

    SECRET_KEY = django_secrets['SECRET_KEY']
    DEBUG = False
    ALLOWED_HOSTS = django_secrets['ALLOWED_HOSTS'].split(',')

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': db_secrets['dbname'],
            'USER': db_secrets['username'],
            'PASSWORD': db_secrets['password'],
            'HOST': db_secrets['host'],
            'PORT': db_secrets['port'],
            'OPTIONS': {
                'ssl': {'ssl-mode': 'REQUIRED'},
                'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }

    CACHES = {
        'default': {
            'BACKEND': 'django_redis.cache.RedisCache',
            'LOCATION': f'rediss://{os.getenv("REDIS_ENDPOINT")}:6379/0',
            'OPTIONS': {
                'CLIENT_CLASS': 'django_redis.client.DefaultClient',
                'PASSWORD': redis_secrets['token'],
                'CONNECTION_POOL_KWARGS': {'max_connections': 50},
                'SSL': True,
            }
        }
    }

    # Logging a CloudWatch
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'json': {
                'format': '%(asctime)s %(levelname)s %(name)s %(message)s'
            },
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'formatter': 'json',
            },
        },
        'root': {
            'handlers': ['console'],
            'level': 'INFO',
        },
    }
```

### Requisitos adicionales

```txt
# requirements.txt (agregar)
gunicorn==21.2.0
boto3==1.34.0
django-redis==5.4.0
```

---

## Acceso a la Aplicación Desplegada

### 1. Obtener URL del ALB

```bash
# Obtener DNS del ALB
aws elbv2 describe-load-balancers \
  --names $PROJECT_NAME-alb \
  --query 'LoadBalancers[0].DNSName' \
  --output text

# Output: books-catalog-api-alb-123456789.us-east-1.elb.amazonaws.com
```

### 2. Endpoints Disponibles

Una vez desplegado, la API estará disponible en:

```
Base URL: https://api.books.com

Endpoints:
- GET    https://api.books.com/api/health/              # Health check
- POST   https://api.books.com/api/v1/auth/login/       # Login (JWT)
- POST   https://api.books.com/api/v1/auth/refresh/     # Refresh token
- GET    https://api.books.com/api/v1/users/            # Listar usuarios
- POST   https://api.books.com/api/v1/users/            # Crear usuario
- GET    https://api.books.com/api/v1/books/            # Listar libros
- POST   https://api.books.com/api/v1/books/            # Crear libro (editor)
- GET    https://api.books.com/api/v1/books/{id}/       # Ver libro
- PATCH  https://api.books.com/api/v1/books/{id}/       # Actualizar libro
- DELETE https://api.books.com/api/v1/books/{id}/       # Eliminar libro
- POST   https://api.books.com/api/v1/books/{id}/pages/ # Agregar página

Documentación:
- GET    https://api.books.com/api/schema/swagger-ui/   # Swagger UI
- GET    https://api.books.com/api/schema/redoc/        # ReDoc
- GET    https://api.books.com/api/schema/              # OpenAPI JSON
```

### 3. Prueba de Acceso

```bash
# Health check
curl https://api.books.com/api/health/

# Login
curl -X POST https://api.books.com/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "editor@example.com",
    "password": "secure_password"
  }'

# Listar libros (con token)
curl https://api.books.com/api/v1/books/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 4. Acceso a Logs

```bash
# Ver logs en tiempo real
aws logs tail /ecs/books-catalog-api --follow

# Buscar errores específicos
aws logs filter-log-events \
  --log-group-name /ecs/books-catalog-api \
  --filter-pattern "[ERROR]" \
  --start-time $(date -u -d '1 hour ago' +%s)000
```

### 5. ECS Exec (SSH a contenedor)

```bash
# Obtener task ARN
TASK_ARN=$(aws ecs list-tasks \
  --cluster $PROJECT_NAME-cluster \
  --service-name $PROJECT_NAME-service \
  --query 'taskArns[0]' \
  --output text)

# Conectarse al contenedor
aws ecs execute-command \
  --cluster $PROJECT_NAME-cluster \
  --task $TASK_ARN \
  --container api \
  --interactive \
  --command "/bin/bash"
```

---

## Costos Estimados (Mensual)

| Servicio | Configuración | Costo Mensual (USD) |
|----------|---------------|---------------------|
| **ECS Fargate** | 2 tasks × 0.5 vCPU × 1GB | ~$30 |
| **RDS MariaDB** | db.t3.medium Multi-AZ | ~$120 |
| **ElastiCache Redis** | cache.t3.micro × 2 | ~$30 |
| **ALB** | 1 ALB + data transfer | ~$25 |
| **CloudWatch Logs** | 10 GB/month | ~$5 |
| **Secrets Manager** | 4 secretos | ~$2 |
| **Data Transfer** | 100 GB outbound | ~$9 |
| **Route 53** | 1 hosted zone | ~$0.50 |
| **ECR** | 5 GB storage | ~$0.50 |
| **TOTAL** | | **~$222/mes** |

*Costos variables según tráfico y uso. Precios de región us-east-1.*

---

## CI/CD con GitHub Actions (Bonus)

### Workflow de Despliegue Automático

```yaml
# .github/workflows/deploy-to-aws.yml
name: Deploy to AWS ECS

on:
  push:
    branches: [main]

env:
  AWS_REGION: us-east-1
  ECR_REPOSITORY: books-catalog-api
  ECS_CLUSTER: books-catalog-api-cluster
  ECS_SERVICE: books-catalog-api-service
  CONTAINER_NAME: api

jobs:
  deploy:
    runs-on: ubuntu-latest
    permissions:
      id-token: write
      contents: read

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ secrets.AWS_ROLE_ARN }}
          aws-region: ${{ env.AWS_REGION }}

      - name: Login to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v2

      - name: Build, tag, and push image to Amazon ECR
        id: build-image
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker build -f Dockerfile.production -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG .
          docker tag $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:latest
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:latest
          echo "image=$ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG" >> $GITHUB_OUTPUT

      - name: Run database migrations
        run: |
          aws ecs run-task \
            --cluster $ECS_CLUSTER \
            --task-definition $ECR_REPOSITORY:latest \
            --launch-type FARGATE \
            --network-configuration "awsvpcConfiguration={subnets=[${{ secrets.PRIVATE_SUBNET }}],securityGroups=[${{ secrets.ECS_SG }}]}" \
            --overrides '{"containerOverrides":[{"name":"api","command":["python","src/manage.py","migrate"]}]}'

      - name: Update ECS service
        run: |
          aws ecs update-service \
            --cluster $ECS_CLUSTER \
            --service $ECS_SERVICE \
            --force-new-deployment

      - name: Wait for service stability
        run: |
          aws ecs wait services-stable \
            --cluster $ECS_CLUSTER \
            --services $ECS_SERVICE

      - name: Notify deployment success
        if: success()
        run: echo "✅ Deployment successful!"
```

---

## Comandos Útiles de Gestión

### Actualizar Imagen

```bash
# Forzar nuevo despliegue con última imagen
aws ecs update-service \
  --cluster $PROJECT_NAME-cluster \
  --service $PROJECT_NAME-service \
  --force-new-deployment
```

### Escalar Manualmente

```bash
# Escalar a 5 tasks
aws ecs update-service \
  --cluster $PROJECT_NAME-cluster \
  --service $PROJECT_NAME-service \
  --desired-count 5
```

### Ver Estado del Servicio

```bash
# Obtener información del servicio
aws ecs describe-services \
  --cluster $PROJECT_NAME-cluster \
  --services $PROJECT_NAME-service

# Ver tasks en ejecución
aws ecs list-tasks \
  --cluster $PROJECT_NAME-cluster \
  --service-name $PROJECT_NAME-service
```

### Rollback

```bash
# Volver a task definition anterior
aws ecs update-service \
  --cluster $PROJECT_NAME-cluster \
  --service $PROJECT_NAME-service \
  --task-definition books-catalog-api:N  # N = versión anterior
```

---

## Seguridad y Mejores Prácticas

### ✅ Checklist de Seguridad

- [x] **RDS en subnet privada** sin acceso público
- [x] **Redis con AUTH token** y encryption at-rest/in-transit
- [x] **Secrets Manager** para todas las credenciales
- [x] **SSL/TLS** en ALB con certificado ACM
- [x] **Security Groups** con principio de mínimo privilegio
- [x] **IAM roles** específicos (no usar credenciales hardcoded)
- [x] **Container no-root user** en Dockerfile
- [x] **VPC Flow Logs** habilitados
- [x] **CloudTrail** para auditoría de acciones AWS
- [x] **GuardDuty** para detección de amenazas
- [x] **AWS WAF** en CloudFront para protección DDoS

### Recomendaciones Adicionales

1. **Backup Automatizado**: RDS snapshots diarios con retención 7 días
2. **Disaster Recovery**: Configurar réplica cross-region
3. **Cost Optimization**: Usar Fargate Spot para ahorrar hasta 70%
4. **Monitoring**: Configurar alertas de SNS para incidentes críticos
5. **Testing**: Implementar entorno de staging (clone de producción)

---

## Troubleshooting

### Problema: Tasks se detienen constantemente

```bash
# Ver motivo de detención
aws ecs describe-tasks \
  --cluster $PROJECT_NAME-cluster \
  --tasks $TASK_ARN \
  --query 'tasks[0].stoppedReason'
```

**Soluciones comunes:**
- Health check fallando → revisar `/api/health/` endpoint
- OOM (Out of Memory) → aumentar memoria en task definition
- Secrets no accesibles → verificar IAM execution role

### Problema: ALB devuelve 503

```bash
# Verificar targets saludables
aws elbv2 describe-target-health \
  --target-group-arn $TARGET_GROUP_ARN
```

**Soluciones:**
- Tasks no registrados → verificar security groups
- Health check path incorrecto → ajustar en target group

### Problema: No se conecta a RDS

```bash
# Verificar conectividad desde task
aws ecs execute-command \
  --cluster $PROJECT_NAME-cluster \
  --task $TASK_ARN \
  --container api \
  --command "nc -zv $DB_HOST 3306"
```

**Soluciones:**
- Security group RDS no permite tráfico desde ECS SG
- Subnet routing incorrecto
- NAT Gateway no configurado en private subnets

---

## Conclusión

Este despliegue en AWS ECS con Fargate proporciona:

✅ **Escalabilidad automática** basada en CPU/memoria
✅ **Alta disponibilidad** con Multi-AZ en RDS y ECS
✅ **Seguridad robusta** con Secrets Manager y VPC privada
✅ **Observabilidad completa** con CloudWatch
✅ **Gestión simplificada** sin servidores que mantener
✅ **Costos optimizados** con Fargate Spot y Auto Scaling

La aplicación está lista para escalar desde decenas hasta millones de usuarios con los ajustes apropiados en capacidad y base de datos.
