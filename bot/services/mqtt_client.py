import asyncio
import json
import logging
from typing import Dict, Any, Callable, Optional
from paho.mqtt.client import Client as MQTTClient
from paho.mqtt.client import MQTTMessage
import threading
from bot.config import config

logger = logging.getLogger(__name__)

class MQTTTripStatusListener:
    def __init__(self, broker_host: str = None, broker_port: int = None):
        # .env fayldan olish
        self.broker_host = broker_host or getattr(config, 'MQTT_BROKER_HOST', 'localhost')
        self.broker_port = broker_port or getattr(config, 'MQTT_BROKER_PORT', 1883)
        self.client = MQTTClient()
        self.trip_listeners: Dict[int, Callable] = {}  # trip_id -> callback function
        self.connected = False
        self.loop = None
        self.username = getattr(config, 'MQTT_USERNAME', 'taxi_user')
        self.password = getattr(config, 'MQTT_PASSWORD', 'Elbek780900e')
        
        # MQTT callback larni o'rnatish
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
    
    def _on_connect(self, client, userdata, flags, rc):
        """MQTT ulanish bo'lganda chaqiriladi"""
        print(f"DEBUG: MQTT connect result: {rc}")
        if rc == 0:
            self.connected = True
            logger.info("MQTT brokeriga ulandi")
            print("DEBUG: MQTT brokeriga ulandi")
            # Barcha obunalarni qayta tiklash
            for trip_id in self.trip_listeners.keys():
                topic = f"ei/taxi/trip/{trip_id}/status"
                client.subscribe(topic)
                logger.info(f"Topic ga obuna bo'ldi: {topic}")
                print(f"DEBUG: Topic ga obuna bo'ldi: {topic}")
        else:
            logger.error(f"MQTT ulanish xatosi: {rc}")
            print(f"DEBUG: MQTT ulanish xatosi: {rc}")
    
    def _on_message(self, client, userdata, msg: MQTTMessage):
        """MQTT message kelganda chaqiriladi"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            data = json.loads(payload)
            
            print(f"DEBUG: MQTT message received: {topic} -> {data}")
            logger.info(f"MQTT message received: {topic} -> {data}")
            
            # Trip ID ni olish
            topic_parts = topic.split('/')
            print(f"DEBUG: Topic parts: {topic_parts}")
            
            if len(topic_parts) >= 5 and topic_parts[4] == 'status':
                trip_id = int(topic_parts[3])  # To'g'ri index: 3
                print(f"DEBUG: Extracted trip_id: {trip_id}")
                print(f"DEBUG: Available listeners: {list(self.trip_listeners.keys())}")
                
                # Agar bu trip uchun listener bo'lsa
                if trip_id in self.trip_listeners:
                    callback = self.trip_listeners[trip_id]
                    print(f"DEBUG: Found listener for trip #{trip_id}, calling callback")
                    # Async callback ni thread orqali chaqirish
                    if self.loop:
                        asyncio.run_coroutine_threadsafe(callback(data), self.loop)
                        print(f"DEBUG: Callback scheduled in event loop")
                    else:
                        print(f"DEBUG: No event loop available")
                else:
                    print(f"DEBUG: No listener found for trip #{trip_id}")
            else:
                print(f"DEBUG: Topic format not matching: {topic}")
                print(f"DEBUG: Expected: ei/taxi/trip/{{trip_id}}/status")
                print(f"DEBUG: Got parts: {topic_parts}, length: {len(topic_parts)}")
            
        except Exception as e:
            logger.error(f"MQTT message processing error: {e}")
            print(f"DEBUG: MQTT message processing error: {e}")
    
    def _on_disconnect(self, client, userdata, rc):
        """MQTT uzilganda chaqiriladi"""
        self.connected = False
        logger.warning("MQTT brokeridan uzildi")
    
    async def connect(self):
        """MQTT brokeriga ulanish"""
        try:
            print(f"DEBUG: Connecting to MQTT broker {self.broker_host}:{self.broker_port}")
            # Event loop ni saqlash
            self.loop = asyncio.get_running_loop()
            print(f"DEBUG: Event loop saved: {self.loop}")
            
            # Authentication bilan ulanish
            self.client.username_pw_set(self.username, self.password)
            print(f"DEBUG: MQTT credentials set for user: {self.username}")
            
            self.client.connect(self.broker_host, self.broker_port, 60)
            self.client.loop_start()
            print("DEBUG: MQTT client loop started")
            
            # Ulanishni kutish
            for _ in range(50):  # 5 sekund kutish
                if self.connected:
                    break
                await asyncio.sleep(0.1)
            
            if not self.connected:
                raise Exception("MQTT ulanib bo'lmadi")
            else:
                print("DEBUG: MQTT connection successful")
                
        except Exception as e:
            logger.error(f"MQTT ulanish xatosi: {e}")
            print(f"DEBUG: MQTT connection failed: {e}")
            raise
    
    def subscribe_to_trip(self, trip_id: int, callback: Callable[[Dict[str, Any]], None]):
        """Trip statuslarini tinglash"""
        self.trip_listeners[trip_id] = callback
        
        if self.connected:
            topic = f"ei/taxi/trip/{trip_id}/status"
            self.client.subscribe(topic)
            logger.info(f"Trip #{trip_id} statuslarini tinglash boshlandi")
    
    def unsubscribe_from_trip(self, trip_id: int):
        """Trip statuslarini tinglashni to'xtatish"""
        if trip_id in self.trip_listeners:
            del self.trip_listeners[trip_id]
            
            if self.connected:
                topic = f"ei/taxi/trip/{trip_id}/status"
                self.client.unsubscribe(topic)
                logger.info(f"Trip #{trip_id} statuslarini tinglash to'xtatildi")
    
    async def disconnect(self):
        """MQTT dan uzilish"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            self.connected = False
            logger.info("MQTT dan uzildi")

# Global MQTT listener instance
mqtt_listener = MQTTTripStatusListener()
