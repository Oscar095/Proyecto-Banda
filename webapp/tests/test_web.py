import unittest
from flask import Flask
from routes.web import app as web_app

class WebAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = web_app.test_client()
        self.app.testing = True

    def test_index_page(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Barcode Reader', response.data)

    def test_cargar_datos(self):
        # Simulate a barcode read and test the cargar_datos function
        barcode_data = {'barcode': '1234567890123'}
        response = self.app.post('/cargar_datos', json=barcode_data)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Data loaded successfully', response.data)

if __name__ == '__main__':
    unittest.main()