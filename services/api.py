from typing import Any

import requests
import logging
from config import API_URL

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

def handle_api_error(response):
    try:
        data = response.json()
        message = data.get("message", str(data))
    except requests.JSONDecodeError:
        message = response.text

    mapping = {
        "Email should be valid": "Некорректный email. Попробуйте снова",
        "Email already exists": "Такой email уже зарегистрирован",
        "Manager must select a company": "Менеджер должен выбрать компанию",
        "Only MANAGER users can be linked to a company": "К компании можно привязать только менеджера",
        "Company not found": "Компания не найдена",
        "Telegram username is required and must start with @ and contain 1-64 letters, numbers or underscores": "Некорректный Telegram username. Он должен начинаться с @ и содержать 1-64 буквы, цифры или подчеркивания.",
        "The dean's office can't provide Telegram username": "Деканат не может привязать Telegram username",
        "Invalid email or password": "Неверный email или пароль. Попробуйте ещё раз."
    }

    logger.error("API error: %s | Status code: %s | Response: %s",
                 message, response.status_code, response.text)

    if message in mapping:
        raise ValueError(mapping[message])
    else:
        raise ValueError("Произошла ошибка. Попробуйте ещё раз.")

def register(name: str, email: str, password: str, role: str, telegram_username: str = None, company_id: str = None):
    payload = {
        "name": name,
        "email": email,
        "password": password,
        "role": role,
        "telegramUsername": telegram_username,
        "companyId": company_id
    }
    logger.info("Sending register request: %s", payload)
    response = requests.post(f"{API_URL}/auth/register", json=payload)
    logger.info("Register response status: %s | body: %s", response.status_code, response.text)

    if response.status_code == 200:
        return response.json()
    else:
        handle_api_error(response)

def login(email: str, password: str):
    payload = {
        "email": email,
        "password": password
    }
    logger.info("Sending login request: %s", {"email": email, "password": "***"})
    response = requests.post(f"{API_URL}/auth/login", json=payload)
    logger.info("Login response status: %s | body: %s", response.status_code, response.text)

    if response.status_code == 200:
        return response.json()
    else:
        handle_api_error(response)

def get_companies(page: int = 0, size: int = 10):
    logger.info("Sending request to get companies: page=%s size=%s", page, size)
    response = requests.get(f"{API_URL}/companies", params={"page": page, "size": size})
    logger.info("Get companies response status: %s | body: %s", response.status_code, response.text)

    if response.status_code == 200:
        try:
            return response.json()
        except requests.JSONDecodeError:
            logger.error("Failed to decode JSON response")
            raise ValueError("Не удалось получить список компаний")
    else:
        handle_api_error(response)

def refresh_access_token(refresh_token: str) -> Any | None:
    payload = {"refreshToken": refresh_token}
    logger.info("Sending refresh token request: %s", {"refreshToken": "***"})
    response = requests.post(f"{API_URL}/auth/refresh", json=payload)
    logger.info("Refresh token response status: %s | body: %s", response.status_code, response.text)

    if response.status_code == 200:
        data = response.json()
        access_token = data.get("accessToken")
        if not access_token:
            logger.error("No accessToken returned in refresh response")
            raise ValueError("Не удалось получить accessToken при обновлении")
        logger.info("Access token refreshed successfully")
        return access_token
    else:
        handle_api_error(response)