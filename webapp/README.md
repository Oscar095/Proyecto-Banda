# Flask Barcode Application

This project is a Flask web application that provides a visual interface for reading barcodes and executing the `cargar_datos` function from the `main.py` file.

## Project Structure

```
flask-barcode-app
├── app.py               # Entry point of the Flask application
├── main.py              # Contains the main logic and cargar_datos function
├── requirements.txt     # Lists project dependencies
├── README.md            # Documentation for the project
├── config.py            # Configuration settings for the Flask app
├── routes               # Package for organizing route-related code
│   ├── __init__.py
│   └── web.py           # Defines web routes for the application
├── templates            # HTML templates for the application
│   ├── base.html        # Base HTML template
│   └── index.html       # Main HTML template for barcode reading
├── static               # Static files (CSS, JS)
│   ├── css
│   │   └── styles.css    # CSS styles for the application
│   └── js
│       └── barcode.js     # JavaScript for barcode scanning
└── tests                # Unit tests for the application
    └── test_web.py      # Tests for web routes
```

## Setup Instructions

1. **Clone the repository**:
   ```
   git clone <repository-url>
   cd flask-barcode-app
   ```

2. **Create a virtual environment**:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install dependencies**:
   ```
   pip install -r requirements.txt
   ```

4. **Run the application**:
   ```
   python app.py
   ```

5. **Access the application**:
   Open your web browser and go to `http://127.0.0.1:5000`.

## Usage Guidelines

- Use the interface on the main page to scan barcodes.
- The application will automatically execute the `cargar_datos` function upon reading a barcode.
- Ensure your barcode scanner is properly configured to work with the web interface.

## Contributing

Feel free to submit issues or pull requests for improvements or bug fixes.