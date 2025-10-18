document.addEventListener('DOMContentLoaded', function() {
    const barcodeInput = document.getElementById('barcode-input');
    const submitButton = document.getElementById('submit-button');
    const resultDiv = document.getElementById('result');

    submitButton.addEventListener('click', function() {
        const barcodeValue = barcodeInput.value;

        if (barcodeValue) {
            fetch('/cargar_datos', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ barcode: barcodeValue }),
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    resultDiv.innerHTML = 'Data loaded successfully: ' + JSON.stringify(data.result);
                } else {
                    resultDiv.innerHTML = 'Error loading data: ' + data.message;
                }
            })
            .catch(error => {
                resultDiv.innerHTML = 'Error: ' + error.message;
            });
        } else {
            resultDiv.innerHTML = 'Please enter a barcode.';
        }
    });
});