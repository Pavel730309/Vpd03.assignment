#!/usr/bin/env python3
"""
Консольное приложение для получения погоды через OpenWeather API
Поддерживает поиск по городу и координатам, кэширование и повторные попытки
"""

import os
import json
import time
import requests
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()
API_KEY = os.getenv("API_KEY")

# Константы
GEOCODING_URL = "https://api.openweathermap.org/geo/1.0/direct"
WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
CACHE_FILE = "weather_cache.json"
CACHE_VALIDITY_HOURS = 3
MAX_RETRIES = 3
RETRY_DELAYS = [1, 2, 4]  # секунды


def check_api_key() -> bool:
    """Проверяет наличие и валидность API ключа"""
    if not API_KEY:
        print("Ошибка: API ключ не найден в файле .env")
        print("Добавьте строку API_KEY=ваш_ключ в файл .env")
        return False
    return True


def make_request_with_retry(url: str, params: Dict[str, Any]) -> Optional[requests.Response]:
    """
    Выполняет HTTP запрос с повторными попытками при ошибках
    """
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(url, params=params, timeout=10)
            
            # Успешный ответ
            if response.status_code == 200:
                return response
            
            # Ошибки, при которых стоит повторить попытку
            if response.status_code in [429, 500, 502, 503, 504]:
                if attempt < MAX_RETRIES - 1:
                    delay = RETRY_DELAYS[attempt]
                    print(f"Ошибка {response.status_code}, повтор через {delay}с...")
                    time.sleep(delay)
                    continue
                else:
                    print(f"Ошибка сервера {response.status_code} после {MAX_RETRIES} попыток")
                    return None
            
            # Ошибки, при которых повторять не стоит
            return response
            
        except requests.exceptions.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                delay = RETRY_DELAYS[attempt]
                print(f"Ошибка подключения: {e}, повтор через {delay}с...")
                time.sleep(delay)
            else:
                print(f"Ошибка подключения после {MAX_RETRIES} попыток: {e}")
                return None
    
    return None


def get_coordinates(city: str) -> Optional[Tuple[float, float]]:
    """
    Получает координаты города через OpenWeather Geocoding API
    
    Args:
        city: Название города
        
    Returns:
        Кортеж (широта, долгота) или None при ошибке
    """
    if not check_api_key():
        return None
    
    params = {
        'q': city,
        'limit': 1,
        'appid': API_KEY,
        'lang': 'ru'
    }
    
    response = make_request_with_retry(GEOCODING_URL, params)
    
    if response is None:
        return None
    
    if response.status_code != 200:
        if response.status_code == 401:
            print("Ошибка: Неверный API ключ")
        elif response.status_code == 403:
            print("Ошибка: Доступ запрещен. Проверьте API ключ")
        else:
            print(f"Ошибка геокодинга: статус {response.status_code}")
        return None
    
    try:
        data = response.json()
        if not data:
            print(f"Ошибка: Город '{city}' не найден")
            return None
        
        lat = data[0]['lat']
        lon = data[0]['lon']
        return (lat, lon)
        
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        print(f"Ошибка обработки ответа геокодинга: {e}")
        return None


def get_weather_by_coordinates(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """
    Получает погоду по координатам через OpenWeather Current Weather API
    
    Args:
        lat: Широта
        lon: Долгота
        
    Returns:
        Словарь с данными о погоде или None при ошибке
    """
    if not check_api_key():
        return None
    
    params = {
        'lat': lat,
        'lon': lon,
        'appid': API_KEY,
        'units': 'metric',
        'lang': 'ru'
    }
    
    response = make_request_with_retry(WEATHER_URL, params)
    
    if response is None:
        return None
    
    if response.status_code != 200:
        if response.status_code == 401:
            print("Ошибка: Неверный API ключ")
        elif response.status_code == 403:
            print("Ошибка: Доступ запрещен. Проверьте API ключ")
        elif response.status_code == 429:
            print("Ошибка: Превышено количество запросов")
        else:
            print(f"Ошибка получения погоды: статус {response.status_code}")
        return None
    
    try:
        return response.json()
    except json.JSONDecodeError as e:
        print(f"Ошибка обработки ответа погоды: {e}")
        return None


def load_cache() -> Dict[str, Any]:
    """Загружает кэш из файла"""
    try:
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except (json.JSONDecodeError, IOError):
        pass
    return {}


def save_cache(cache: Dict[str, Any]) -> None:
    """Сохраняет кэш в файл"""
    try:
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except IOError as e:
        print(f"Ошибка сохранения кэша: {e}")


def is_cache_valid(fetched_at: str) -> bool:
    """Проверяет актуальность кэша"""
    try:
        cache_time = datetime.fromisoformat(fetched_at)
        return datetime.now() - cache_time < timedelta(hours=CACHE_VALIDITY_HOURS)
    except ValueError:
        return False


def get_cache_key(city: str = None, lat: float = None, lon: float = None) -> str:
    """Генерирует ключ для кэша"""
    if city:
        return f"city_{city.lower()}"
    elif lat is not None and lon is not None:
        return f"coords_{lat:.2f}_{lon:.2f}"
    return ""


def get_weather_by_city(city: str) -> Optional[Dict[str, Any]]:
    """
    Получает погоду по названию города с кэшированием
    
    Args:
        city: Название города
        
    Returns:
        Словарь с данными о погоде или None при ошибке
    """
    cache = load_cache()
    cache_key = get_cache_key(city=city)
    
    # Проверяем кэш
    if cache_key in cache:
        cached_data = cache[cache_key]
        if is_cache_valid(cached_data['fetched_at']):
            print("Используются кэшированные данные")
            return {
                'name': cached_data['city'],
                'main': {'temp': cached_data['temp']},
                'weather': [{'description': cached_data['desc']}]
            }
    
    # Получаем координаты
    coords = get_coordinates(city)
    if coords is None:
        # Предлагаем кэш при ошибке
        if cache_key in cache:
            cached_data = cache[cache_key]
            if not is_cache_valid(cached_data['fetched_at']):
                print(f"Ошибка получения данных. Показать кэшированные данные для {city}? (y/n): ", end="")
                if input().lower() == 'y':
                    return {
                        'name': cached_data['city'],
                        'main': {'temp': cached_data['temp']},
                        'weather': [{'description': cached_data['desc']}]
                    }
        return None
    
    lat, lon = coords
    
    # Получаем погоду
    weather_data = get_weather_by_coordinates(lat, lon)
    if weather_data is None:
        # Предлагаем кэш при ошибке
        if cache_key in cache:
            cached_data = cache[cache_key]
            print(f"Ошибка получения данных. Показать кэшированные данные для {city}? (y/n): ", end="")
            if input().lower() == 'y':
                return {
                    'name': cached_data['city'],
                    'main': {'temp': cached_data['temp']},
                    'weather': [{'description': cached_data['desc']}]
                }
        return None
    
    # Сохраняем в кэш
    cache[cache_key] = {
        'city': weather_data['name'],
        'lat': lat,
        'lon': lon,
        'temp': weather_data['main']['temp'],
        'desc': weather_data['weather'][0]['description'],
        'fetched_at': datetime.now().isoformat()
    }
    save_cache(cache)
    
    return weather_data


def get_weather_by_coords(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    """
    Получает погоду по координатам с кэшированием
    
    Args:
        lat: Широта
        lon: Долгота
        
    Returns:
        Словарь с данными о погоде или None при ошибке
    """
    cache = load_cache()
    cache_key = get_cache_key(lat=lat, lon=lon)
    
    # Проверяем кэш
    if cache_key in cache:
        cached_data = cache[cache_key]
        if is_cache_valid(cached_data['fetched_at']):
            print("Используются кэшированные данные")
            return {
                'name': cached_data['city'],
                'main': {'temp': cached_data['temp']},
                'weather': [{'description': cached_data['desc']}]
            }
    
    # Получаем погоду
    weather_data = get_weather_by_coordinates(lat, lon)
    if weather_data is None:
        # Предлагаем кэш при ошибке
        if cache_key in cache:
            cached_data = cache[cache_key]
            print(f"Ошибка получения данных. Показать кэшированные данные для координат {lat}, {lon}? (y/n): ", end="")
            if input().lower() == 'y':
                return {
                    'name': cached_data['city'],
                    'main': {'temp': cached_data['temp']},
                    'weather': [{'description': cached_data['desc']}]
                }
        return None
    
    # Сохраняем в кэш
    cache[cache_key] = {
        'city': weather_data['name'],
        'lat': lat,
        'lon': lon,
        'temp': weather_data['main']['temp'],
        'desc': weather_data['weather'][0]['description'],
        'fetched_at': datetime.now().isoformat()
    }
    save_cache(cache)
    
    return weather_data


def validate_coordinates(lat_str: str, lon_str: str) -> Optional[Tuple[float, float]]:
    """
    Валидирует и преобразует координаты из строк
    
    Args:
        lat_str: Строка с широтой
        lon_str: Строка с долготой
        
    Returns:
        Кортеж (широта, долгота) или None при ошибке
    """
    try:
        lat = float(lat_str)
        lon = float(lon_str)
        
        if not (-90 <= lat <= 90):
            print("Ошибка: Широта должна быть от -90 до 90")
            return None
        
        if not (-180 <= lon <= 180):
            print("Ошибка: Долгота должна быть от -180 до 180")
            return None
        
        return (lat, lon)
        
    except ValueError:
        print("Ошибка: Координаты должны быть числами")
        return None


def format_weather_output(weather_data: Dict[str, Any]) -> str:
    """
    Форматирует вывод погоды
    
    Args:
        weather_data: Данные о погоде
        
    Returns:
        Отформатированная строка
    """
    city_name = weather_data['name']
    temperature = weather_data['main']['temp']
    description = weather_data['weather'][0]['description']
    
    return f"Погода в {city_name}: {temperature}°C, {description}"


def main():
    """Основная функция CLI"""
    if not check_api_key():
        return
    
    print("=== Приложение погоды ===")
    
    while True:
        print("\nВыберите режим:")
        print("1 - Ввести город")
        print("2 - Ввести координаты (широта, долгота)")
        print("0 - Выйти")
        
        choice = input("\nВаш выбор: ").strip()
        
        if choice == "0":
            print("До свидания!")
            break
        
        elif choice == "1":
            city = input("Введите название города: ").strip()
            if not city:
                print("Ошибка: Название города не может быть пустым")
                continue
            
            weather_data = get_weather_by_city(city)
            if weather_data:
                print(format_weather_output(weather_data))
            else:
                print("Не удалось получить данные о погоде")
        
        elif choice == "2":
            lat_str = input("Введите широту (-90 до 90): ").strip()
            lon_str = input("Введите долготу (-180 до 180): ").strip()
            
            coords = validate_coordinates(lat_str, lon_str)
            if coords is None:
                continue
            
            lat, lon = coords
            weather_data = get_weather_by_coords(lat, lon)
            if weather_data:
                print(format_weather_output(weather_data))
            else:
                print("Не удалось получить данные о погоде")
        
        else:
            print("Ошибка: Неверный выбор. Введите 0, 1 или 2")


if __name__ == "__main__":
    main()
