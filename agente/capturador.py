import pyautogui
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import base64
import io
import socketio
import threading
import time
from collections import deque

class CapturadorPantalla:
    def __init__(self, dashboard_url, email_config=None):
        self.dashboard_url = dashboard_url
        self.email_config = email_config or {}
        
        # Buffer para capturas (máximo 5)
        self.buffer_capturas = deque(maxlen=5)
        self.ultimo_envio_email = time.time()
        self.contador_capturas = 0
        
        # Configurar SocketIO
        self.sio = socketio.Client()
        self.conectado_dashboard = False
        self.intentos_conexion = 0
        
        # Flag para controlar el hilo de email
        self.correo_activo = True
        
        # Iniciar hilo de envío de emails
        self.iniciar_hilo_email()
        
        # Conectar al dashboard
        self.conectar_dashboard()
    
    def iniciar_hilo_email(self):
        """Hilo separado para enviar emails cada 3 minutos"""
        def enviar_emails_periodicamente():
            intervalo_minutos = self.email_config.get('intervalo_minutos', 3)
            print(f"📧 Hilo de email iniciado (cada {intervalo_minutos} minutos)")
            
            while self.correo_activo:
                try:
                    # Esperar el intervalo configurado
                    time.sleep(intervalo_minutos * 60)
                    
                    # Enviar las capturas acumuladas SI HAY AL MENOS UNA
                    if len(self.buffer_capturas) > 0: 
                        print(f"📧 Intentando enviar {len(self.buffer_capturas)} capturas por email...")
                        self.enviar_capturas_por_email()
                    else:
                        print("📧 No hay capturas para enviar por email en este ciclo")
                        
                except Exception as e:
                    print(f"⚠️ Error en hilo de email: {e}")
                    import traceback
                    traceback.print_exc()
        
        hilo = threading.Thread(target=enviar_emails_periodicamente, daemon=True)
        hilo.start()
    
    def enviar_capturas_por_email(self):
        """Envía las capturas acumuladas por email"""
        try:
            # Verificar configuración de email
            if not self.email_config.get('remitente'):
                print("⚠️ Email no configurado: falta remitente")
                return
            if not self.email_config.get('password'):
                print("⚠️ Email no configurado: falta contraseña")
                return
            if not self.email_config.get('destinatario'):
                print("⚠️ Email no configurado: falta destinatario")
                return
            
            if len(self.buffer_capturas) == 0:
                return
            
            print(f"📧 Preparando envío de {len(self.buffer_capturas)} capturas...")
            
            # Crear mensaje
            msg = MIMEMultipart()
            msg['From'] = self.email_config['remitente']
            msg['To'] = self.email_config['destinatario']
            msg['Subject'] = f"Lote de {len(self.buffer_capturas)} capturas - {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"
            
            # Texto del mensaje
            texto = f"Se adjuntan {len(self.buffer_capturas)} capturas tomadas entre:\n"
            texto += f"{self.buffer_capturas[0]['timestamp']} y {self.buffer_capturas[-1]['timestamp']}\n\n"
            texto += "Este es un envío automático del sistema de monitoreo."
            msg.attach(MIMEText(texto, 'plain'))
            
            # Adjuntar cada captura
            for i, captura in enumerate(self.buffer_capturas):
                img = MIMEImage(captura['imagen_data'])
                filename = f"captura_{captura['timestamp'].replace(':', '-').replace(' ', '_')}.png"
                img.add_header('Content-Disposition', 'attachment', filename=filename)
                msg.attach(img)
                print(f"  📎 Adjuntando captura {i+1}: {filename}")
            
            # Enviar email
            print(f"📧 Conectando a {self.email_config['servidor']}:{self.email_config['puerto']}...")
            with smtplib.SMTP(self.email_config['servidor'], self.email_config['puerto']) as server:
                server.starttls()
                server.login(self.email_config['remitente'], self.email_config['password'])
                server.send_message(msg)
            
            print(f"✅ Lote de {len(self.buffer_capturas)} capturas enviado por email a {self.email_config['destinatario']}")
            
            # Limpiar buffer después de enviar
            self.buffer_capturas.clear()
            self.contador_capturas = 0
            
        except Exception as e:
            print(f"❌ Error enviando lote de emails: {e}")
            import traceback
            traceback.print_exc()
    
    def conectar_dashboard(self):
        """Conecta al dashboard en segundo plano"""
        def conectar():
            intentos = 0
            max_intentos = 5
            while intentos < max_intentos:
                try:
                    print(f"Intentando conectar al dashboard ({intentos+1}/{max_intentos})...")
                    self.sio.connect(self.dashboard_url, wait_timeout=5)
                    self.conectado_dashboard = True
                    print(f"✅ Conectado al dashboard en {self.dashboard_url}")
                    break
                except Exception as e:
                    intentos += 1
                    print(f"⚠️ Intento {intentos}/{max_intentos} falló: {e}")
                    if intentos < max_intentos:
                        time.sleep(5)
            
            if not self.conectado_dashboard:
                print("⚠️ No se pudo conectar al dashboard")
        
        hilo = threading.Thread(target=conectar, daemon=True)
        hilo.start()
    
    def capturar_pantalla(self):
        """Captura la pantalla actual y la envía"""
        try:
            print("\n📸 Capturando pantalla...")
            
            screenshot = pyautogui.screenshot()
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Convertir a bytes para email
            buffer = io.BytesIO()
            screenshot.save(buffer, format='PNG')
            img_data = buffer.getvalue()
            
            # Guardar en buffer para email
            self.buffer_capturas.append({
                'timestamp': timestamp,
                'imagen_data': img_data
            })
            self.contador_capturas = len(self.buffer_capturas)
            
            print(f"✅ Captura {self.contador_capturas}/5 almacenada para email")
            
            # Enviar al dashboard inmediatamente
            if self.conectado_dashboard:
                self.enviar_al_dashboard(screenshot, timestamp)
            else:
                print("⚠️ Dashboard no conectado, captura solo para email")
            
            # Si llegamos a 5 capturas, enviar email inmediatamente
            if self.contador_capturas >= 5:
                print("📧 Buffer lleno (5/5), enviando email inmediatamente...")
                self.enviar_capturas_por_email()
            
        except Exception as e:
            print(f"❌ Error capturando pantalla: {e}")
            import traceback
            traceback.print_exc()
    
    def enviar_al_dashboard(self, screenshot, timestamp):
        """Envía la captura al dashboard inmediatamente"""
        try:
            buffer = io.BytesIO()
            screenshot.save(buffer, format='PNG')
            img_str = base64.b64encode(buffer.getvalue()).decode()
            
            data = {
                'timestamp': timestamp,
                'imagen': img_str
            }
            
            self.sio.emit('nueva_captura', data)
            print("📤 Captura enviada al dashboard")
            
        except Exception as e:
            print(f"⚠️ Error enviando al dashboard: {e}")
    
    def detener(self):
        """Detiene el capturador y envía emails pendientes"""
        self.correo_activo = False
        if len(self.buffer_capturas) > 0:
            print("📧 Enviando capturas pendientes antes de salir...")
            self.enviar_capturas_por_email()