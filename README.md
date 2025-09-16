#  Script2Scene Pro - AI-powered Educational Animation Generator

##  Overview
Transform concepts into visual animations with the power of AI and Manim. Generate educational animations using Streamlit and LangChain models without exposing sensitive API keys.

## Features
- Generate Manim animations from concept descriptions.
- Supports Google and OpenAI models.
- Smart script validation and auto-repair.
- Video caching to improve performance.
- Configurable generation and rendering settings.

##  Setup Instructions

### Prerequisites
- Docker installed on your machine.

### Steps to Run
1. Create a `.env` file with your API key:
    ```text
    API_KEY=your_secret_api_key_here
    ```

2. Build the Docker image:
    ```bash
    docker build -t script2scene-pro .
    ```

3. Run the container, mounting the `.env` file:
    ```bash
    docker run --env-file .env -p 8501:8501 script2scene-pro
    ```

4. Open your browser and navigate to:
    ```
    http://localhost:8501
    ```

## 🔒 Security Note
- The `.env` file is not included in the image and should be mounted at runtime.
- API keys remain private and not baked into the image.

## 📂 Folder Structure

├── app4.py
├── requirements.txt
├── entrypoint.sh
├── Dockerfile
├── .env (local only, never committed)
├── media/
├── cache/
├── README.md
