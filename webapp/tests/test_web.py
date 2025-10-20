import unittest
from webapp.app import app as web_app

class WebAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = web_app.test_client()
        self.app.testing = True

    def test_index_page(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Barcode Reader', response.data)

    # Nota: no existe endpoint '/cargar_datos'; las rutas disponibles son '/' y '/scan'.
    def test_scan_missing_barcode(self):
        response = self.app.post('/scan', json={})
        self.assertEqual(response.status_code, 400)

if __name__ == '__main__':
    unittest.main()