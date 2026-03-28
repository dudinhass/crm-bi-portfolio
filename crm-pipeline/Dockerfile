# Usamos a imagem oficial do Playwright que já tem TUDO instalado e configurado
FROM mcr.microsoft.com/playwright/python:v1.44.0-jammy

# 1. Definir diretório de trabalho
WORKDIR /app

# 2. Impedir que o Python crie arquivos .pyc e garantir logs em tempo real
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Instalar as dependências do seu projeto (Pandas, etc)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copiar o código da aplicação
COPY src/ ./src/

# 5. Criar a pasta onde o banco de dados será salvo
RUN mkdir -p /app/data && chmod 777 /app/data

# 6. Definir o caminho do Python
ENV PYTHONPATH=/app/src

# O comando para rodar o robô
CMD ["python", "src/pipeline.py"]