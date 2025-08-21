import os
from dotenv import load_dotenv

# Load environment variables BEFORE any other imports
load_dotenv()

import gradio as gr
from ui.gradio_interface import create_gradio_interface

def main():
    # Load environment variables from .env file
    print("Starting Invoice Tracker...")
    print("Hello, World!")  # Example functionality: print a greeting message
    # print("this is the api key: ", os.getenv("GOOGLE_API_KEY"))
    google_api_key = os.getenv("GOOGLE_API_KEY")
    interface = create_gradio_interface()
    interface.launch()

if __name__ == "__main__":
    main()