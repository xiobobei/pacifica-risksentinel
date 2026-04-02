import argparse
import time
import uuid

from pacifica_client import get_public_key, load_keypair, signed_post


def print_beta_access_guidance(account):
    print("[GUIDE] Trading access for this wallet is not enabled yet.")
    print(f"[GUIDE] Wallet: {account}")
    print("[GUIDE] Do this in the Pacifica web app using the SAME wallet:")
    print("[GUIDE] 1. Open test-app.pacifica.fi and connect this wallet.")
    print("[GUIDE] 2. Redeem/join closed beta with the invite code shown by the event docs or app flow.")
    print("[GUIDE] 3. Make sure the wallet is the one stored in your .env file.")
    print("[GUIDE] 4. Refresh the web app session, then retry a tiny attacker burst.")
    print("[GUIDE] 5. If it still fails, verify the wallet actually got beta-enabled and has trading collateral.")


def create_market_order(keypair, symbol, side, amount, slippage_percent):
    payload = {
        "symbol": symbol,
        "reduce_only": False,
        "amount": str(amount),
        "side": side,
        "slippage_percent": str(slippage_percent),
        "client_order_id": str(uuid.uuid4()),
    }
    return signed_post("/orders/create_market", "create_market_order", payload, keypair)


def run_attack(symbol, amount, bursts, pause_seconds, slippage_percent, execute):
    keypair = load_keypair()
    public_key = get_public_key(keypair)

    print("Pacifica Testnet attacker runner")
    print(f"Account: {public_key}")
    print(f"Symbol: {symbol}")
    print(f"Amount per order: {amount}")
    print(f"Bursts: {bursts}")
    print(f"Pause: {pause_seconds}s")
    print(f"Slippage: {slippage_percent}%")

    if not execute:
        print("Dry run aktif. Tambahkan --execute buat beneran kirim order.")
        print("Pattern yang bakal dijalankan: bid -> ask -> bid -> ask secara bergantian.")
        return

    for index in range(bursts):
        side = "bid" if index % 2 == 0 else "ask"
        response, request_payload = create_market_order(
            keypair=keypair,
            symbol=symbol,
            side=side,
            amount=amount,
            slippage_percent=slippage_percent,
        )

        print(f"\nBurst #{index + 1} | side={side}")
        print(f"Status: {response.status_code}")
        try:
            payload = response.json()
            print(payload)
        except Exception:
            payload = None
            print(response.text)
        print(f"client_order_id={request_payload['client_order_id']}")

        if response.status_code == 403 and payload and "Beta access required" in str(payload.get("error", "")):
            print_beta_access_guidance(public_key)
            break

        if index < bursts - 1:
            time.sleep(pause_seconds)


def main():
    parser = argparse.ArgumentParser(
        description="Generate controlled anomalous trade activity on Pacifica Testnet."
    )
    parser.add_argument("--symbol", default="BTC", help="Trading symbol, default BTC")
    parser.add_argument(
        "--amount",
        type=float,
        default=0.001,
        help="Amount per market order, default 0.001",
    )
    parser.add_argument(
        "--bursts",
        type=int,
        default=6,
        help="Number of alternating market orders, default 6",
    )
    parser.add_argument(
        "--pause",
        type=float,
        default=1.0,
        help="Pause between orders in seconds, default 1.0",
    )
    parser.add_argument(
        "--slippage",
        type=float,
        default=0.5,
        help="Max slippage percent, default 0.5",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually send the orders. Without this flag, script only previews the attack pattern.",
    )
    args = parser.parse_args()

    run_attack(
        symbol=args.symbol,
        amount=args.amount,
        bursts=args.bursts,
        pause_seconds=args.pause,
        slippage_percent=args.slippage,
        execute=args.execute,
    )


if __name__ == "__main__":
    main()
