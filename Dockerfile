#Python 3.10
FROM python:3.10-slim

# Imposta la cartella di lavoro dentro il container
WORKDIR /app

# Evita che Python generi file .pyc (risparmia spazio)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Installa le dipendenze di sistema necessarie per psycopg2 (PostgreSQL)
RUN apt-get update \
    && apt-get install -y gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copia solo il file dei requisiti e installa le librerie
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia tutto il resto del codice sorgente nel container
COPY . .

# Esponi la porta usata da Flask
EXPOSE 5000

# Il comando per avviare l'app 
CMD ["python", "run.py"]