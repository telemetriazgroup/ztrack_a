import json
from datetime import datetime
from typing import Dict, List, Any, Optional

class ProcesadorDatosChart:
    """
    Clase para procesar datos de sensores y prepararlos para Chart.js
    con mapeo personalizado de nombres de campos
    """
    
    def __init__(self):
        # Mapeo predeterminado de campos ST con nombres descriptivos
        self.mapeo_campos = {
            'st_1': 'Sensor Principal',
            'st_2': 'Sensor O₂',
            'st_3': 'Sensor CO₂',
            'st_4': 'Control Temp',
            'st_5': 'Presión Entrada',
            'st_6': 'Presión Salida',
            'st_7': 'Flujo',
            'st_8': 'Humedad 1',
            'st_9': 'Humedad 2',
            'st_10': 'Sistema Activo',
            'st_11': 'Modo Control',
            'st_12': 'Estado Válvula',
            'st_13': 'Alarma',
            'st_14': 'Error',
            'st_15': 'Reserva'
        }
        
        # Configuración de colores para cada serie
        self.colores_predeterminados = [
            'rgba(255, 99, 132, 1)',    # Rojo
            'rgba(54, 162, 235, 1)',    # Azul
            'rgba(255, 206, 86, 1)',     # Amarillo
            'rgba(75, 192, 192, 1)',     # Verde agua
            'rgba(153, 102, 255, 1)',    # Morado
            'rgba(255, 159, 64, 1)',     # Naranja
            'rgba(199, 199, 199, 1)',    # Gris
            'rgba(83, 102, 255, 1)',     # Azul índigo
            'rgba(255, 99, 255, 1)',     # Rosa
            'rgba(99, 255, 132, 1)',     # Verde claro
            'rgba(255, 206, 186, 1)',    # Durazno
            'rgba(175, 192, 92, 1)',     # Verde oliva
            'rgba(255, 99, 99, 1)',      # Rojo claro
            'rgba(99, 99, 255, 1)',      # Azul claro
            'rgba(255, 255, 99, 1)'      # Amarillo claro
        ]
    
    def procesar_datos(self, 
                       data: List[Dict], 
                       campos_a_graficar: List[str] = None,
                       mapeo_personalizado: Dict[str, str] = None,
                       formato_tiempo: str = '%H:%M:%S') -> Dict[str, Any]:
        """
        Procesa los datos y los prepara para Chart.js
        
        Args:
            data: Lista de diccionarios con los datos
            campos_a_graficar: Lista de campos ST a incluir (ej: ['st_2', 'st_5', 'st_8'])
            mapeo_personalizado: Diccionario para sobrescribir nombres (ej: {'st_2': 'Mi Sensor O2'})
            formato_tiempo: Formato para las etiquetas de tiempo
            
        Returns:
            Diccionario listo para Chart.js
        """
        
        if not data:
            return self._generar_estructura_vacia()
        
        # Si no se especifican campos, usar todos excepto 'fecha'
        if campos_a_graficar is None:
            campos_a_graficar = [key for key in data[0].keys() if key != 'fecha']
        
        # Actualizar mapeo con personalización si existe
        mapeo_actual = self.mapeo_campos.copy()
        if mapeo_personalizado:
            mapeo_actual.update(mapeo_personalizado)
        
        # Ordenar datos por fecha
        data_ordenada = sorted(data, key=lambda x: x['fecha'])
        
        # Extraer etiquetas de tiempo
        labels = []
        for item in data_ordenada:
            try:
                fecha = datetime.fromisoformat(item['fecha'].replace('Z', '+00:00'))
                labels.append(fecha.strftime(formato_tiempo))
            except:
                labels.append(item['fecha'])
        
        # Crear datasets para cada campo
        datasets = []
        for idx, campo in enumerate(campos_a_graficar):
            if campo in data[0]:  # Verificar que el campo existe
                # Obtener nombre descriptivo
                nombre_campo = mapeo_actual.get(campo, campo)
                
                # Extraer valores
                valores = [item.get(campo, None) for item in data_ordenada]
                
                # Color para este dataset
                color = self.colores_predeterminados[idx % len(self.colores_predeterminados)]
                color_borde = color.replace('1)', '0.2)')  # Versión transparente
                
                dataset = {
                    'label': nombre_campo,
                    'data': valores,
                    'borderColor': color,
                    'backgroundColor': color_borde,
                    'borderWidth': 2,
                    'fill': False,
                    'tension': 0.1,  # Suavizado de línea
                    'pointRadius': 3,
                    'pointHoverRadius': 5
                }
                
                datasets.append(dataset)
        
        # Estructura final para Chart.js
        chart_data = {
            'type': 'line',
            'data': {
                'labels': labels,
                'datasets': datasets
            },
            'options': self._generar_opciones_chart()
        }
        
        return chart_data
    
    def procesar_multiples_graficos(self, 
                                   data: List[Dict],
                                   configuracion_graficos: List[Dict]) -> List[Dict]:
        """
        Genera múltiples gráficos con diferentes configuraciones
        
        Args:
            data: Lista de datos
            configuracion_graficos: Lista de configuraciones, cada una con:
                - 'campos': Lista de campos a graficar
                - 'titulo': Título del gráfico
                - 'mapeo': Mapeo personalizado de nombres
                - 'tipo': Tipo de gráfico ('line', 'bar', etc.)
                
        Returns:
            Lista de configuraciones de Chart.js
        """
        graficos = []
        
        for config in configuracion_graficos:
            chart_data = self.procesar_datos(
                data=data,
                campos_a_graficar=config.get('campos'),
                mapeo_personalizado=config.get('mapeo')
            )
            
            # Personalizar tipo y título
            chart_data['type'] = config.get('tipo', 'line')
            if 'titulo' in config:
                chart_data['options']['plugins']['title']['text'] = config['titulo']
            
            graficos.append(chart_data)
        
        return graficos
    
    def obtener_estadisticas(self, data: List[Dict], campo: str) -> Dict[str, float]:
        """
        Calcula estadísticas básicas para un campo específico
        
        Args:
            data: Lista de datos
            campo: Nombre del campo a analizar
            
        Returns:
            Diccionario con estadísticas (min, max, promedio, último)
        """
        valores = [item.get(campo, 0) for item in data if campo in item]
        
        if not valores:
            return {'min': 0, 'max': 0, 'promedio': 0, 'ultimo': 0}
        
        return {
            'min': min(valores),
            'max': max(valores),
            'promedio': sum(valores) / len(valores),
            'ultimo': valores[-1] if valores else 0
        }
    
    def _generar_opciones_chart(self) -> Dict[str, Any]:
        """Genera las opciones predeterminadas para Chart.js"""
        return {
            'responsive': True,
            'maintainAspectRatio': False,
            'plugins': {
                'title': {
                    'display': True,
                    'text': 'Monitoreo de Sensores'
                },
                'legend': {
                    'display': True,
                    'position': 'top'
                },
                'tooltip': {
                    'mode': 'index',
                    'intersect': False
                }
            },
            'scales': {
                'x': {
                    'display': True,
                    'title': {
                        'display': True,
                        'text': 'Tiempo'
                    }
                },
                'y': {
                    'display': True,
                    'title': {
                        'display': True,
                        'text': 'Valor'
                    },
                    'beginAtZero': True
                }
            },
            'interaction': {
                'mode': 'nearest',
                'axis': 'x',
                'intersect': False
            }
        }
    
    def _generar_estructura_vacia(self) -> Dict[str, Any]:
        """Genera una estructura vacía para Chart.js"""
        return {
            'type': 'line',
            'data': {
                'labels': [],
                'datasets': []
            },
            'options': self._generar_opciones_chart()
        }
    
    def exportar_json(self, chart_data: Dict[str, Any], archivo: str):
        """Exporta los datos procesados a un archivo JSON"""
        with open(archivo, 'w', encoding='utf-8') as f:
            json.dump(chart_data, f, indent=2, ensure_ascii=False)
    
    def generar_html_demo(self, chart_data: Dict[str, Any]) -> str:
        """Genera un HTML de demostración con el gráfico"""
        html = f"""
            <!DOCTYPE html>
            <html lang="es">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Gráfico de Sensores</title>
                <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        padding: 20px;
                        background-color: #f5f5f5;
                    }}
                    .container {{
                        max-width: 1200px;
                        margin: 0 auto;
                        background: white;
                        padding: 20px;
                        border-radius: 10px;
                        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    }}
                    canvas {{
                        max-height: 400px;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>Monitoreo de Sensores</h1>
                    <canvas id="myChart"></canvas>
                </div>
                
                <script>
                    const ctx = document.getElementById('myChart').getContext('2d');
                    const chartData = {json.dumps(chart_data, indent=2)};
                    const myChart = new Chart(ctx, chartData);
                </script>
            </body>
            </html>
            """
        return html
