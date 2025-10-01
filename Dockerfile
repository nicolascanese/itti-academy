# Imagen base
FROM python:3.11-slim

# Directorio de trabajo
WORKDIR /app

# Evitar .pyc y logs bufferizados
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    build-essential \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar archivos del proyecto
COPY pyproject.toml .
COPY README.md .
COPY ./src ./src

# Instalar dependencias

RUN pip install -e .


# Exponer puerto para API
EXPOSE 8000

# Comando para iniciar la aplicación
CMD ["python", "-m", "itti_academy"]
