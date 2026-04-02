import os
import sys
import time

import requests
from dotenv import load_dotenv
from solders.keypair import Keypair


SDK_PATH = os.path.join(os.path.dirname(__file__), "python-sdk")
if SDK_PATH not in sys.path:
    sys.path.append(SDK_PATH)

from common.utils import sign_message  # noqa: E402


DEFAULT_REST_URL = "https://test-api.pacifica.fi/api/v1"


def load_private_key():
    load_dotenv()
    private_key = os.getenv("SOLANA_PRIVATE_KEY", "").strip()
    if not private_key or private_key == "masukin_private_key_lu_di_sini":
        raise ValueError("SOLANA_PRIVATE_KEY belum diisi di file .env")
    return private_key


def load_keypair():
    return Keypair.from_base58_string(load_private_key())


def get_public_key(keypair=None):
    if keypair is None:
        keypair = load_keypair()
    return str(keypair.pubkey())


def get_rest_url():
    return DEFAULT_REST_URL


def build_signed_request(keypair, operation_type, payload, expiry_window=5000):
    timestamp = int(time.time() * 1000)
    signature_header = {
        "timestamp": timestamp,
        "expiry_window": expiry_window,
        "type": operation_type,
    }
    _, signature = sign_message(signature_header, payload, keypair)
    return {
        "account": str(keypair.pubkey()),
        "signature": signature,
        "timestamp": timestamp,
        "expiry_window": expiry_window,
        **payload,
    }


def signed_post(path, operation_type, payload, keypair=None, timeout=20):
    if keypair is None:
        keypair = load_keypair()
    request_payload = build_signed_request(keypair, operation_type, payload)
    response = requests.post(
        f"{get_rest_url()}{path}",
        json=request_payload,
        headers={"Content-Type": "application/json"},
        timeout=timeout,
    )
    return response, request_payload


def public_get(path, params=None, timeout=20):
    response = requests.get(f"{get_rest_url()}{path}", params=params, timeout=timeout)
    return response
