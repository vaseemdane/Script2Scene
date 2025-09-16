FROM python:3.11-slim

WORKDIR /app

# Copy only requirements first to utilize Docker cache
COPY requirements.txt .

# Install dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy source code (without .env)
COPY . .

# Expose Streamlit port
EXPOSE 80

# Use an entrypoint script to load .env at runtime
ENTRYPOINT ["./entrypoint.sh"]
