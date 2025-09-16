#!/bin/bash

# Load environment variables from .env file at runtime
if [ -f .env ]; then
    export $(cat .env | xargs)
fi

# Start the Streamlit app
streamlit run app4.py --server.port=80 --server.address=0.0.0.0
