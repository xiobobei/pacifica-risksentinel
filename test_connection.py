import os
import sys

import requests
from dotenv import load_dotenv

try:
    from solders.keypair import Keypair
except ImportError:
    print("Error: Module 'solders' belum terinstall. Jalankan: pip install solders")
    sys.exit(1)


TESTNET_URL = "https://test-api.pacifica.fi/api/v1"


def fetch_json(url, params=None):
    response = requests.get(url, params=params, timeout=15)
    return response, response.json()


def print_result(title, response, payload):
    print(f"\n[API] {title}")
    print(f"Status: {response.status_code}")

    if response.status_code != 200:
        print(f"[ERROR] Request gagal: {payload}")
        return False

    if not payload.get("success"):
        print(f"[WARN] API bales gagal: {payload}")
        return False

    print("[OK] Request sukses")
    print(payload)
    return True

def main():
    print("Memulai Test Koneksi Pacifica Testnet...")

    load_dotenv()
    private_key_str = os.getenv("SOLANA_PRIVATE_KEY")

    if not private_key_str or private_key_str == "masukin_private_key_lu_di_sini":
        print("[ERROR] Private Key belum diisi di file .env!")
        return

    try:
        keypair = Keypair.from_base58_string(private_key_str)
        public_key = str(keypair.pubkey())
        print("[OK] Wallet terdeteksi")
        print(f"Public Key / Address : {public_key[:8]}...{public_key[-8:]}")
    except Exception as e:
        print(f"[ERROR] Baca Private Key gagal: {str(e)}")
        print("Pastikan formatnya Base58 (nggak ada spasi/enter lebih, bukan format hex 0x).")
        return

    try:
        account_response, account_payload = fetch_json(
            f"{TESTNET_URL}/account", {"account": public_key}
        )
        account_ok = print_result("Get account info", account_response, account_payload)

        positions_response, positions_payload = fetch_json(
            f"{TESTNET_URL}/positions", {"account": public_key}
        )
        positions_ok = print_result(
            "Get positions", positions_response, positions_payload
        )

        trades_response, trades_payload = fetch_json(
            f"{TESTNET_URL}/trades/history", {"account": public_key, "limit": 5}
        )
        trades_ok = print_result("Get trade history", trades_response, trades_payload)

        if account_ok and positions_ok and trades_ok:
            print("\n[OK] Fase 2 beres: endpoint Pacifica Testnet valid dan wallet bisa dipakai fetch data.")
        else:
            print("\n[WARN] Koneksi ke Pacifica udah kena, tapi ada endpoint/account yang belum valid penuh. Cek output di atas.")
    except Exception as e:
        print(f"[ERROR] Gagal konek ke API Pacifica: {str(e)}")

if __name__ == "__main__":
    main()
